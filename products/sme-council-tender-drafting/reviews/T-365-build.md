# T-365 build: block-only `Label: value` pair reader

Branch `p/sme-council-tender-drafting/T-365`. Builder. Sealed sets were not read. The sealed runner `eval/probes/T-361/run_attack.py` was NOT run by me (the permission classifier refused it once; not retried): the measurer must re-run T-361 and T-346.

## Design
New module `app/backend/app/tender/labelpairs.py`, plugged into `_figures_supported` in `claimcheck.py` right after the `tailclaims` hook (same pattern: block-only, run on the claim as written and folded with `_fold_text`). It reads the flat quote, the flat passages and the line-keeping passages.
- **Reader (`read`)**: one left-to-right scan over colons followed by whitespace. A colon whose value is not figure-led (`Note:`, `Website: https`) ends the run. `07:30`, `1:8`, `https://` never carry a label colon (no whitespace after). A label is the words after the last boundary (newline, `|`, `;`, `,`, sentence end) of the gap since the previous value, at most 6 words; a bare year or FY token before the colon is the label alone. Only runs of 2 to 64 consecutive pairs count. A value is its first figure only (so "4 hours" keeps "hours" in the gap, where it is recognised as a unit when the same first word starts two gaps). Text over 256 KB is not read.
- **Decision (`unbacked`)**, for each claim figure (not a time/ratio part, not part of an FY token): block only when every occurrence of the figure in the evidence is the value of a run pair (else it is backed elsewhere) and
  - year labels: the claim clause names exactly one year/FY, every pair holding the figure has a year label that does not match it (FY ranges must be equal; a plain year matches any range containing it), and the same run has a pair with the claim year holding another value; or
  - other labels: the claim words next to the figure (from the previous quantity to the next, stop words and years dropped, `_stem` and `_STOP_STEMS` of claimcheck) match another pair of the run strictly better than the best holder. Ties do nothing. Labels in flat text that may carry heading words are read strictly (holder: last word; named pair: last 2 words).
- No new word lists, no export path. Everything ambiguous returns False.

## Changed files
- `app/backend/app/tender/labelpairs.py` (new)
- `app/backend/app/tender/claimcheck.py` (import and 4-line hook)
- `app/backend/tests/test_tender_labelpairs_t365.py`, `app/backend/tests/t365_twins.json` (new; 36 twins of the diagnosis, verbatim)

## Twin results (every form: raw, flat, chunked, formfeed)
| group | result |
|---|---|
| INV I01-I16 (16) | all block in all 4 forms (I01-I05, I07, I08, I10, I11, I13-I16 newly or still blocking; I06, I09, I12 already blocked) |
| HON H01-H20 except H11 (19) | all export in all 4 forms, including H12 (07:30), H13/H18 (`Note:`), H14/H19 (ratio), H15 (URL), H06/H07/H16 (year values) |
| H11 | left as a strict xfail: `_near_words` drops the unit word of a value followed by another label (`_SEP_RX` stops at the next colon). The only small fix I found keeps the first word after a value, which would open an export path for an invented "N <next label word>" claim, so it is not safe. Pre-existing, not a regression. |
| 8 own invented (X01-X08) | all block in 4 forms |
| 8 own honest (Y01-Y08) | all export in 4 forms (Y03 and Y05 first used wording that hits the same pre-existing `_counts_ok_in`/`_near_words` false positives on main, so they were reworded) |
Plus unit tests: single pair not read, times/ratios/URLs/Note not labels, ambiguity does nothing, linear time (5,000 spaces, 64 KB pair soup, 64 KB prose, 64 KB year run: well under 5 s together).

## Suite
Full backend suite, `python -m pytest -n 3 -o addopts="" -q` in app/backend, local Postgres 16 (role `studio` created, `requirements-dev.txt` installed): **12772 passed, 32 skipped, 31 xfailed, 0 failed** in 575 s (xfailed includes the new H11).

## Risks for the reviewer
- Strict-label heuristics for the first pair of a flat run (heading words) are the main false-block surface; the ties and "strictly better" rules limit it.
- Known limits: a figure also written in prose or in a label is treated as backed (no block); I13-style ties with equal stems do nothing.

## Round 2 (review CHANGES, head e2b9701a)
- **Heading absorbed into the first label:** in a run's first pair, a comma or sentence end in flat text no longer makes the label "bounded"; only a line break, `|` or `;` does. Otherwise the strict reading (holder: last word, named pair: last 2 words) applies. Belt and braces: the words in front of the first label (the heading) are stored on the first pair, and their stems are dropped from the claim stems unless a label of the run uses them too.
- **Repeated label read as a unit:** a repeated first word is a unit only when the words after it differ in every gap that starts with it ("hours Urgent..." / "hours Routine..."); a label that repeats whole ("Net profit") is kept.
- **Tests added** (4 forms each): R-H09 and R-H22 (generic forms), 5 new honest twins with company/council headings (year-block summary with turnover and net profit, unaudited qualifier, contracts, insurance schedule), and 2 invented counterparts that still block. A year-block layout invented twin (wrong year in "2022 Turnover: ..." blocks) is not included: that is reviewer follow-up F2 and leaks on main too.
- Not done: F1 (figure index) and sealed re-measure (measurer's job).
- **Suite:** full backend `-n 3`: 12808 passed, 32 skipped, 31 xfailed, 0 failed (T-365 file: 250 tests plus 1 xfail before the changes grew to the R2 set, all green).
