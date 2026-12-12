# T-413 review: export slot lease, wall-time cap, keyset indexes (T-401 R1-R3, security L-R1)

Branch `p/sme-council-tender-drafting/T-413`, head `75e922e8`, against `origin/main` `9145d9a8` (branch is up to date with main). Reviewer, 2026-12-12.

## Verdict: CHANGES

The lease, the per-acquire token and the migration are correct, and the tests are meaningful (mutation-checked below). One blocking issue: the new deadline path ends the HTTP response **cleanly**, so the product's own UI saves a truncated export as a valid-looking `my-data.json` containing `{}` with no error. That contradicts the claim in SECURITY.md and the build note that a truncated export "cannot be mistaken for a complete export". The fix is small (C1).

## Evidence

Environment: Python 3.12.3 venv with `pip install --require-hashes -r requirements-dev.txt` (FastAPI 0.165.0, Starlette 1.10.0, SQLAlchemy 2.1.9), local Postgres, `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test`, as CI does.

| Check | Result |
|---|---|
| `alembic upgrade head && alembic check && alembic downgrade base` | exit 0. `0020 -> 0021` applied, "No new upgrade operations detected", downgrade to base clean. `alembic heads`: `0021 (head)`, single head; main's latest is `0020` |
| `tests/test_account_export_stream_t401.py` | **14 passed** (9 old + 5 new), 14.7 s |
| Full backend suite, `python -m pytest -q -p no:cacheprovider --junitxml=...` | exit 0. junit: **tests 13,668, failures 0, errors 0, skipped 97 (66 skip + 31 xfail), passed 13,571**, 894 s. T-401 re-check baseline was 13,663 / 13,566: exactly +5, matching the 5 new tests |

Mutation check of the 5 new tests (scratch copy of the product, not committed):

| Mutation | Tests that fail |
|---|---|
| `release` ignores the token | `test_stale_release_does_not_free_the_new_holder` |
| deadline checks removed from `_export_stream` | `test_stalled_stream_stops_at_the_deadline_and_frees_the_slot` |
| lease expiry removed from `acquire` | `test_stale_release...`, `test_expired_slot...`, `test_cancelled_handler...` |
| none (control) | all 5 pass |

The tests use an injected or patched clock, not real sleeps (the cancelled-handler test waits on `threading.Event`s with a 5 s guard and one 0.2 s settle).

## What is right

- **Lease and token** (`app/export_slots.py:35-54`): acquire, expiry and release all run under one lock, and the token is compared by identity. So a late release of an expired, retaken slot is a no-op, and there is no race between expiry and release. `ExportResponse`'s `finally` and the handler's `except BaseException` both pass the token.
- **P14 (cancelled handler)** is now reproduced by a test. It shows the slot leaks (429), then frees after the lease (200). That is honest about the remaining failure mode instead of hiding it.
- **Deadline** (`routes/account.py:52-67`): it is checked before each table and after each page-sized chunk. The body can never be valid JSON once cut: the head always ends with `,`, and a cut inside a table has no `]`. The slot is released by `ExportResponse.finally` on the return path (tested, pool `checkedout() == 0`).
- **Migration 0021**: the chain is correct, the downgrade reverses the creates, and the `Index(...)` names on the models match, so `alembic check` is clean. The table is correctly `exports` (the T-401 review said `export_records`, which was the class-name slip).
- **R3**: the SECURITY.md wording on threads is now correct.

## Critical issues

### C1. A deadline-truncated export is a clean HTTP 200, and the UI saves it as `{}` without an error

- **Where:** `app/backend/app/routes/account.py:56` and `:67` (`return _truncated(...)`), together with `frontend/src/api.ts:89` and `frontend/src/pages/app.tsx:211-217`.
- **What happens:** `return` ends the generator normally. Starlette then sends the final `http.response.body` with `more_body: False`, and the new test asserts exactly that (`not sent[-1].get("more_body")`). Uvicorn writes the terminating zero-length chunk, so for any HTTP client the transfer **succeeded**: curl exits 0, and browsers raise no network error. A real mid-stream failure is different. The exception propagates, and the connection is closed without the terminator. So the SECURITY.md sentence and the docstring ("the same as a failure part-way") are not true at the HTTP level.
- **Why it matters:** the product's own client is the main consumer. `api()` does `response.json().catch(() => ({}))` and then, because the status is 200, returns `{}`. `download()` then saves `my-data.json` containing `{}` and shows no error. An owner whose export hits the cap (a large tenant on a slow link, which is exactly the case the cap exists for) gets an empty UK GDPR access file that looks like success. That is silent data loss in a compliance artefact, and it is the exact property the task asked to guarantee. (The UI already treated a mid-stream network failure the same way; the new, deliberate truncation path makes it reachable by design.)
- **Fix (both parts are small):**
  1. Server: make the cap abort the response instead of completing it. For example, raise a dedicated exception (such as `ExportDeadline`) from `_export_stream` after the WARNING, so the connection is closed without the final chunk (curl exit 18, browser `TypeError` on the body read). If you don't want an ERROR log line, catch it in `ExportResponse.__call__` and log once at WARNING; still do not let Starlette send `more_body: False`. Update the test to assert that no final `more_body: False` body message is sent (or that the error surfaces), and keep the invalid-JSON assertion.
  2. Frontend: `download()` must not save a body that failed to parse. Either fetch it with a dedicated helper that throws on a JSON parse failure, or check for the closing key (`"ai_tokens_this_month" in data`) and show "The export did not finish. Please try again." Add a unit test for it.
  3. Correct the SECURITY.md residual and the `_export_stream` docstring to match.

## Suggestions (not blocking)

- **S1. Test patches the global clock.** `tests/test_account_export_stream_t401.py:313`: `monkeypatch.setattr(account.time, "monotonic", clock)` patches the stdlib `time.monotonic` for the whole process, including the asyncio loop clock inside `asyncio.run(_drive(...))` and the limiter. It works today, but it is fragile. Inject the clock instead, for example through a module-level `_clock = time.monotonic` in `routes/account.py` that the test patches, or a `clock` passed through settings or app state.
- **S2. Misleading test name.** `test_stream_without_a_deadline_or_before_it_is_complete` (`:335`) never runs with `max_seconds=None`, and it uses an empty tenant, so the deadline loop never iterates past the head. Add a `max_seconds=None` case and a case with rows where the clock is just under the deadline.
- **S3. Enforce lease > cap.** `config.py:63-64` only comments "keep < slot age". Add a `model_validator` that rejects `account_export_max_seconds >= account_export_slot_max_age_seconds`, because a misconfiguration silently re-opens the overlap window.
- **S4. Document the remaining abuse bound (security).** After a lease expires while its stream is still blocked in `send`, the same tenant can start a second export, so there can be more than one live stream per tenant. This is bounded by `account_exports_per_hour` (3): at most 3 sockets and 3 buffered chunks per tenant per hour, and no DB connections. I accept that. Globally, one tenant can hold a slot for at most 3 x 600 s = 30 min per hour. So an attacker needs about 4 owner sign-ups (not 2) to keep both global slots busy continuously, where before T-413 the hold was unbounded. That is a real improvement and still Low. Say it in the SECURITY.md residual so the security re-check doesn't have to derive it.
- **S5. Redundant indexes and lock.** The single-column `ix_<t>_tenant_id` on the three tables is now a prefix of the new composite and could be dropped in a later migration. `op.create_index` without `CONCURRENTLY` blocks writes on `document_pages` while it builds. That is fine pre-launch, but note it before there is production data.
- **S6.** `ExportSlots._tenants` is now a property used only by tests. That's fine, but a `held()` name or a comment saying it is test-only would stop someone using it as live state (it includes expired entries).

## Re-check needs

C1 fixed (server abort plus frontend guard), with tests, and the full suite green again with the counts reported.
