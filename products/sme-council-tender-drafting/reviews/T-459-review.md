# Review: p/sme-council-tender-drafting/T-459 (head ddc812b9)

Reviewer, 2026-12-13. Diff `origin/main...ddc812b9`: scripted_ai.py (+19/-1), test_scripted_claimcheck_t458.py (rewritten, 7 tests),
new tender.t459.test.tsx (3 tests), tender_flagfirst.cjs (+13/-2), build note. Covers T-458 review suggestions 1-4.

## Summary
Test-and-fake-only follow-up. All four T-458 suggestions are addressed, and the new tests fail when the change is removed (mutation-checked below).

1. **Production paths unchanged.** The only non-test code touched is `app/tender/scripted_ai.py`. Nothing in `app/` imports it:
   `grep -rn "scripted_ai|ScriptedFakeAI" app/` finds only a comment in llm.py:244 and a docstring in draft.py:376. It is wired in
   only by tests, `tests/e2e/e2e_app.py`/`make_fixtures.py`, and `tests/record_sample_run.py`. `draft.py`, `planclaims.py`,
   `claimcheck.py` and `cite.py` are untouched.
2. **Import cycles.** `_joins_abbrev` imports `draft` and `planclaims` lazily, inside the function. There is no real cycle today:
   runner/llm/draft do not import scripted_ai. So the lazy import is defensive, and it keeps the fake from loading the DB/billing stack
   at module import. A cold `import app.tender.scripted_ai` followed by `_sentences(...)` works.
3. **Abbreviation rules** (ad hoc probe on the branch):
   `Our office, e.g. in Ltd. premises, has 12 desks. We trade as Foo Ltd. We employ 40. No. 5 Road. Approx. 40 staff. See p. 4.`
   becomes `['Our office, e.g. in Ltd. premises, has 12 desks.', 'We trade as Foo Ltd.', 'We employ 40.', 'No. 5 Road.', 'Approx. 40 staff.', 'See p. 4.']`.
   `e.g.` always joins. `Ltd.` joins only before a lower-case word, and `No.`/`Approx.`/`p.` join before a digit. That matches
   draft.split_sentences and planclaims._joins.
4. **cite.LEAD pin**: `We employ 40 staff [E-2]. [E-1] We hold ISO 9001.` gives `[[2,1], []]`. That is the documented rule.
5. **Vitest key={id}**: PackPage, ChecklistPage and CoveragePage are each rendered with id A, then re-rendered with id B. B's fetch
   never resolves, so A's data being gone can only come from a remount. This is a good design for the test.
6. **E2E**: answer 2 is now multi-sentence. The test asserts that only the added sentence is flagged, that the rewrite (with the cite
   after the full stop) replaces just that sentence, and that the drafted sentence survives.

## Mutation checks (reviewer)
- Backend: I monkeypatched `scripted_ai._sentences` back to main's naive split in a scratch runner and ran the 7 tests.
  `test_abbreviations_do_not_split_a_cited_sentence` and `test_more_abbreviations_stay_in_one_sentence` FAIL. The other 5 pass,
  which is expected because they pin the existing citation behaviour. All 7 pass on the branch.
- Frontend: I took a scratch copy of the frontend, removed all four `key={id}` with sed, and ran `npx vitest run src/pages/tender.t459.test.tsx`.
  **3 failed (3)**.

## Tests (run by reviewer)
- Backend targeted: `pytest -o addopts="" -n 4` on test_scripted_claimcheck_t458, test_tender_claimcheck*, test_tender_draft*,
  test_tender_planclaims*, demo_seed, ai, ai_gate, eval, l3, l4, export, bughunt_t249, t199, t266, extract, caps_t253 and eval_t341_live
  (DB tender_test): **11790 passed, 60 skipped, 30 xfailed, 0 failed** in 316s.
- Frontend: `npx tsc --noEmit` exit 0. `npx vitest run`: **452 passed (452)**, 14 files.
- E2E: `E2E_ONLY=tender_flagfirst E2E_DATABASE_URL=...tender_e2e bash scripts/e2e.sh` exit 0, with
  `E2E PASS: tender flag-first review: remove, rewrite, re-check, sign-off`.
- I did not re-run the full backend suite. The builder reports 13746 passed / 0 failed. The changed surface is covered by the targeted files above.

## Critical issues
None.

## Suggestions (low)
1. `_sentences` also feeds the fake **draft** heuristic (`_draft`, scripted_ai.py:93, which takes the first sentence of each passage).
   So the fake's drafts change too whenever a passage has `e.g.`/`approx. 40`, not just its claim check. That is fine and arguably
   better, but the build note does not say so. The frozen demo recording (`app/tender/sample/recorded_s04.json`) is not regenerated.
   Its evidence text only has `no. D`/`etc. A` (capital follows), which would not join anyway.
2. `_joins_abbrev` reaches into private names (`planclaims._joins`, `draft._ABBREV`, `draft._EXAMPLE`). A rename would break only the
   fake, and the tests would catch it. Consider public aliases if these rules get reused again.
3. The lazy-import comment says draft "may import this module". It doesn't today, so the comment could instead say that the import is
   lazy to keep the fake light and cycle-safe.
4. `test_scripted_claimcheck_t458.py` builds the DATA blocks by hand. Using `llm.build_user` would keep it in step with the real
   prompt format. The file name still says t458, which is cosmetic.

## Verdict
**PASS**
