# T-316 part (b): diagnosis of 3 rule false flags in T-315 (v2.jsonl)

Read-only. Module imported as it is in the working tree (branch p/sme-council-tender-drafting/T-316, +8 lines uncommitted by the other agent; none of the three paths below touch those lines as far as I can tell). Passage texts: eval/replay_data/library_passages.json. Probes: eval/probes/T-315/probes.json. Scratch scripts t*.py sit next to this file.

All three are TRUE false flags: the passage backs the claim and the model's verdict "supported" was right. The rule downgraded it in apply_rules() (claimcheck.py line 3017+), in the `if verdict == "supported":` chain, lines 3064-3076.

## S315-01  "turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]"
- Row: verdict unsupported, decided_by rule, reason "A figure, year or code in the claim is not in the cited passages."; model_verdict supported; model_quote = the two table rows "| 2025 | £3.41m | ... | 91 | | 2026 | £3.82m | ... | 100 |".
- Passage E-2: header "Financial year to 31 March", rows 2025 £3.41m / 2026 £3.82m. Claim is exactly right.
- Downgrade: line 3075-3076 `not figures_supported(...)` -> `_figures_supported` (line 812). Two steps:
  1. `figures_in(span, quote)` (line 315, used at line ~845) is False: the claim's "31" (of "31 March") is not inside the quote. "31 March" lives in the table header, not in the quoted rows.
  2. So it goes to `_conflicts(span, quote)` (line 1274). The quote holds figures the claim lacks (2025 row, 91, 100, bands), so it returns True and the row/sentence fallback is never tried. Result False.
  `_dates_ok` (line 851) is True: it already confirmed "31 March 2026" against the header. So the date is verified, then punished anyway as a stray "figure".
- Fix (narrowest, generic): in `_figures_supported`, when `_dates_ok` has passed, drop the day/month digits of those verified date matches (by position in the span, not by value) from the span before `figures_in` and `_conflicts`. Simulated: S315-01 span then gives figures_supported True.
- Leaks the same relaxation could allow (must show 0 flips): the day digit is only exempt where it sits inside the verified date, so "31 sites" next to a verified "31 March" still blocks (tested: blocked). Wrong day ("30 March") still blocked by _dates_ok (tested). Invented other-year figure "up from £3.14m" or £2.97m (2024 row) blocked (tested).
  Pre-existing weakness, NOT caused by the fix but worth knowing: with a two-row quote, "turnover in 2025 was £3.82m" (year swapped) passes figures_supported today even without a date (tested True on current code). Check the full apply_rules route on it; if it passes there too, that is a separate bug to file (wrong FY row with a multi-row quote).
- Attack sets that must show 0 flips: reviews/T-293e-attack.py (FY header alias, HON/INV tags), reviews/T-293d-attack*.py (r1-r10), reviews/T-302-probe.py, reviews/T-309-probe.py; eval/harness_t293c (gen_cases.py, run_tree.py on main and branch, compare.py: 0 invented flips); eval/t294_rereview_harness (gen_adv*.py, an_adv.py: date and FY cases); tests test_tender_claimcheck_t245.py (dates), t299/t293 FY tests.
- Verdict: FIX.

## S315-04  "and all 16 have completed conflict management training [E-8]"
- Row: unsupported, decided_by rule, same "A figure, year or code..." reason; model_verdict supported; model_quote "Conflict management | Security officers | 16 / 16 | 100%".
- Passage E-8: row Conflict management, Security officers, 16 / 16, 100%. Claim ("all 16 [the security officers from the previous clause]") is true. The first half of the same sentence passed.
- Downgrade: line 3075 -> `_figures_supported` -> `figures_in` True -> `_counts_ok` (line 915) -> `_counts_ok_in` (line 921) -> first check in its loop, `_wrong_column(m, ...)` (line 1084; `_column_fit` line 1088, T-293d C1). The "16" sits in the header column "Staff trained / staff in group", but the claim word "completed" stems to "complet", which matches the header "Complete" (the 100% column). So the rule decides the claim means the Complete column and 16 is the wrong column. A stem coincidence between the verb "completed" and a column called "Complete".
- Fix (narrow, generic): in `_column_fit`, do not return "wrong" when (a) the figure sits in an n / m cell with n == m (full count, so the Complete column of that row is 100% by construction), (b) the claim words beside the figure, minus completion words (complet*, all), all appear in the quoted row. Simulated: S315-04 passes.
- Leaks tested (fix off -> on): "16 cleaners have completed conflict management" stays blocked (cleaner not in row; a looser version without condition (b) LEAKED this, so (b) is required). "78 have completed COSHH" (row 76 / 78) blocked; "All 16/8 have completed chainsaw" (4 / 8) blocked (partial-count rule); "16 completed lone working" (row 24 / 24) blocked. Residual leak found: "All 24 have completed lone working training in 2 years" (2 years is the refresher period, not a completion window) passes with the fix; it is a semantic edge, not an invented figure, but log it as EDGE.
- Attack sets: reviews/T-293d-attack.py to -r10.py (column attacks, the Vehicles/Staff cases), eval/t294_rereview_harness gen_adv*.py, T-309-probe.py, eval/harness_t293c compare (0 invented flips), tests test_tender_claimcheck_t293d.py, t294.py, t242.py (partial counts).
- Verdict: FIX (medium risk; rule is the T-293d column rule, so run its whole attack grid).

## S315-08  "When a water main burst at Eastvale Central Library, 6 operatives were on site by 01:30 [E-25]"
- Row: unsupported, decided_by rule, reason "The quoted evidence is not in the cited passages."; model_verdict supported; model_quote = "- **Event:** burst water main flooded ... 14 November 2024.\n## Response - Duty manager called out at 23:10; 6 operatives on site by 01:30."
- Passage E-25 holds both pieces, but between them sits "- **Value:** £46,000 (a variation outside the £412,000 annual value)." The model skipped that bullet and joined the pieces with a newline and no ellipsis. The claim itself (6 operatives by 01:30) is true and cited correctly.
- Downgrade: line 3069-3070, `not quote_in_any(quote, ...)` (rule 2). `quote_in` (line 1343) needs one contiguous run; `quote_fragments` (line 1332) splits only on an ellipsis, not on a line break. Each line alone IS found in order (tested True, True).
- Judgement: defensible as strict verbatim, but a false flag for the user: no invented content in the quote. Fix is small.
- Fix (narrowest, generic): in `quote_fragments`, treat a line break in the quote as an implicit ellipsis (same as the existing `[...]` handling): fragments of at least 3 words, all found in order. Same machinery, same MIN_FRAGMENT_WORDS guard.
- Leaks: an invented claim built from two real lines of different rows or passages (e.g. line 1 = row A, line 2 = row B), where the claim blends figures/nouns of both. This is what the ellipsis route already allows, so the existing ellipsis grids are the test. Check that figures_supported/`quote_scope` (line 438, per-fragment unit scope) still bind each figure to its own row. Also a quote that is two real lines in the wrong order (must still fail: order is enforced).
- Attack sets: tests test_tender_claimcheck.py and any quote/ellipsis tests (grep "ellipsis" in tests, T-230/T-232), reviews/T-293d-attack*.py, T-309-probe.py, eval/harness_t293c compare (0 invented flips), eval/t294_rereview_harness gen_adv*.py (stitched-row cases).
- Verdict: FIX, lowest risk of the three (alternative: leave as a prompt-side fix, telling the model to use "..." between non-adjacent pieces; cheaper but not deterministic).

## Notes
- Everything above was run in-process with monkeypatches; nothing in the repo was edited. Fix simulations are not the real patch: after the patch is written, re-run the full grids (no flips on invented), the T-315 set (expect S01, S04, S08 export) and pytest on test_tender_claimcheck*.py.
- Import needed extra packages (sqlalchemy, httpx, pydantic-settings, fastapi, argon2-cffi), installed into scratchpad/deps only.
