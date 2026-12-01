# T-257 build note (offline, no spend, generic fixes only)

File: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t257.py` (all examples invented; the spent sets T-242/T-242b/T-245/T-247 were not opened).

## Changes
1. **Leading-zero decimal scale (`£0.168m`, `£0.5bn`, `0.25 million`)**: already equal to the full value on main (exact `Decimal` scaling from T-246 handles a leading 0 in claim and source, in sentences, rows and parentheses). I could not reproduce a failure, so no code change; tests pin 5 equal and 4 different-value cases.
2. **Quote over row label plus next cell**: `quote_cell_row` now accepts a run of adjacent whole cells ("Cyber Essentials Plus | Held until March 2027"), and tab as a cell separator. Partial cells and non-adjacent cells stay no row quote; a changed figure still flags.
3. **Codes in the passage read as names**: `names_missing` blanks a code-shaped token (`_REF_CODE`: hyphen/slash-joined alphanumerics with a digit or two capitals) when the passage holds the same whole code. This also stops a code joining a capitalised run ("Certificate CERT"). A code the passage lacks, a truncated code, or a person name next to a present code still flags.
4. **Direction (S20)**: `figures_supported` now also runs `_direction_conflict`: a direction word (rose/up/increased/grew/... against fell/down/decreased/dropped/reduced/...) in the five words before a figure, in claim and in the quote or its row/sentence, flags only when every occurrence of that figure in the source has a direction and none agrees. One-sided direction is unchanged. Years are skipped. "up to" counts as up per the task; it is a known ambiguity (a cap), harmless unless the source also gives an opposite direction word at that figure.
5. **S16** `_YEAR_RANGE` separator limited (so "2025:2026" is now a ratio); **S17** `_NUM_DATE` separators no longer allow spaces; **S18** "one/a/two..nine hundred per cent" parsed (100, 200...). "100%" against "a hundred per cent" stays a symbol drift, as for other spoken figures.

## Results
- New tests: 43, all pass.
- Full backend suite on the final tree: 4745 passed, 1 skipped, 8 xfailed, 0 failed (counted from the progress dots; pyproject addopts `-q` plus `-q` hides the summary line; exit 0). Main at the task start was about 4658 passed; main has moved since, so the delta is not only this task.
- Offline replay (replay_sheet --rows, replay_fallback --show, replay_checker on L3, Azure unset), main 2bf4208 vs branch: byte-identical output (L2 A6c, L3 A6c, A6a, false-flag, fallback 8/481 unchanged). As in T-246, the recorded data holds none of these shapes, so the replay shows no regression only; the fixes are measured by the unit tests and need a NEW sealed set.

## Skipped
None skipped. Item 1 needed no change (see above).

## Risks for the reviewer
- Direction word lists are hand-picked; "cut", "raised", "lower", "higher" are included. Only fires with direction on both sides.
- `_REF_CODE` matches any hyphenated token with two capitals (e.g. "CERT-QMS"); it only blanks it when the passage holds the same whole code.
