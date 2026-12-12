"""Concurrency cap for the account export (T-401 round 2): at most one in flight per tenant and `limit` in the process.
Taken before the work starts and released by `ExportResponse` when the response ends, however it ends."""
from __future__ import annotations

import logging
import threading
import time
import uuid
from typing import Callable

from starlette.requests import ClientDisconnect
from fastapi.responses import StreamingResponse

from .errors import AppError

log = logging.getLogger("app.account")


class ExportSlots:
    """Slots with a lease (T-413). Each acquire stores a token and a monotonic acquire time; a slot older than
    `max_age` seconds is treated as free on the next acquire, so a missed release (request task cancelled while the
    handler runs) or a client that trickles forever cannot hold a slot for ever. `release(tenant, token)` frees the
    slot only if the token still matches, so a late release of an expired, retaken slot leaves the new holder alone."""

    def __init__(self, limit: int, max_age: float = 600.0, clock: Callable[[], float] = time.monotonic):
        self.limit, self.max_age, self._clock = limit, max_age, clock
        self._held: dict[uuid.UUID, tuple[object, float]] = {}
        self._lock = threading.Lock()

    @property
    def _tenants(self) -> set:  # the tenants holding a slot (expired ones included until the next acquire)
        with self._lock:
            return set(self._held)

    def acquire(self, tenant_id: uuid.UUID) -> object:
        with self._lock:
            now = self._clock()
            for t, (_, at) in list(self._held.items()):
                if now - at >= self.max_age:
                    del self._held[t]
                    log.warning("account export slot expired and was taken back",
                                extra={"export_tenant_id": str(t)})
            if tenant_id in self._held or len(self._held) >= self.limit:
                raise AppError(429, "export_in_progress", "An export is already running. Wait for it to finish, then "
                               "try again.", headers={"Retry-After": "30"})
            token = object()
            self._held[tenant_id] = (token, now)
            return token

    def release(self, tenant_id: uuid.UUID, token: object) -> None:
        with self._lock:
            held = self._held.get(tenant_id)
            if held is not None and held[0] is token:
                del self._held[tenant_id]


def slots_for(app) -> ExportSlots:
    with _init_lock:
        if getattr(app.state, "export_slots", None) is None:
            app.state.export_slots = ExportSlots(app.state.settings.account_exports_concurrent_global,
                                                    app.state.settings.account_export_slot_max_age_seconds)
        return app.state.export_slots


_init_lock = threading.Lock()


class ExportResponse(StreamingResponse):
    """A StreamingResponse that releases the export slot in `finally` (completion, error or client disconnect), without
    waiting for the garbage collector to close the body generator. A client that went away is logged at INFO, not as
    an error; a real failure still propagates (and is logged at ERROR by the app's error handler)."""

    def __init__(self, content, slots: ExportSlots, tenant_id: uuid.UUID, token: object, **kw):
        super().__init__(content, **kw)
        self._slots, self._tenant_id, self._token, self._source = slots, tenant_id, token, content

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
            self._slots.release(self._tenant_id, self._token)
            close = getattr(self._source, "close", None)
            if close:
                try:
                    close()
                except Exception:  # generator still running in its thread: it holds no connection between pages
                    pass
