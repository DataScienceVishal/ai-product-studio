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
