# T-452 / T-457 build note

Branch `p/sme-council-tender-drafting/T-452`. No backend behaviour change.

## Changes
- **New e2e** `app/tests/e2e/tender_flagfirst.cjs` (registered in `app/scripts/e2e.sh`, last of the looped specs). Fake AI marks an edited-in sentence with a figure the evidence lacks (no citation) as unsupported. Flow: two answers flagged; "To review: 1 sentence" and "Next answer to review (1 left)"; one-click Remove; "No flagged sentences left" and fixed note; the next-answer link; Rewrite and Save; re-check; no review card; sign-off button enabled and clicked; export button shows.
- **Product bug found by that e2e and fixed:** `app/frontend/src/ui.tsx` `usePath` tracked only the pathname, so moving from `/draft?id=A` to `/draft?id=B` (the "Next answer to review" link) changed the address bar but left answer A on screen. It now re-renders on a query change. Test: `app/frontend/src/routing.test.tsx` (last describe).
- (a) `tender_flow.cjs` zero-flag check now first waits for the `next-review` line "No other answers have flagged sentences." (needs pack status and coverage loaded) before asserting no review card and no "To review:".
- (c) T-450 nits: attested sentences are listed outside the review card (`tender.tsx` `attested-list`, shown whenever any exist, even with no card); misindented comment restored (`tender.tsx` ~L1040). Vitest: `tender.f9.test.tsx` tests 6 and 6b query the list outside the card; new 6c covers "all flagged attested, no card, list still shown".
- (d) `T-451b-build.md` now says 21 PASS.
- T-457 L1: check hint wrapped in an always-rendered `<span role="status" aria-live="polite">` (`tender.tsx` ~L421). L2: the JSX comment moved off the `<ol>` line (now a `//` comment inside the parentheses, `tender.tsx` ~L412), so no whitespace text node. L3: `test_tender_t445.py::_validation_line` asserts with a clear message instead of bare StopIteration. L4: `draft.py::count_undrafted` uses `select(func.count(Requirement.id))` with the same filters directly.

## Tests (on the branch tree)
- Backend: `cd app/backend && .venv/bin/python -m pytest -q -p no:cacheprovider` (DB starter_test): 13739 passed, 72 skipped, 0 failed (counted from the progress dots; -q config prints no summary line).
- Frontend: `cd app/frontend && npx vitest run`: 13 files, 449 passed. `npx tsc --noEmit`: clean. `npm run build`: OK.
- E2E: `cd app && bash scripts/e2e.sh` (DB starter_e2e): exit 0, 22 `E2E PASS` lines (21 before plus the new one), 0 FAIL.
