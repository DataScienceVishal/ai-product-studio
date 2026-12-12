"""Probes: /livez for liveness (no DB), /healthz for readiness and the Docker HEALTHCHECK (checks the DB)."""
from __future__ import annotations

import logging
import os
import socket
import struct
import threading
import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .. import __version__

log = logging.getLogger("app.health")
router = APIRouter(tags=["health"])

BROKER_PROBE_TIMEOUT = 0.5  # seconds
BROKER_LOG_EVERY = 60.0  # seconds between "parse broker unreachable" ERROR lines
_broker_log_lock = threading.Lock()
_broker_last_logged = float("-inf")


def probe_parse_broker() -> str:
    """"off" when no broker is configured, "ok" when the socket accepts a connection from the expected uid (PARSE_BROKER_UID,
    SO_PEERCRED), else "down". Connect-only: no header is sent (the broker closes such a connection quietly)."""
    path = os.environ.get("PARSE_BROKER_SOCKET", "").strip()
    if not path:
        return "off"
    try:
        want = int(os.environ.get("PARSE_BROKER_UID", ""))
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(BROKER_PROBE_TIMEOUT)
            s.connect(path)
            _pid, peer_uid, _gid = struct.unpack("3i", s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
        return "ok" if peer_uid == want else "down"
    except (OSError, ValueError):
        return "down"


@router.get("/livez")
async def livez():  # async: answered on the event loop, so it works even when every worker thread is busy
    """Liveness: the process is up. No database, so a busy pool never gets the replica restarted."""
    return {"status": "ok", "version": __version__}


@router.get("/healthz")
def healthz(request: Request):
    try:
        with request.app.state.db.engine.connect() as conn:
            conn.execute(text("select 1"))
        db_state = "ok"
    except SQLAlchemyError:
        log.exception("health check: database unreachable")
        db_state = "down"
    broker_state = probe_parse_broker()
    if broker_state == "down":
        # Not part of the status code: a parse-only fault must not pull the whole app out of traffic. Alert on this line.
        global _broker_last_logged
        with _broker_log_lock:
            now = time.monotonic()
            due = now - _broker_last_logged >= BROKER_LOG_EVERY
            if due:
                _broker_last_logged = now
        if due:
            log.error("health check: parse broker unreachable")
    status = 200 if db_state == "ok" else 503
    return JSONResponse({"status": "ok" if status == 200 else "degraded", "db": db_state, "parse_broker": broker_state,
                         "version": __version__},
                        status_code=status)


@router.get("/api/config")
def client_config(request: Request):
    """Runtime settings the SPA reads once at startup. The browser's abort comes from here, so it is the same number
    the startup guard checked against AI_DEADLINE_SECONDS (no build-time copy to keep in step)."""
    return {"api_timeout_seconds": request.app.state.settings.frontend_timeout_seconds,
            "billing_provider": request.app.state.billing.name,
            "billing_enabled": request.app.state.settings.billing_enabled}
