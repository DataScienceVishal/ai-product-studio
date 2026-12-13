# Review: p/sme-council-tender-drafting/T-443 (slice 1: F-5, F-6, F-7), head 8e98e943

Reviewer run, 2026-12-13. Diff: `git diff origin/main...8e98e943` (8 files, +197/-10).

## Verdict: CHANGES

The backend is good and could merge as is. One frontend rule (F-7) can leave a finished pack with no way to start the claim check
from the UI, which means no sign-off and no export. That has to be fixed before merge.

## Tests run (worktree at 8e98e943)
- Backend, the targeted files `tests/test_tender_gate.py tests/test_tender_caps_t253.py tests/test_tender_claimcheck.py`: all passed (109 tests, rc=0).
  The full suite is being run separately; I did not repeat it.
- Frontend `npx vitest run src/pages/tender.test.tsx`: 116 passed.

## What is right
- **F-6 (gate.py 177-197):** `pack_not_ready_text` gives plain English for drafting and checking, and one general sentence for any other
  state. It never prints the internal status. The gate's decision did not change: the same branch appends the same `pack_not_ready:` code,
  and `test_an_unknown_pack_status_fails_closed` still passes. Nothing else in the app parses the old text (grep for `not one export`
  turns up nothing outside tests).
- **F-5 (routes/tender.py 640-650):**
  - Both new queries filter on `me.tenant.id`: `scoped(AITask, ...)` for the tasks, plus explicit `tenant_id` filters on Requirement and on
    the Draft subquery. The pack was already fetched with `get_scoped` and locked FOR UPDATE above. Tenant isolation holds.
  - The "confirmed question with no draft" rule matches `draft.draftable()` exactly: confirmed, kind question, id NOT IN the tenant's drafts.
    It also matches the export gate, which needs a latest draft for every confirmed question. So the check is refused only for packs the
    gate would block anyway. A pack where every question was drafted (by AI, by hand, or with the no-evidence GAP_TEXT draft) gets through.
  - `Draft.requirement_id` is NOT NULL, so the NOT IN cannot silently match nothing because of a NULL.
  - Race with a draft task that has just finished: under READ COMMITTED each statement sees the latest commit. The worst case is a false
    409 `drafting_running` that clears on the next click. A wrong 202 cannot happen. A check task that is already live is still returned
    idempotently before the new checks, as before.
  - A single-question redraft (`kind="draft"` with `target_id`) also blocks the pack-wide check while it runs. That is conservative and correct,
    because the new version would make the check stale.
  - The claim-check logic itself (`to_check`, `_ai_slot`, the status change to `checking`) is unchanged.
- **Cap test edit (test_tender_caps_t253.py 117-125):** this does not weaken the test. Draft and redraft are still asserted to return 429
  `ai_queue_full`. The check route is still asserted to return 429 while the slot is full, now after the second question gets a hand-written
  draft. `_ai_slot` still runs after the refusal checks, so the cap is still exercised on the check route. Before the edit, the check
  assertion depended on an undrafted question, which the new 409 correctly refuses first.

## Critical issue (blocking)

### C-1. The frontend can lock "Check the claims" on a fully drafted pack, and the advice it shows leads nowhere
`app/frontend/src/pages/tender.tsx:40-52` (`claimCheckReady` / `checkWaitReason`), used at 347 and 399-401.

When the pack is `drafting`, the button is enabled only if the **most recent `draft` task among the last 10 tasks** (`/status` uses
`limit(10)`, routes/tender.py:403) has status `done`. That is a stand-in for "every question has a draft", and it is wrong in normal use:
1. **Every answer written by hand.** `PUT /requirements/{id}/draft` creates drafts without any draft task, and the cap test above does exactly this.
   There is no draft task, so the page shows "Do step 1 first". The user clicks "Draft the answers", and the server replies 409
   `nothing_to_draft` ("Every question already has a draft"). The user is stuck.
2. **A long-lived pack.** After several edit-and-check cycles (each one adds a claimcheck task), or after re-extraction, the draft task
   falls out of the last 10. This ends in the same dead end.
3. **The last draft task was a failed single-question redraft** while every question already has a draft from earlier. The page shows
   'Drafting did not finish. Use "Draft the answers" again first.', and that button again returns `nothing_to_draft`. The server would
   have accepted the check.

In each case the server would allow the check, but the UI never lets the request go out. The user cannot reach sign-off or export.
The build note mentions case 2 ("the server still decides"), but the server never gets the request, because the button is disabled.

**Fix (pick one):**
- (preferred) Have the server report the fact. For example, add `undrafted: int` (the same query as the route) to `/packs/{id}/status`
  or `pack_out`, and enable step 2 when the pack is `ready`, or when it is `drafting` with nothing busy and `undrafted == 0`. The hint can
  then say "N questions still have no draft". The new route query can share a helper with `draftable()`, so there is one rule.
- (minimum) Disable step 2 only while something is busy (`isBusy`), and leave "drafting incomplete" to the server's 409. That message
  already shows on the page, as the new F-5 frontend test proves.

Add frontend tests for: drafting state with no draft task in `tasks` but all questions drafted (step 2 enabled), and a failed redraft
task after a successful pack draft.

## Suggestions / follow-ups (do not block merge once C-1 is fixed)
- **F-1 (low, consistency).** The two copies of the rule (route query and `draft.draftable`) should share one helper, for example
  `draft.undrafted_query(tenant_id, pack_id)`, so they cannot drift apart.
- **F-2 (low, perf).** `NOT IN (SELECT requirement_id FROM drafts WHERE tenant_id = ...)` scans all of the tenant's drafts on every check
  click. The same pattern is in `draftable`. A correlated `NOT EXISTS (... Draft.requirement_id == Requirement.id)` uses the index on
  `drafts.requirement_id` and stays bounded by the pack. This is fine at current sizes.
- **F-3 (low, a11y).** When the AI hold is active, the button's `aria-describedby` points at `ai-hint`, while the check-hint span is still
  shown but not linked. Consider `aria-describedby="ai-hint check-hint"`. The hint is not a live region either, so the change from
  "still running" to enabled is not announced. A polite live region on the hint (or on the existing status line) would help.
- **F-4 (low, a11y).** The numbers are `aria-hidden`, and the `<ol>` carries the order. Tailwind preflight sets `list-style: none`, and
  Safari/VoiceOver then drops list semantics. Add `role="list"` to the `<ol>` so "1 of 3" is still announced.
- **F-5 (low).** A draft task stuck in `running` (a dead worker) now blocks the check until the runner reaps it. Confirm that the
  heartbeat/reaper requeues or fails stale draft tasks within minutes.
- **F-6 (process).** The build note says the full backend suite was not re-run after the cap-test fix. The separate full run should
  confirm this before merge.

## Re-check 1 (C-1 only, diff cc09635b..d7e94e17): PASS

- `tender.tsx:40-47`: `claimCheckReady` now returns false only while a `draft` task is queued or running. In every other case,
  including no draft task, a failed draft task, or one that has aged out of the last 10, step 2 is enabled and the server decides.
  This removes all three dead ends from C-1. The server's `drafting_incomplete` 409 is already shown on the page (F-5 frontend test).
  Other busy states still disable the button through the existing `busy` flag, as before.
- `checkWaitReason`: "Step 1 is still running" while drafting runs, and "Loading the pack..." before the status has loaded. Both are plain
  English, and `aria-describedby` is still linked.
- Tests: new `it.each` cases cover no draft task, a failed draft task, and a done draft task (all enabled, no hint), plus the running case
  (disabled, hint linked). Ran `vitest run src/pages/tender.test.tsx` in a fresh worktree at d7e94e17: 118 passed. `tsc --noEmit`: clean.
- Overall verdict: **PASS**, subject to the separate full backend run being green. Follow-ups F-1 to F-6 above still stand as non-blocking.
  One small addition: when the pack is busy for another reason, the button is disabled with no hint. This was already the case before this branch.
