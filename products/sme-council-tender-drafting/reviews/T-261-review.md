# T-261 review: cap note, total-rows backstop, per-tenant rate-limit note

- Branch: `p/sme-council-tender-drafting/T-261`
- Reviewed HEAD: `71c7b9dcd909121729e6d7aeee34e9f71b3f0c4c` (diff `main...HEAD -- products/`, 8 files, +123/-4)
- Reviewer: reviewer agent, 2026-12-01
- Scope: T-253 review suggestions 2 to 4

## Verdict: PASS

## Evidence

| Check | Result |
|---|---|
| Backend `pytest -q -o addopts=""` (Python 3.13 venv, Postgres `starter_test`) | **4664 passed, 1 skipped, 8 xfailed** in 416 s |
| Frontend `npx vitest run` | **7 files, 269 tests passed** |
| Frontend `npx tsc -b` | clean, exit 0 |

## Summary

- **Suggestion 2 (cap note):** when the cap drops items, including `room == 0`, `_extract` sets `error_code = cap_reached` on its own task row. It uses the `_owned` fence and runs in the same transaction as the row writes, so the note and the rows commit or roll back together. `runner._finish` keeps that code on a `done` result. The checklist shows an info notice when the latest extract task is `done` with `cap_reached` and nothing is busy.
- **Suggestion 3 (backstop):** all rows, including removed ones, are capped at `cap x tender_requirement_rows_backstop_multiplier` (default 3). This applies on `POST /packs/{id}/requirements` and in the extraction `room` calculation. Those two places are the only code that creates `Requirement` rows (checked with grep), so nothing else needs the backstop.
- **Suggestion 4:** the DESIGN threat-model row now says the heavy-read limit is per tenant, and documents the cap note and the backstop.

## Points checked closely

1. **`runner._finish` rewriting `error_code` for every kind of task.** The rewrite applies only when `status == "done" and code is None`. It is a SQL `CASE` that keeps the existing value only if it is exactly `cap_reached`, and sets NULL otherwise. Before this change, a success always wrote NULL, so the only new behaviour is keeping `cap_reached`. No other handler writes that code (grep: only `extract.py:458`).
   - Failed results still pass their own code (`no_handler`, AppError codes, `internal`).
   - `attempts_exhausted` is written by `claim_next`, not `_finish`, so it is unaffected.
   - On lease-lost, `_finish` is not called, and the fenced update in `_extract` matches 0 rows, so nothing changes there.
   - Postgres evaluates `CASE` against the row as it was before the update, which is the intended semantics.
   - **No regression found.**
2. **Lock order (T-200).**
   - The add route counts both live and total rows after `_lock_pack`, so two concurrent adds cannot both pass the backstop.
   - Extraction takes the pack lock first, then the requirement rows, then the `ai_tasks` row (the cap-note update).
   - No path locks `ai_tasks` and then the pack. `claim_next`, `extend_lease` and `_finish` each touch only `ai_tasks`, in their own short transactions, and none of them runs while `_extract`'s final transaction is open. There is no deadlock cycle.
   - Counting uses the indexed `pack_id` column. Counts are bounded at 900 rows per pack by design.
3. **Frontend notice.**
   - `/status` returns tasks newest first (`created_at desc`, limit 10), so `find(kind === "extract")` returns the latest extract.
   - The notice is hidden while the pack is busy.
   - `FailedTask` fires only for `status === "failed"`, so a `done` task carrying `cap_reached` never shows as an error.
   - A later run that is not capped clears the note. A test covers this.
4. **Tests.** They cover the behaviour: `room == 0`, a partly capped run, a normal run with no note, a re-run that clears the note, the add-route backstop (including the message and that another tenant is unaffected), and extraction stopping at the backstop with exact row counts. The frontend test checks both the shown and the hidden state.

## Critical issues

None.

## Suggestions (non-blocking)

1. **`runner.py:93`** hard-codes `"cap_reached"`, while `extract.py:27` defines `CAP_REACHED`. Define the constant once, in `runner` (for example `INFO_CODES = {"cap_reached"}`), and import it in `extract`. Otherwise a rename in one place silently breaks the other.
2. **A note can survive from an earlier attempt.** `claim_next` does not clear `error_code` when it takes over an expired lease. Suppose attempt 1 commits its rows and `cap_reached`, then dies before `_finish`. If the user then makes room and the takeover attempt is not capped, `_finish` still keeps `cap_reached`. This is rare and only means a stale info notice, but setting `error_code=None` in `claim_next`, where it sets `running`, closes it.
3. **The notice text is wrong when the backstop is what bites.** `tender.tsx:407` says "The checklist is full (N items) ... Remove items you don't need". When the total-rows backstop drops the items, N can be well below the cap, and removing items does not help, because removed rows still count. The new frontend test even renders "full (1 item)". If the backstop case ever matters, give it its own code (for example `row_limit`) or wording such as "restore or edit removed items". The backstop is 900 rows by default, so this is cosmetic for now.
4. **No direct runner unit test for `_finish`.** No test checks that a `done` task of another kind, carrying some other pre-existing `error_code`, ends with NULL. The full suite passes, but one small test would pin down the `CASE` contract.
5. **`tender.test.tsx`** checks the absence of the notice with a fixed 50 ms wait. It is acceptable, but waiting for the status fetch to resolve (for example on a rendered status-dependent element) would be less timing-dependent.
