"""One error shape for the whole API: {"error": code, "message": friendly text, "request_id": id}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from .logs import request_id_var

log = logging.getLogger(__name__)


class AppError(Exception):
    task_tokens: tuple[int, int] = (0, 0)  # (input, output) a task handler used before it failed; read by the job runner

    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None,
                 extra: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.headers = status, code, message, headers
        self.extra = extra or {}  # machine-readable fields next to the plain message (e.g. `codes`)


def is_connection_failure(exc: DBAPIError) -> bool:
    """Only failures to reach the database: dropped or refused connections, shutdown, too many connections."""
    if exc.connection_invalidated:
        return True
    state = getattr(exc.orig, "sqlstate", None)
    if state is None:
        return isinstance(exc, OperationalError)  # no SQLSTATE: it failed before the server answered (connect)
    return state.startswith("08") or state in ("57P01", "57P02", "57P03", "53300")


def body(code: str, message: str) -> dict:
    return {"error": code, "message": message, "request_id": request_id_var.get()}


# Plain names for the fields users type, for "too long" messages (B-6, B-9).
FIELD_LABELS = {
    "company_name": "Company name", "title": "Pack title", "buyer": "Buyer", "q": "Search", "email": "Email",
    "password": "Password", "text": "Text", "word_limit": "Word limit", "name": "Name",
}  # keep in step with FIELD_LABELS in frontend/src/api.ts (tests/test_field_labels_t417.py checks it)


def field_label(name: str) -> str:
    """Plain label for a field path. Known names use FIELD_LABELS; others are humanized: numeric parts are dropped and a
    plural list name before an index is made singular ("items.0.text" -> "Item text"). Never empty."""
    if name in FIELD_LABELS:
        return FIELD_LABELS[name]
    parts = name.split(".")
    words = []
    for i, part in enumerate(parts):
        if not part or part.isdigit():
            continue
        if i + 1 < len(parts) and parts[i + 1].isdigit() and part.endswith("s") and len(part) > 1:
            part = part[:-1]
        words.append(part.replace("_", " "))
    text = " ".join(words).strip()
    return text[:1].upper() + text[1:] if text else "This field"


def _too_short(label: str, least: int, collection: bool) -> str:
    """Plain sentence for a min-length error: "<Label> can't be empty." for 1, else "<Label> is too short (at least N ...)."."""
    if least <= 1:
        return f"{label} can't be empty."
    return f"{label} is too short (at least {least} {'items' if collection else 'characters'})."


def install(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(exc.extra | body(exc.code, exc.message), status_code=exc.status, headers=exc.headers)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404 and (spa := getattr(request.app.state, "spa_fallback", None)):
            page = spa(request)  # client-side routes (/verify-email, ...) get the app's HTML
            if page is not None:
                return page
        code = {401: "not_signed_in", 403: "forbidden", 404: "not_found", 405: "method_not_allowed"}.get(
            exc.status_code, "http_error")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(body(code, message), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        fields = []
        for e in exc.errors():
            loc = e.get("loc", ())
            if e.get("type") == "json_invalid":
                # A JSON syntax error: the parser's byte offset is not a field name.
                fields.append({"field": "", "problem": "The request body is not valid JSON."})
                continue
            name = ".".join(str(p) for p in loc[1:])
            problem = e.get("msg", "")
            if e.get("type") == "value_error" and problem.startswith("Value error, "):
                problem = problem[len("Value error, "):]  # our own validator text, without pydantic's prefix
            if e.get("type") == "string_too_long" and (limit := (e.get("ctx") or {}).get("max_length")):
                problem = f"{field_label(name)} is too long (at most {limit} characters)."
            if e.get("type") in ("string_too_short", "too_short") and (least := (e.get("ctx") or {}).get("min_length")) is not None:
                problem = _too_short(field_label(name), int(least), collection=e.get("type") == "too_short")
            if not any(f["field"] == name and f["problem"] == problem for f in fields):  # B-9: say each problem once
                fields.append({"field": name, "problem": problem})
        payload = body("invalid_input", "Some fields need fixing.") | {"fields": fields}
        return JSONResponse(payload, status_code=422)

    async def _db_unavailable(_: Request, exc: Exception):
        # B-4: a database outage is "try again shortly", not a generic 500 (the page would treat it as signed out).
        # Log the type and SQLSTATE only, never the exception text.
        log.error("database unavailable", extra={"error_type": type(exc).__name__,
                                                 "sqlstate": getattr(getattr(exc, "orig", None), "sqlstate", None)})
        return JSONResponse(
            body("service_unavailable", "We can't reach our database right now. Please try again in a minute."),
            status_code=503, headers={"Retry-After": "30"})

    @app.exception_handler(DBAPIError)
    async def _dbapi(request: Request, exc: DBAPIError):
        if is_connection_failure(exc):
            return await _db_unavailable(request, exc)
        raise exc  # timeouts, deadlocks, serialization failures: a 500 with its traceback, as before

    @app.exception_handler(PoolTimeout)
    async def _pool_timeout(request: Request, exc: PoolTimeout):
        return await _db_unavailable(request, exc)
