# T-443 slice 1: build note (findings F-5, F-6, F-7 from T-385)

Branch `p/sme-council-tender-drafting/T-443`. Not merged.

## What changed
- F-6: `gate.py` gains `pack_not_ready_text(status)`. The `pack_not_ready` reason is now plain English for every state
  (drafting and checking get their own advice; any other state gets a general sentence and never prints the internal status).
- F-5: `POST /api/packs/{id}/check` now refuses with 409 instead of a silent 202 when (a) a draft task is queued or running
  (`drafting_running`: "Drafting has not finished: wait for it to end, then check the claims.") or (b) a confirmed question has no
  draft (`drafting_incomplete`: "Drafting has not finished: draft the answers again first. N question(s) still have no draft.").
  Chosen over "check what exists" because a partial check would leave sign-off blocked anyway. Gate and claim-check logic untouched.
  The pack page shows the server message through the existing error path.
- F-7: pack page "Next step" is a numbered list: 1 Draft the answers, 2 Check the claims, 3 Coverage and sign-off. "Check the claims"
  is disabled until drafting has finished (pack `ready`, or `drafting` with nothing running and the last draft task `done`), with a
  visible reason linked by `aria-describedby`. Disabled buttons are labelled and announced; the reason is plain text beside them.
- Existing test `test_ai_task_cap_covers_draft_redraft_and_check` adjusted: its check URL previously relied on an undrafted question.

## Files
app/backend/app/routes/tender.py, app/backend/app/tender/gate.py, app/frontend/src/pages/tender.tsx,
tests: backend test_tender_gate.py, test_tender_claimcheck.py, test_tender_caps_t253.py; frontend tender.test.tsx.

## Tests
- Backend full suite (before the one test-only fix above): 13701 passed, 31 xfailed, 72 skipped, 1 failed (the cap test, then fixed;
  that file re-run: 57 passed). New tests: 3 backend (1 gate, 2 check refusals), 5 frontend.
- Frontend: vitest 373 passed (12 files), `tsc --noEmit` clean, `npm run build` OK.

## Left / to confirm
- The silent no-op in T-385 was seen with the scripted AI; the root cause was not reproduced in the handler (it does check existing
  drafts), so the fix is the clear refusal. Confirm live.
- Per-question "has draft" is not in the requirements API; the frontend uses the last draft task status. A pack whose draft task
  history has aged out of the 10 most recent tasks would show the "Do step 1 first" reason; the server still decides.
- Full backend suite was not re-run end to end after the cap-test fix (27 min run); only that file was re-run.
