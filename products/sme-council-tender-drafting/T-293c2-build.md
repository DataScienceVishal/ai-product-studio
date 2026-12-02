# T-293c slice 2 build note: FY tokens and validity dates (cause B, T-288, T-299 M1)

Branch `p/sme-council-tender-drafting/T-293c2` (from slice 1, 12518b38). Offline, no model call. Nothing read or tuned on eval/probes/T-262p3, T-293s, T-293t; all examples invented.
File: `app/backend/app/tender/claimcheck.py`; tests: `app/backend/tests/test_tender_claimcheck_t293c2.py`. Slice-1 `_fact_free` / `_FF_DENY` untouched.

## What changed
Finding: when the model's claim span covered the whole sentence (or the FY sat inside the span), honest FY and validity-date cases already passed. The false flags came when the claim span
covered only PART of a cited sentence: the leftover "Over the 2025/26 financial year" / "to 3 September 2027" was read as an uncovered clause and its digits as uncovered figure triggers.

1. `_label_covers` (new, called in the rule-6 sentence loop only when a supported claim sits in the sentence): returns ranges that count as covered.
   - FY token (`_FY`, 4-digit first year, 2025/26, 2025/2026, FY2025/26, 2025-26) plus lead words (over/in/for/the...) and trail ("financial year"): covered only if the claim's own quote scope (quote plus the row or sentence of the quote)
     states that same FY. If the scope has no FY, covered only when the cited passages hold exactly that one FY. If the scope holds several FYs, `_fy_row_conflict` must also be clear.
   - Textual date (`_DATE`, incl. "3rd"): covered only when a validity cue (valid, validity, expires, expiry, until, till, renewal, runs) is in the same clause before it AND `_dates_ok` finds the same day, month, year in the quote scope.
     A different day, month or year, a date from another table row, or a date with no cue stays uncovered and blocks as before. Numeric dates (03/09/2027) are not covered (fail closed).
2. `_fy_row_conflict` (new, T-299 M1): the claim names one FY and the quote spans several FY rows (split on `| |`, newline, `;`, sentence end). A claim figure that appears only in another FY's row blocks. Wired into `figures_supported`,
   so it fixes the pre-existing wrong-year export for whole-span claims too. Only ever adds a flag; units holding two FYs, or a quote with fewer than two FYs, are left alone.

## Tests
New file: 41 tests (honest FY in 3 placement styles, FY money, table rows, two-row quotes, inline rows; wrong FY, wrong figure, no passage FY, other-row date, no-cue date, extra invented content, wrong dates). Sanity: 7 of them fail on the slice-1 file.
Full backend suite on the exact tree (`bash scripts/test-env.sh`; `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`, ~8 min): 5810 tests = 5759 passed, 34 FAILED, 16 xfailed, 1 skipped.
**The bar of 0 failures is NOT met, and the 34 failures are not from this slice.** The same 34 fail identically on slice 1 (12518b38, claimcheck.py checked out alone): old tests in test_tender_claimcheck.py, _t230, _t252, _t262p2, _t291 (27), _t293 (8), _t293b (2)
that expect an uncited opinion or fact-free sentence to block. Slice 1's fact-free route now exports them, among them third-party claims: "Our clients rate us highly.", "We are the council's preferred supplier.",
"Our turnover of staff is low.", "Our clients value our work.", "People value our work.". Slice 1's own note said "no F/E lines", which is wrong. This is a slice-1 `_FF_DENY` gap for its reviewer (safety bar: these blocked on main); I left it untouched as asked.

## Honest cost / known limits
- Still blocks (fail closed): numeric dates, "valid for 3 years from ...", FY spelled "2025 to 2026" (T-299 L), FY2026 vs 2025/26 (cause D, model decided, not done), a validity cue in a table header only.
- `_fy_row_conflict` skips a unit that holds two FYs ("£0.412m in 2025/26, £0.380m in 2024/25" in one clause): a wrong-year figure inside such a clause still exports as on main (not worse).
- Cause B 'table quote not in passages' (draft 05) is not addressed (a quote-matching issue, separate).
- Differential harness (T-294/T-293b) not rerun in this slice.

## Re-check 1 fixes (H1, H2, M2)

**H1 (shape, not word list).** `_fact_free` no longer checks a bag of words. `_FF_ALLOW` and `_FF_THIRD` are gone; `most more own minimum feedback` are no longer allowed words.
A sentence passes only if it matches one of the `_FF_SHAPES` patterns (claimcheck.py, above `_FRAME_DENY`): a first-person (we/I) intent or stance frame ("We would be glad to ACT", "We are happy to ACT",
"We would welcome the chance to ACT / your feedback", "We hope/expect/want/aim to ACT", "We think/believe NOUN matters/helps everyone", "We think those are fair targets"), or a fixed role frame
("Their/Our role will be to ACT", "That is the standard we hold ourselves to", "We regard that as the minimum a client should expect"). ACT is a verb from a closed list (share discuss explain talk listen understand help support
adjust build answer meet own) followed by closed determiner/noun words with no finite verb, so a third party or the buyer can never be the actor, and "We support your team." / "We do the work ..." have no matching frame.
The old trigger/commitment/absolute/credential checks still run on top. 129 fresh rows: 0 pass `_fact_free` (105 did before). 15 of the 129 use only OPINION_VOCAB words ("Your team values our work.");
they were never routed by `_fact_free` but by the T-293b vocabulary route, which treats them exactly as main does (0 flips; listed as VOCAB_ONLY in the tests).

**H2.** `_label_covers`: the `pool_fys == {key}` fallback is gone (an FY is covered only when the claim's own quote scope states it). A validity date is covered only when the text between the claim's covered
range and the date's lead word ("to/until/on/by") holds only validity cue words (`_DATE_FILL`) and at most one punctuation mark. "... is valid, and our insurance runs until <date>" now blocks.

**M2.** Flattened single-line (`| a | | b |`) variants of the slice-2 FY and date table tests added to test_tender_claimcheck_t293c2.py.

**Tests added.** t293c.py: 129 fresh rows + 34 named attacks refused by `_fact_free`; (114 fresh + 34) x 6 placements block; 8 honest first-person frames pass. t293c2.py: 8 H2 date-other-subject rows, FY-from-other-sentence, FY-from-other-cited-passage (both
cited_ids variants), 9 flattened-table tests.

**Harness** (`run.sh`, base origin/main): invented flips 0 in every set (grid 708: 3 flips, all honest; recorded 6549: 26 flips judged by hand, honest; fresh rows 0 of 774; invented9, old12, export50, blocked50 0; slice2 4 flips = the 2 honest controls).
Reverse flips (main exports, branch blocks) in recorded: 4, all wrong-year rows (the intended T-299 M1 rows). Honest lines: 19 distinct honest rows flip to export in the non-factual placements (80 cases), up from 15 (the shape accepts first-person intent frames the word list refused with "feedback", "most", "own").

**Known limits.** (1) Honest cost: of the 25 honest lines, 4 still block in every placement ("We would be pleased to visit before the start.", "We think clear reporting helps everyone." (`everyone` trips the absolute check), "We value honest feedback from the people we work for.", "We would be glad to provide references on request."); the other 21 export, 19 of them newly versus main (re-check 1: 15). (2) Grid flip S293T-02 (sealed set, replay only, not read or tuned) is new in the table next to S293T-08 and -10; the harness marks it honest. (3) Pre-existing on main, not a flip: a whole-sentence claim span that holds an FY the quote lacks, with the FY in another sentence of the same passage
("Over the 2025/26 financial year we completed 90.9% ..." vs "Our 2025/26 plan ... Last year we completed 90.9% ..."), exports on main and on this branch. Needs its own fix (outside `_label_covers`).
