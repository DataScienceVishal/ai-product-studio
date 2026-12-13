# Review: p/sme-council-tender-drafting/T-452 (T-452 + T-457)

Reviewer, 2026-12-13. Head abcfa645, diffed against origin/main (`git diff origin/main...HEAD`, 11 files, +146/-22).

**Verdict: PASS**

## Summary

- T-452 (a) zero-flag e2e now waits for the `next-review` line first; (b) new browser e2e `tender_flagfirst.cjs`; (c) attested sentences listed outside the review card, comment indentation restored; (d) T-451b-build.md count corrected.
- T-457 L1 live region around the check hint; L2 JSX comment moved off the `<ol>` line; L3 clear assertion instead of bare StopIteration; L4 `count_undrafted` counts `Requirement.id` directly.
- Real product bug fixed: `usePath` ignored query-only navigation, so "Next answer to review" (`/draft?id=A` -> `/draft?id=B`) left answer A on screen.

## Evidence (run by the reviewer on the branch tree, worktree at abcfa645)

- Vitest: 13 files, **449 passed**. `tsc --noEmit`: clean.
- Backend (Postgres 16, starter_test): `test_tender_t445.py`, `test_tender_ai_gate.py`, `test_tender_claimcheck.py`, `test_tender_review.py`, `test_tender_t266.py`, `test_tender_caps_t253.py` (every test file that touches undrafted/count_undrafted): **155 passed, 0 failed**. Full backend suite not re-run (builder reports 13739/0).
- E2E `E2E_ONLY=tender_flagfirst`: PASS, then PASS twice more in one run (3/3, no flakes seen).
- Mutation check: with `ui.tsx` reverted to origin/main, `tender_flagfirst` **FAILS** (timeout waiting for "To review" on answer 2). So the e2e really guards the usePath fix. File restored afterwards.
- Full 22-scenario e2e not re-run (time box); builder reports 22 PASS.

## Focus areas

**usePath (`app/frontend/src/ui.tsx` L26-36).** State now holds pathname+search; return value is still `normalise(pathname)`, so `App`'s `path` and any effect keyed on it are unchanged by query-only moves (no extra effect runs). `setLocation` with an equal string bails out, so no render loop. `takeToken` uses `replaceState` without dispatching popstate, so it does not trigger a re-render either. The only same-path query navigation in the app today is draft -> draft, and `DraftPage` renders `<DraftPageView key={id} ...>` (tender.tsx L998), so the view remounts and no per-answer state (`carried`, `fixed`, rewrite form) leaks from A to B. Correct.

**tender_flagfirst.cjs.** Exercises To review (count, item text, `data-verdict`), Next answer link "(1 left)", one-click Remove (sentence gone from the body, "No flagged sentences left", fixed note), navigation through the Next link (the path that was broken), Rewrite + Save, re-check, no card after re-check, sign-off button enabled and clicked, export appears. Uses `waitFor` throughout, no sleeps. Good.

**Live region.** Wrapper `<span role="status" aria-live="polite">` is always rendered and the hint (still `id=CHECK_HINT_ID`, the button's `aria-describedby` target) is inside it. Fine.

**count_undrafted.** Same filters and same `undrafted_clause`, tenant-scoped; t445 tests cover count/draftable agreement and cross-tenant isolation. Correct.

## Critical issues

None.

## Suggestions (low, can go to a follow-up)

1. `app/backend/app/tender/draft.py` L531-532: the four filters are now copied from `confirmed_questions` (L520-521), with a comment saying "same filters". T-445 F-1's goal was one shared rule; a future change to `confirmed_questions` (for example a soft-delete filter) would silently miss the count and the check gate would disagree with `draftable`. Prefer reusing it: `confirmed_questions(tenant_id, pack_id).with_only_columns(func.count(Requirement.id)).where(undrafted_clause(tenant_id))`, or factor the filters into one `_confirmed_question_filters()` list used by both. The existing t445 agreement test would then guard it.
2. `PackPage`, `ChecklistPage`, `CoveragePage` (tender.tsx L314, L524, L1359) pass `id` without `key={id}`. No same-path query link exists for them today, but now that query changes re-render, a future `/pack?id=X` -> `/pack?id=Y` link would show stale per-pack state. Add `key={id}` for symmetry with `DraftPage`.
3. `tender_flagfirst.cjs` after the re-check only opens answer 1; the sign-off being enabled covers answer 2 indirectly. Optional: also assert answer 2 has no review card.
4. The attested list is hidden when the pack is `locked` (same guard as the card). After sign-off it might be useful to still see which sentences were attested; product call, not a bug.
