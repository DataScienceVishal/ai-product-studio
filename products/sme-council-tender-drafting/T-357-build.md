# T-357 build: claim subject vs table row, k>=3 tolerance, unlisted from-to verbs

Branch `p/sme-council-tender-drafting/T-357`. Code: `app/backend/app/tender/trendclaims.py` only. Tests: `app/backend/tests/test_tender_claimcheck_t357.py`.
Nothing under `eval/probes/T-346/` or `T-361/` was opened.

## What changed
1. **Subject-row match (done).** `_mult_backed` now takes the claim subject (`_subject`: content tokens of the clause before the multiplier verb
   such as doubled/halved/tripled; for non-verb forms like "twice as many" or "3 times the", every content word of the sentence). A table row can back a
   multiplier claim only if its label shares a content token with the subject (`_content`: lowercase, stopwords and generic words such as number, total,
   rate, level removed, simple plural stem: -ies, -es after s/x/z, -s). If the subject has no content token, only a table with a single data row stands;
   a multi-row table blocks (fail closed). A single-row table whose label shares nothing with a non-empty subject blocks too.
   Prose-sentence backing is unchanged (no row labels there).
2. **k>=3 tolerance (done).** `TOL_K3 = 6%` relative for k>=3 (quadrupled over 4.2x = 5% off exports; tripled over 3.5x = 17% off blocks). k=2 stays 2%. "more than" unchanged.
3. **Unlisted from-to verbs (done).** `_DOWN2` (plummet*, contracted, trim*, lowered/lowers/lowering, tailed, slashed) and `_UP2` (spike*) are read only by `_fromto`,
   and only when the listed `_UP/_DOWN` words give no direction, so they can only add blocks. Both "V from X to Y" and "V to Y from X" shapes. Wrong direction, or X==Y, blocks.

## Known limits (left)
- Flat (whitespace-collapsed) multi-row tables are still not read (G9), so an honest multi-row claim blocks in the flat form, as on main. The new tests assert that.
- Subject match is lexical: honest synonyms ("Cases" vs "Complaints") block. Fail-closed by design.
- Other open follow-ups from T-350 re-check 4 (G6, G7, G8, unit-word from-to, low items) not touched.

## Tests
- New file `test_tender_claimcheck_t357.py`: 65 tests (items 1-3, raw and flattened forms, adversarial timing test of ~5,000 chars), all pass.
- Existing `test_tender_claimcheck_t3*.py` files (t346, t350, t350b, t352 ...): all passed on the code change (run with `-n 4`, before the t357 file was added; the
  tail of that run was cut off so there is no count).
- **Full backend suite (`python -m pytest -q -n 4`, needs Postgres; the claimcheck files make it take well over an hour on 4 cores): NOT finished within this session.**
  At the last look it was 57% through: 6,795 passed, 45 xfailed, 0 failed, 0 errors. The reviewer should re-run it to completion.

## Harness (block->export flips vs main)
`reviews/T-351-compare.py` compares flat against kept form inside one tree, so it cannot show flips against main. I ran its child mode for every one of its
attack scripts on both `origin/main` and this branch (kept form, same call interception) and compared per call:
**2,475 apply_rules calls: block->export 0, export->block 0.**

## Risky for the reviewer
- `_subject` for verb multipliers uses the clause after the last comma before the verb; if it holds no content word it falls back to the whole sentence head. A claim whose
  subject word is also a generic word in `_SUBJ_STOP` (e.g. "Rates doubled") has no content subject, so multi-row tables block.
- `_SUBJ_STOP` contains "number(s)/total/rate/level/figure/count/amount": a row labelled only "Numbers" matches nothing and so blocks for any content subject.
- TOL_K3 widens only the k>=3 export window (6%); it is the one place an export path is added.
