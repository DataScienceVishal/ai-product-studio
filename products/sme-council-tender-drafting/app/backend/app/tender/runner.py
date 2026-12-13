"""The ai_tasks job runner (DESIGN 4.6).

A worker claims a row with SELECT ... FOR UPDATE SKIP LOCKED, sets a lease, and runs the task's handler with no
transaction open. The handler calls `heartbeat()` before every model call, which extends the lease. A worker that
dies leaves status `running` with an expired lease; the next poll takes it over. A task that may already have been
billed is retried at most once (`attempts` caps at MAX_ATTEMPTS); after that it is failed, never looped.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable

from sqlalchemy import case, or_, select, update
from sqlalchemy.exc import DBAPIError, DisconnectionError, InterfaceError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.orm import sessionmaker

from ..errors import AppError
from .llm import TASK_USAGE
from ..tender_models import AITask

log = logging.getLogger("app.tender.runner")

LOOP_BACKOFF_MIN = 0.5  # T-437: floor of the back-off base, so poll_seconds=0 still backs off on consecutive errors
LOOP_BACKOFF_CAP = 30.0  # T-435: seconds, ceiling of the back-off after consecutive loop errors (a DB outage)
LOOP_LOG_WINDOW = 60.0  # at most one "ai worker loop error" line per window per process
_loop_log = {"last": float("-inf"), "suppressed": 0}
_loop_log_lock = threading.Lock()
MAX_ATTEMPTS = 2
# T-434: a requeued task may not be claimed again for this long, so the last allowed attempt is not spent while the database
# is still unstable. Stored in `lease_until` of the `queued` row (a queued row has no lease, so the column is free).
REQUEUE_DELAY = timedelta(seconds=3)
# Waits between tries of the final status write (T-397b, B-5): about 45 s in all, so a short DB outage ends with the task
# settled instead of sitting at "running" until its lease expires. Tests patch this to ().
FINAL_WRITE_BACKOFF: tuple[float, ...] = (1, 2, 4, 8, 12, 18)
# Spare seconds the lease must have beyond the whole backoff, so no other worker takes a task over mid-retry (T-411, L4).
LEASE_MARGIN_SECONDS = 30


class LeaseLost(Exception):
    """This worker no longer owns the task (its lease expired and another worker took it over). Stop quietly."""


# kind -> handler(sessions, task, heartbeat, provider) -> (input_tokens, output_tokens). Slices S4 to S6 register theirs.
# `provider` is the worker provider the Runner built (180 s limits); a handler never builds its own.
Handler = Callable[[sessionmaker, AITask, Callable[[], None], object], tuple[int, int]]

HANDLERS: dict[str, Handler] = {}
# kind -> hook(sessions, task), run when a task is failed as attempts_exhausted (the handler never got to clean up).
FAILURE_HOOKS: dict[str, Callable[[sessionmaker, AITask], None]] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Informational codes a handler may leave on a task that still ends "done" (T-261/T-281). Single source of truth.
CAP_REACHED = "cap_reached"          # the live-item cap dropped extracted items
BACKSTOP_REACHED = "backstop_reached"  # the total-rows backstop (incl. removed rows) dropped extracted items
PACK_MOVED_ON = "pack_moved_on"      # the pack was confirmed or signed while this run was away; its result was dropped (T-436)
NOTE_CODES = frozenset({CAP_REACHED, BACKSTOP_REACHED, PACK_MOVED_ON})


def claim_next(sessions: sessionmaker, lease: timedelta, now: datetime | None = None) -> AITask | None:
    """Take the oldest queued task, or a running one whose lease has expired. Returns a detached row or None."""
    now = now or _now()
    with sessions() as db:
        while True:
            # a queued row with a future lease_until is a T-434 requeue still in its not-before delay: skip it for now
            task = db.scalar(select(AITask).where(or_((AITask.status == "queued")
                                                      & (AITask.lease_until.is_(None) | (AITask.lease_until <= now)),
                                                      (AITask.status == "running") & (AITask.lease_until < now)))
                             .order_by(AITask.created_at).limit(1).with_for_update(skip_locked=True))
            if task is None:
                db.rollback()
                return None
            if task.attempts >= MAX_ATTEMPTS:  # a possibly-billed task is retried once, then stops
                task.status, task.error_code, task.lease_until = "failed", "attempts_exhausted", None
                db.commit()
                db.expunge(task)
                _run_failure_hook(sessions, task)
                continue
            # error_code=None: a note left by a dead earlier attempt must not survive a takeover (T-281)
            task.status, task.lease_until, task.attempts, task.error_code = "running", now + lease, task.attempts + 1, None
            db.commit()
            db.refresh(task)
            db.expunge(task)
            return task


def _run_failure_hook(sessions: sessionmaker, task: AITask) -> None:
    hook = FAILURE_HOOKS.get(task.kind)
    if hook is None:
        return
    try:
        hook(sessions, task)
    except Exception:
        log.error("ai task failure hook crashed", extra={"task": str(task.id), "kind": task.kind}, exc_info=True)


def _owned(task: AITask):
    """Fence: only the attempt that claimed the row may touch it. A takeover bumps `attempts`."""
    return (AITask.tenant_id == task.tenant_id, AITask.id == task.id, AITask.attempts == task.attempts,
            AITask.status == "running")


def extend_lease(sessions: sessionmaker, task: AITask, lease: timedelta) -> None:
    with sessions() as db:
        result = db.execute(update(AITask).where(*_owned(task)).values(lease_until=_now() + lease))
        db.commit()
    if result.rowcount == 0:
        raise LeaseLost(str(task.id))


def _transient(error: Exception) -> bool:
    """Only a connection-level failure can succeed on a later try; DataError, IntegrityError and the like never will (T-411, L2)."""
    return isinstance(error, (OperationalError, InterfaceError, DisconnectionError, PoolTimeoutError)) or (isinstance(error, DBAPIError) and error.connection_invalidated)


def will_requeue(error: BaseException, task: AITask) -> bool:
    """True when `run_one` will put this task back in the queue for `error` (T-434): a transient database error on an attempt
    that is not the last. A handler must not run its own cleanup then (it would move the pack out of its in-progress state
    while a live task still says the work is going on); the rerun does that work. One rule, used by the runner and handlers."""
    return isinstance(error, SQLAlchemyError) and _transient(error) and task.attempts < MAX_ATTEMPTS


def _already_finished(sessions: sessionmaker, task: AITask, status: str, code: str | None) -> bool:
    with sessions() as db:
        row = db.execute(select(AITask.status, AITask.attempts, AITask.error_code).where(AITask.tenant_id == task.tenant_id, AITask.id == task.id)).first()
    if row is None or row.status != status or row.attempts != task.attempts:
        return False
    # the attempts-exhausted reap fails a task without bumping attempts: only our own error code proves the write was ours (T-411, C1)
    return status != "failed" or row.error_code == code


def _already_queued(sessions: sessionmaker, task: AITask) -> bool:
    with sessions() as db:
        row = db.execute(select(AITask.status, AITask.attempts).where(AITask.tenant_id == task.tenant_id, AITask.id == task.id)).first()
    return row is not None and row.status == "queued" and row.attempts == task.attempts


def _finish(sessions: sessionmaker, task: AITask, status: str, code: str | None, tin: int, tout: int,
            retried: bool = False, not_before: datetime | None = None) -> bool:
    if status == "done" and code is None:  # a handler may leave an informational note (NOTE_CODES, T-261/T-281); keep only those
        code = case((AITask.error_code.in_(sorted(NOTE_CODES)), AITask.error_code), else_=None)
    with sessions() as db:
        result = db.execute(update(AITask).where(*_owned(task))
                            .values(status=status, error_code=code, lease_until=not_before,
                                    input_tokens=AITask.input_tokens + tin, output_tokens=AITask.output_tokens + tout))
        db.commit()
    if result.rowcount == 0:
        # an earlier try of this same write landed but its acknowledgement was lost: the result was kept (T-411, L3)
        if retried and _already_finished(sessions, task, status, code):
            log.info("ai task already finished; an earlier final write landed", extra={"task": str(task.id)})
            return True
        if status != "queued" and _already_queued(sessions, task):
            # our own requeue landed first (its acknowledgement was slow), so this later write has nothing to settle
            log.info("ai task was already requeued; nothing to settle", extra={"task": str(task.id)})
            return False
        log.warning("ai task result dropped: lease lost", extra={"task": str(task.id)})
        return False
    return True


def _finish_retrying(sessions: sessionmaker, task: AITask, status: str, code: str | None, tin: int, tout: int,
                     not_before: datetime | None = None) -> bool:
    """`_finish` that survives a short database outage. Safe to repeat: the UPDATE is fenced on (attempts, status=running),
    so a write that did land makes every later try a no-op (rowcount 0), tokens are never added twice and a task is never
    finished twice. If every try fails the task is left `running` and the lease takeover (attempts cap) still applies."""
    delays = iter(FINAL_WRITE_BACKOFF)
    retried = False
    while True:
        try:
            return _finish(sessions, task, status, code, tin, tout, retried=retried, not_before=not_before)
        except SQLAlchemyError as error:
            delay = next(delays, None) if _transient(error) else None
            if delay is None:
                log.error("ai task final write failed; the lease will expire and it will be retried",
                          extra={"task": str(task.id)}, exc_info=True)
                return False
            log.warning("ai task final write failed; retrying", extra={"task": str(task.id), "in_seconds": delay})
            time.sleep(delay)
            retried = True


def run_one(sessions: sessionmaker, lease: timedelta, handlers: dict[str, Handler] | None = None,
            now: datetime | None = None, provider=None) -> bool:
    """Claim and run one task. Returns False when there was nothing to do."""
    task = claim_next(sessions, lease, now)
    if task is None:
        return False
    handler = (handlers if handlers is not None else HANDLERS).get(task.kind)
    if handler is None:
        _finish_retrying(sessions, task, "failed", "no_handler", 0, 0)
        return True
    usage = [0, 0]  # T-436: what the model billed so far, kept by run_task (see llm.TASK_USAGE)
    token = TASK_USAGE.set(usage)
    try:
        handler_tin, handler_tout = handler(sessions, task, lambda: extend_lease(sessions, task, lease), provider)
    except LeaseLost:
        log.warning("ai task lease lost; another worker owns it", extra={"task": str(task.id)})
    except AppError as error:  # budget refusals, truncation, invalid output: fixed codes, no document text
        # T-440/T-446: `usage` holds every billed call of this attempt (all go through llm._note_usage) and is the one source
        # recorded. `error.task_tokens` is a handler's own tally (for drafts it also counts earlier drafts of this attempt), so
        # it should never be higher; if it is, keep `usage` and log the mismatch (counts only) rather than mix the two.
        tin, tout = usage
        if error.task_tokens[0] > tin or error.task_tokens[1] > tout:
            log.warning("ai task error tokens above billed usage", extra={
                "task": str(task.id), "kind": task.kind, "usage": list(usage), "error_tokens": list(error.task_tokens)})
        _finish_retrying(sessions, task, "failed", error.code[:40], tin, tout)
    except TimeoutError:  # a deadline expired (on Python 3.11+ asyncio.TimeoutError is this same class)
        log.error("ai task timed out", extra={"task": str(task.id), "kind": task.kind}, exc_info=True)
        _finish_retrying(sessions, task, "failed", "timeout", usage[0], usage[1])  # T-439: keep what was billed
    except SQLAlchemyError as error:
        # T-434: the model may already have answered, but the handler's own database write hit a short outage. On the first
        # attempt, put the task back in the queue: handlers are rerun-safe (a lease takeover reruns them, DESIGN 4.6), so a later
        # poll repeats it once the database is back. A non-transient error, or the last allowed attempt, ends as before.
        if will_requeue(error, task):
            log.warning("ai task hit a transient database error; requeued", extra={"task": str(task.id), "kind": task.kind},
                        exc_info=True)
            _finish_retrying(sessions, task, "queued", None, usage[0], usage[1], not_before=_now() + REQUEUE_DELAY)  # T-436: keep attempt 1's tokens
        else:
            log.error("ai task crashed", extra={"task": str(task.id), "kind": task.kind}, exc_info=True)
            _finish_retrying(sessions, task, "failed", "internal", usage[0], usage[1])  # T-439: keep what was billed
    except Exception:
        log.error("ai task crashed", extra={"task": str(task.id), "kind": task.kind}, exc_info=True)
        _finish_retrying(sessions, task, "failed", "internal", usage[0], usage[1])  # T-439: keep what was billed
    else:
        # T-455: the success path records `usage` too, so it matches the error path. The handler's own tally should be equal.
        tin, tout = usage
        if handler_tin != tin or handler_tout != tout:
            log.warning("ai task result tokens differ from billed usage", extra={
                "task": str(task.id), "kind": task.kind, "usage": list(usage), "handler_tokens": [handler_tin, handler_tout]})
        _finish_retrying(sessions, task, "done", None, tin, tout)
    finally:
        TASK_USAGE.reset(token)
    return True


class Runner:
    """`threads` workers polling the queue. threads=0 starts nothing (tests drive run_one directly)."""

    def __init__(self, sessions: sessionmaker, threads: int, lease_seconds: int, poll_seconds: float = 2.0,
                 handlers: dict[str, Handler] | None = None, provider=None):
        if lease_seconds <= sum(FINAL_WRITE_BACKOFF) + LEASE_MARGIN_SECONDS:  # T-411, L4: else a takeover could run the model twice
            raise ValueError(f"lease_seconds ({lease_seconds}) must exceed the final-write backoff "
                             f"({sum(FINAL_WRITE_BACKOFF)} s) plus {LEASE_MARGIN_SECONDS} s")
        self.provider = provider
        self.sessions, self.lease, self.poll = sessions, timedelta(seconds=lease_seconds), poll_seconds
        self.handlers, self.stop_event = handlers, threading.Event()
        self.threads = [threading.Thread(target=self._loop, name=f"ai-worker-{i}", daemon=True) for i in range(threads)]

    def start(self) -> None:
        for thread in self.threads:
            thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        for thread in self.threads:
            thread.join(timeout=5)

    def _loop_error(self, failures: int) -> float:
        """T-435: log a loop error at most once per LOOP_LOG_WINDOW per process (traceback only on the first line of a window,
        the next emitted line carries the suppressed count); return the back-off wait in seconds (poll, doubling, capped)."""
        now = time.monotonic()
        with _loop_log_lock:
            if now - _loop_log["last"] >= LOOP_LOG_WINDOW or _loop_log["last"] == float("-inf"):
                suppressed, _loop_log["suppressed"], _loop_log["last"] = _loop_log["suppressed"], 0, now
                emit = True
            else:
                _loop_log["suppressed"] += 1
                emit = False
        if emit:
            note = f" ({suppressed} similar errors suppressed)" if suppressed else ""
            log.error("ai worker loop error%s", note, exc_info=True)  # inside the except block: traceback of this error
        return min(max(self.poll, LOOP_BACKOFF_MIN) * (2 ** min(failures - 1, 10)), max(LOOP_BACKOFF_CAP, self.poll))

    def _loop(self) -> None:
        failures = 0
        while not self.stop_event.is_set():
            try:
                busy = run_one(self.sessions, self.lease, self.handlers, provider=self.provider)
                failures = 0
            except Exception:
                failures += 1
                self.stop_event.wait(self._loop_error(failures))
                continue
            if not busy:
                self.stop_event.wait(self.poll)
