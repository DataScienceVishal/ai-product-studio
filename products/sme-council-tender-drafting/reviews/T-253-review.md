# T-253 review: per-tenant caps and rate limits (T-248 L3) plus T-256 nits

- Branch: `p/sme-council-tender-drafting/T-253`, head **a7b7143f** (code head 65152618 plus a NEXT.md line)
- Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-253` (11 files, +301/-36)
- Reviewer: reviewer agent, 2026-11-30

## Verdict: **CHANGES**

Most of the change is sound: the pack cap and the AI-queue cap are race safe, the 429 codes and Retry-After are right, and the
limiter keys are scoped per tenant and per route. Two problems block the merge. The first is a regression: this branch makes a
pack with an oversize citation read `ready` again, and a test assertion was removed to let it pass. The second is that the
per-pack requirement cap can be bypassed by un-removing rows. Both fixes are small.

## Evidence

- Backend, full suite on a7b7143f (Postgres 16 studio/studio, python3.13 venv, Azure env unset,
  `pytest -q -o addopts=""`): **2383 passed, 1 skipped, 2 xfailed, 0 failed** (504 s). This matches the builder's NEXT.md.
- Frontend: `npx vitest run` gives **244 passed (7 files)**. `npx tsc --noEmit` is clean (exit 0).
- Two throwaway probe tests (not committed, deleted after the run) confirmed C1 and C2 below:
  - C1: the `test_l1_oversize_citation_blocks_signoff_and_export` flow on this branch prints `STATUS ready`.
  - C2: with the cap at 2, add 2 rows, remove both, add 2 more, then PATCH the first two back to `proposed`. The result is
    `LIVE ROWS 4` (cap 2).

## Critical issues

### C1. Regression: a pack with an oversize citation reads `ready` again (claimcheck.py:1383)
- **Where:** `app/tender/claimcheck.py:1383`, `pack_checked`, has a hard-coded set of blocking reason codes:
  `{"evidence_removed", "claims_blocked", "over_limit", "not_checked", "missing_draft"}`. `gate.py:118` now reports oversize
  ids as `bad_citation` and no longer as `evidence_removed` (gate.py:121 filters them out of `gone`).
- **Why it matters:** on main, `test_l1_oversize_citation_blocks_signoff_and_export` asserted `pack_status != "ready"`, and
  it passed. This branch deletes that assertion (tests/test_tender_bughunt_t249.py:74) and adds a comment that accepts the
  new behaviour. So this is not a pre-existing gap being deferred. The branch itself reopens the T-256 C1 fail-closed
  behaviour on the status the user sees: the pack shows "ready", then sign-off and export refuse with 409. Export stays
  blocked, so there is no data-integrity hole, but the UI state contradicts the gate. That is what T-201 item 5 was written
  to prevent.
- **Fix:** add `"bad_citation"` to the set at claimcheck.py:1383. Better still, define one `BLOCKING_CODES` constant in
  gate.py and use it in both places, so the next new reason code cannot drift the same way. Restore the
  `assert pack_status(client, pid) != "ready"` line. The builder's note asks whether this can be a follow-up. My answer is
  no, because this diff causes the regression and the fix is one line.

### C2. The requirement cap is bypassed by un-removing rows (routes/tender.py, `edit_requirement`)
- **Where:** `edit_requirement` (routes/tender.py about 365-384) accepts `status: proposed|confirmed` on a `removed` row with
  no cap check. `add_requirement` (tender.py:351-355) and extraction (extract.py:446) count only non-removed rows.
- **Exploit:** repeat "add 300, remove 300" N times, then PATCH every removed row back to `proposed`. The pack now has
  300×N live rows, which is the exact L3 scenario (coverage, export-check and export doing O(n) work). The probe confirmed
  4 live rows with the cap at 2.
- **Fix:** in `edit_requirement`, when `r.status == "removed"` and the new status is not `removed`, run the same non-removed
  count under the pack lock it already holds (`_lock_pack`), and refuse with 409 `requirement_limit` at the cap. Factor the
  count into a helper shared by add, edit and extract. Add a test: remove, refill to the cap, then un-remove gives 409.

## What is correct (checked)

- **Pack cap race safety:** `pg_advisory_xact_lock("packs:<tenant>")` is held across count and insert. Packs are
  hard-deleted, so a delete frees a slot (tested). It counts every pack, signed and exported included. The spec says "live",
  but every pack counts towards storage and work, so this reading is acceptable.
- **AI-queue cap:** `_ai_slot` takes `aiq:<tenant>` last, after every other lock in all three callers (the pack row FOR
  UPDATE in check, then `extract:`, `draft:` and `check:` advisory locks). No path takes `aiq` first, so the lock order
  cannot deadlock. The count and the insert commit in the same transaction. The idempotent "return the live task" branch
  runs before the slot check, so a repeated call is never refused (tested). Only three `AITask(` construction sites exist
  (tender.py:315, 433, 540), and all are covered. Tasks stuck in `running` are reclaimed through `lease_until`
  (tender/runner.py:49), so a crashed worker cannot block a tenant for good. 429 `ai_queue_full` with `Retry-After: 30`.
- **Requirement cap in add:** the count runs under `_lock_pack`. Extraction takes the same pack row lock as its first
  statement and computes `existing` after it, so add and extract cannot both pass the cap. Removed rows are excluded from
  the count (tested). Extraction stops at the cap and finishes `done` rather than failing (tested).
- **Rate limits:** the key is `tender_<route>:<tenant_id>`, so the limit is per tenant and per route (both tested). It uses
  the shared `RateLimiter.check`, which gives 429 `rate_limited` with a computed `Retry-After`. On export it runs after the
  CSRF header check and before the pack row lock, so a limited caller never holds the lock.
- **Nits:** `bad_citation` names no made-up number (tested over 5 forms). `citation_unusable` is separate from
  `citation_outside_set`, on both the worker and edit paths, through one `citation_flags` helper. `text_truncated` is set
  on rows longer than 4000 characters. The duplicate BH-4 test was merged into the caps file. `mentioned_ids` now maps
  tokens of any length to one sentinel, and `_ANY` was widened to `[0-9]+`, so a token of 13 or more digits no longer
  splits into two ids.
- **Tenant isolation:** every new count filters on `tenant_id`. Each cap test checks that another tenant is unaffected.

## Suggestions (non-blocking)

1. **routes/tender.py:548:** `_rate(...)` sits above the docstring in `export_check`. The string is now a bare expression,
   and the route loses its `__doc__`/OpenAPI description. Move the call below the docstring.
2. **extract.py:446:** when `room == 0`, no rows are added, so no `cap_reached` flag appears anywhere. The user sees an
   extraction that "found nothing". Consider an `error_code`/task note such as `cap_reached`, or a pack-level message.
3. **Removed rows are still unbounded in storage.** Add/remove loops grow the table without limit, though they create no
   live work. A total-rows backstop (for example 3× the cap) would close this cheaply.
4. **The rate limit is per tenant, not per user,** so one busy member can lock teammates out of coverage for a minute. This
   matches the spec, but note it in DESIGN.
5. **Requirement and pack caps return 409, while the AI cap returns 429.** This is consistent with "conflict with state"
   and the frontend handles both. No change needed. The message texts are clear.

## To pass

Fix C1 (add `bad_citation` to the blocking set, ideally through a shared constant, and restore the `!= "ready"` assertion)
and C2 (cap check on un-remove, plus a test), then re-run the full suite.

## Re-review (branch head 7c110722, code head f2e4bed2)

### Verdict: **PASS**

- **C1 fixed.** `gate.BLOCKING_CODES` (gate.py:23) now includes `bad_citation`. `pack_checked` (claimcheck.py:1383) uses
  it instead of its own literal set. No other copy of the set remains in backend/app or frontend/src (grep). The
  `assert pack_status(client, pid) != "ready"` line is back in `test_l1_oversize_citation_blocks_signoff_and_export`, and
  it passes.
- **C2 fixed.** `edit_requirement` now counts non-removed rows under the pack lock it already holds (`_lock_pack`), after a
  `db.refresh(r)`, so it reads the committed status. A `removed -> proposed|confirmed` change at the cap returns 409
  `requirement_limit`. Edits to a removed row that do not change its status still go through, and so does an un-remove
  when there is room. The new `test_unremoving_a_requirement_respects_the_cap` covers both statuses, a plain edit, the
  room-available case and the other tenant.
- **Nit fixed.** In `export_check`, the docstring is first again and `_rate` comes after it.
- **No regressions.** The 33-line diff since 78aebf3c touches only the lines above and NEXT.md.
- **Suite on 7c110722** (Postgres 16 studio/studio, python3.13, Azure env unset, `pytest -q -o addopts=""`): **2384 passed,
  1 skipped, 2 xfailed, 0 failed** (515 s). That is one more test than the first review. The frontend has not changed
  since the first pass (vitest 244 passed, tsc clean).
- Suggestions 2 to 5 from the first review are still open and can go to the backlog.
