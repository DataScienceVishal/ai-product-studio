# T-480 review: claim checker hardening (S4 bracket pairing, S1 continental figures, S5 grid oracle, generator quote)

Branch `p/sme-council-tender-drafting/T-480`, head 02d13622, against origin/main 0d8e58ee. Both trees were checked out as separate
git worktrees in the reviewer scratchpad. The shared checkout was not touched.

**Verdict: PASS.**

## Summary
- **S4.** `_STRICT_AFTER` and `_RESTATE_END_BRACKET` now pair `(` with `)` and `[` with `]`. Mixed pairs fail closed. Matched
  restatements still export.
- **S1.** `_same_fig_other_role` also tries a continental reading (dot = thousands, comma = decimal). It does this only when the figure
  is not well-formed UK style, or has the shape `d{1,3}.ddd`. `£5.000.000`, `5,0m` and `£5,0 million` after a non-restatement word now
  block.
- **S5.** The oracle in `grid_c1.py` is now the figure-free control on main, not a copy of the fix's regex.
- **Generator.** `gen_r298.py` now quotes "public liability insurance".

## Evidence
- **Tests on the branch.** `test_tender_claimcheck_t480.py` and `test_tender_claimcheck_t298.py` give **141 passed, 13 xfailed, 0 failed**.
  The full suite was not re-run. The diff touches only claimcheck.py, one new test file and offline probes, so I had no reason to doubt
  the builder's count.
- **The new tests fail on main for the right reason.** I copied the t480 file onto main's tree: **15 failures**. They are the 9 mixed-pair
  rows that main exported and all 6 continental rows. The other mixed-pair rows already block on main and pass as regression pins.
- **Builder's grid, re-run by me** (main vs branch): 125,664 rows, 0 errors. main exported 51,849 and the branch 21,735. **0->1: 0**,
  1->0: 30,114, new invented exports: 0. This matches the build note exactly.
- **My own probes** (separate generator, harness calls `apply_rules` and `blocking`):
  - **Honest UK set: 61,776 rows.** 13 claim figures (£5m, £5,000,000, £1,250,000, £1.25m, £2,500, £12,500, £5,000, £10m, £2.5m,
    £250,000, £1.250m, £5 million, £500k). Two quotes: bare, and quote with the figure. Openers `(`, `[` and `-`, each with 4 endings.
    Restatement words with the same figure. 9 role words × 19 other figures: £250, £1,000, £2,500, £10,000, £250,000, £2.5m, £500k,
    £1.250.000, £5.000, 2024, 2024/25, 5%, 12.5%, £1,250,000.00, £12.5k, £2,500.50, a ref code, 1.250 and £1.250m. Results:
    **0->1 = 0. 1->0 = 384, and every one is the cited figure written continentally or ambiguously.** Claim £1,250,000, £1.25m or
    £1.250m with `(excess £1.250.000)`: 288 rows, a correct block. Claim £5,000 with `(excess £5.000)`: 96 rows, ambiguous, an acceptable
    fail-closed block. **Blocks of well-formed UK figures: 0.** None of the honest restatements (`(aggregate £5m)`,
    `[cover £5m].`, `- total £5m.`, same-figure restatements for all 13 claim figures) went 1->0. Percentages, years, ref codes,
    `£12.5k` and `£2,500.50` are unchanged.
  - **Adversarial set: 2,592 rows.** The cited £5m in 18 spellings, after 6 non-restatement words, with matched and mixed brackets and
    dashes. Also mixed-pair restatements followed by excess/pending. **0->1 = 0, 1->0 = 672.**
- **Regex performance.** `_AFTER_WORD_FIG`, `_STRICT_AFTER` and `_UK_FIG` on 20k-character adversarial digit, dot and comma runs take
  4 ms or less. The new `(?:\.\d+)*` group is separated by literal dots, so it cannot backtrack catastrophically.

## Critical issues
None.

## Suggestions (not blocking)
1. **More cited-figure spellings still leak, unchanged from main.** These rows exported on both trees: `(excess £5 000 000).` (SI space
   grouping), `(excess £5'000'000).` (Swiss), `(excess £0,005bn).`, `(excess £5.000,000).`. Space-grouped figures are plausible in real
   documents. Fix in the next hardening task: in `_same_fig_other_role`, normalise `[ '  ]` between digit groups. Or fail closed
   when the figure after a non-restatement word has a digit-group separator the UK parser does not accept. Add a test row for each.
   (`£5,000.000` reads as £5,000 in UK style, so its export is correct.)
2. **The comment at claimcheck.py ~1116 is inaccurate.** It says "Honest UK figures never get here". The `\d{1,3}\.\d{3}` clause sends
   well-formed UK figures like `1.250` (as in `£1.250m`) to the continental reading too. That is intended, since `£5.000` is ambiguous,
   but the comment should say so. Also compile that inline `re.fullmatch` pattern at module level next to `_UK_FIG`.
3. **The grid oracle can still accept a mixed-pair gain.** On main, the figure-free control of a mixed-pair row (`(aggregate]. excess).`)
   exports, so a future regression that reopened mixed pairs would be counted as "justified by control". Also check the control on the
   branch (`mc_branch`), or flag any 0->1 row whose opener and closer differ.
4. **The test file pins only `£`-sign continental rows plus `5,0m`.** Add the honest-ambiguity pins found here, so the fail-closed
   behaviour is deliberate: `(excess £5.000)` against a £5,000 claim blocks, and `(excess £5.000)` against a £5m claim exports.

## Files
- `products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py` (lines ~1075-1125)
- `products/sme-council-tender-drafting/app/backend/tests/test_tender_claimcheck_t480.py`
- `products/sme-council-tender-drafting/eval/probes/T-477/grid_c1.py`, `eval/probes/T-298/gen_r298.py`
