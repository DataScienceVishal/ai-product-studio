"""One error shape for the whole API: {"error": code, "message": friendly text, "request_id": id}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .logs import request_id_var

log = logging.getLogger(__name__)


class AppError(Exception):
    task_tokens: tuple[int, int] = (0, 0)  # (input, output) a task handler used before it failed; read by the job runner

    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.headers = status, code, message, headers


def body(code: str, message: str) -> dict:
    return {"error": code, "message": message, "request_id": request_id_var.get()}


def install(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(body(exc.code, exc.message), status_code=exc.status, headers=exc.headers)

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
            fields.append({"field": ".".join(str(p) for p in loc[1:]), "problem": e.get("msg", "")})
        payload = body("invalid_input", "Some fields need fixing.") | {"fields": fields}
        return JSONResponse(payload, status_code=422)

    async def _db_unavailable(_: Request, exc: Exception):
        # B-4: a database outage is "try again shortly", not a generic 500 (the page would treat it as signed out).
        log.error("database unavailable", extra={"error_type": type(exc).__name__})  # never the exception text
        return JSONResponse(
            body("service_unavailable", "We can't reach our database right now. Please try again in a minute."),
            status_code=503, headers={"Retry-After": "30"})

    app.add_exception_handler(OperationalError, _db_unavailable)

    @app.exception_handler(DBAPIError)
    async def _dbapi(request: Request, exc: DBAPIError):
        if exc.connection_invalidated:
            return await _db_unavailable(request, exc)
        raise exc  # any other database error stays a 500 (the outer handler logs it)
