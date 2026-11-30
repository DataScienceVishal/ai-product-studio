"""Structured JSON logs with request ids. Never log secrets or personal data.

Log ids (user_id, tenant_id), never emails, names, passwords, tokens or document text.
Sensitive-looking keys passed as `extra` are redacted as a safety net.
"""
from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import re
import sys
import traceback
from datetime import datetime, timezone

from pydantic import ValidationError

from .textsafe import safe_loc

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
# One dict per request. Sync dependencies and endpoints run in separate threadpool calls, each with a
# copy of the context; the copies share this dict by reference, so bind() in one is seen by all.
_request_fields: contextvars.ContextVar[dict | None] = contextvars.ContextVar("request_fields", default=None)


def start_request_fields() -> contextvars.Token:
    return _request_fields.set({})


def end_request_fields(token: contextvars.Token) -> None:
    _request_fields.reset(token)


def bind(**fields: str) -> None:
    """Attach ids (never personal data) to every log line for the rest of this request."""
    current = _request_fields.get()
    if current is not None:
        current.update(fields)

# Whole key names (optionally prefixed, like new_password), so "input_tokens" is kept but "token" is not.
_SENSITIVE = re.compile(r"(?:\w+_)?(?:pass(?:word)?|token|secret|authori[sz]ation|cookie|api[-_]?key|e?mail|to)", re.I)
_DROP = {"color_message"}  # uvicorn adds a copy of the message with ANSI colour codes
_STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": request_id_var.get(),
            "tenant_id": "-",
        }
        entry.update(_request_fields.get() or {})
        for key, value in vars(record).items():
            if key not in _STANDARD and key not in _DROP and not key.startswith("_"):
                entry[key] = "[redacted]" if _SENSITIVE.fullmatch(key) else value
        if record.exc_info:
            entry["error"] = safe_exception(record.exc_info)
        return json.dumps(entry, default=str)


_MESSAGE_SAFE = (KeyboardInterrupt, SystemExit, GeneratorExit, TimeoutError, ConnectionError, BrokenPipeError,
                 asyncio.CancelledError)


def _short_plain(message: str) -> bool:
    """A message is kept only when it is short and holds no quote or newline, so it cannot carry a quoted value."""
    return len(message) < 80 and not any(c in message for c in "'\"`\n\r")


def safe_exception(exc_info) -> str:
    """Stack trace plus a message that can't carry personal data. Database errors can quote row values
    (for example 'Key (email)=(...) already exists'), so for those only the type and SQLSTATE are kept."""
    kind, error, tb = exc_info
    if error is None:
        return ""
    stack = "".join(traceback.format_tb(tb))
    orig = getattr(error, "orig", None)  # SQLAlchemy wraps the driver's error
    sqlstate = getattr(orig, "sqlstate", None) or getattr(error, "sqlstate", None)
    is_db_error = sqlstate is not None or type(error).__module__.startswith(("sqlalchemy", "psycopg"))
    if is_db_error:
        return f"{stack}{kind.__name__}: database error (sqlstate {sqlstate or 'unknown'}); details hidden"
    if isinstance(error, ValidationError):  # str(error) prints input_value='...' (document or model text): counts only
        found = [f"{e.get('type')}@{safe_loc(e.get('loc', ()))}"
                 for e in error.errors(include_input=False, include_context=False, include_url=False)]
        return f"{stack}{kind.__name__}: {error.error_count()} validation error(s): {'; '.join(found)[:500]}"
    if kind in _MESSAGE_SAFE or _short_plain(str(error)):
        return f"{stack}{kind.__name__}: {error}"
    return f"{stack}{kind.__name__}: message hidden (may quote document or model text)"


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    for name in ("uvicorn", "uvicorn.error"):  # route uvicorn's own lines through the JSON handler
        server_log = logging.getLogger(name)
        server_log.handlers.clear()
        server_log.propagate = True
    logging.getLogger("uvicorn.access").disabled = True  # our middleware writes the access line
