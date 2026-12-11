"""Concurrency cap for the account export (T-401 round 2): at most one in flight per tenant and `limit` in the process.
Taken before the work starts and released by `ExportResponse` when the response ends, however it ends."""
from __future__ import annotations

import logging
import threading
import uuid

from starlette.requests import ClientDisconnect
from fastapi.responses import StreamingResponse

from .errors import AppError

log = logging.getLogger("app.account")


class ExportSlots:
    def __init__(self, limit: int):
        self.limit, self._tenants, self._lock = limit, set(), threading.Lock()

    def acquire(self, tenant_id: uuid.UUID) -> None:
        with self._lock:
            if tenant_id in self._tenants or len(self._tenants) >= self.limit:
                raise AppError(429, "export_in_progress", "An export is already running. Wait for it to finish, then "
                               "try again.", headers={"Retry-After": "30"})
            self._tenants.add(tenant_id)

    def release(self, tenant_id: uuid.UUID) -> None:
        with self._lock:
            self._tenants.discard(tenant_id)


def slots_for(app) -> ExportSlots:
    with _init_lock:
        if getattr(app.state, "export_slots", None) is None:
            app.state.export_slots = ExportSlots(app.state.settings.account_exports_concurrent_global)
        return app.state.export_slots


_init_lock = threading.Lock()


class ExportResponse(StreamingResponse):
    """A StreamingResponse that releases the export slot in `finally` (completion, error or client disconnect), without
    waiting for the garbage collector to close the body generator. A client that went away is logged at INFO, not as
    an error; a real failure still propagates (and is logged at ERROR by the app's error handler)."""

    def __init__(self, content, slots: ExportSlots, tenant_id: uuid.UUID, **kw):
        super().__init__(content, **kw)
        self._slots, self._tenant_id, self._source = slots, tenant_id, content

    def _abandoned(self) -> None:
        log.info("account export abandoned by the client", extra={"export_tenant_id": str(self._tenant_id)})

    async def __call__(self, scope, receive, send):
        done = False

        async def watch(message):
            nonlocal done
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                done = True
        try:
            await super().__call__(scope, receive, watch)
            if not done:  # the framework stopped the body because the client went away
                self._abandoned()
        except (ClientDisconnect, OSError):
            self._abandoned()
        finally:
            self._slots.release(self._tenant_id)
            close = getattr(self._source, "close", None)
            if close:
                try:
                    close()
                except Exception:  # generator still running in its thread: it holds no connection between pages
                    pass
