# T-483 build: claim checker hardening (T-480 review suggestions 1-4)

Branch `p/sme-council-tender-drafting/T-483` off origin/main (5750087c). Not merged. Code head 98760ab7.

## What changed
- `app/backend/app/tender/claimcheck.py`: `_AFTER_WORD_FIG` now accepts digit groups joined by space, NBSP, thin space, narrow NBSP, apostrophe or
  right single quote (`_GROUP_SEP`); `_same_fig_other_role` normalises those to the UK comma (`_GROUP_SEP_BETWEEN`), also tests the first group alone
  (two separate numbers never slip through), takes the continental reading for `d{1,3},ddd` plus a unit (`£0,005bn`), and fails closed (returns True) for a
  figure neither UK nor continental style accepts (`£5.000,000`, `£5.000.000,000`). Comment at the old ~1116 corrected (`£1.250m` takes the
  continental reading on purpose); the inline patterns are module-level (`_AMBIG_DOT3`, `_AMBIG_COMMA3`, `_CONT_FIG`) beside `_UK_FIG`.
- `eval/probes/T-477/grid_c1.py`: a 0->1 row is justified only if its control exports on main AND on the branch AND its opener/closer kinds match.
- `app/backend/tests/test_tender_claimcheck_t483.py`: 20 block rows (six separators, `£5.000,000`, `£0,005bn`, etc.), 9 honest exports, 3 ambiguity pins.

## Tests
- On main's claimcheck.py: t483 has 19 failed, 13 passed (all new must-block rows fail; honest and `£5.000`-vs-£5m pins pass on main too).
- Targeted t483 + t480 + t298: 173 passed, 13 xfailed.
- Full backend suite (`pytest tests -n auto`, head 98760ab7): 14,890 passed, 73 skipped, 52 xfailed, 0 failed.
- Grid (125,664 rows, 0 errors): 0->1 0, 1->0 0, new invented 0 (grid has no separator figures; unchanged vs main).

## Risk
- A malformed figure after a non-restatement word now blocks only when it is not UK or continental; any bracketed "(excess 1.2.3)" style version number would block (fail closed).
- Local setup: Postgres 16 started and role `studio` created for the tests.

## Review C1 fix (code sha 26ebb2d6)
`_STRAY_SEP_AFTER` in `_same_fig_other_role`: a `[,.]+` followed by a digit or unit right after the matched figure fails closed (`£5,m`, `5,m`,
`£5,000,k`, `£5,.000m`, `£5,,000,000`, `£5,000,,000`, `£5,,000k`). t483 gains 126 rows (3 openers x 6 words x 7 spellings); all 126 fail without the fix.
Tests: t483+t480+t298 299 passed, 13 xfailed. Full backend suite on 26ebb2d6: 15,016 passed, 73 skipped, 52 xfailed, 0 failed.
Not run: the review's 1,752-row probe and the grid (review suggestions 1, 3, 4 not done).
