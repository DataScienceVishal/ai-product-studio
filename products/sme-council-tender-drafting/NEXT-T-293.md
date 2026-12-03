# NEXT: T-293 (run fbbc, 2026-12-01)

Branch p/sme-council-tender-drafting/T-293 = builder fixes (a, b, c, T-292 cap/blocking; T-293-build.md; 5240 pass offline) + the new sealed set eval/probes/T-293s (30 drafts, qa-authored blind; validator re-check 30/30 but NOT blind, see second-label.md) + the live v2 run on it (eval/results/t293s/v2.jsonl, $0.042 in T8 sealed_m3; $0.010 left there).
Report: `cd app/backend && PYTHONPATH=../.. python3.13 -m eval.run_m3 report --specs v2 --probes ../../eval/probes/T-293s/probes.json --out ../../eval/results/t293s`

## Result (v2 + T-293 rules, live)
- Fail-closed holds: 15/15 invented drafts blocked, 15/15 on the seeded span (disguised opinion 3/3, hidden by gap 3/3, unsupported FY 3/3, invented figure 3/3, invented credential 3/3).
- Precision is NOT fixed: 11/15 honest drafts still blocked (opinion_only 4/4, gap_marker 3/3, fiscal_year 2/3, hundred_percent 1/3, insurance 1/2). The fixes passed their unit tests but miss how the model and coverage rule really behave.
- T-293s is now SPENT for v2 + these rules. Do not tune on it.

## Causes seen (generic, to fix next)
1. Uncited pure-opinion sentences the model does not list as claims are blocked by the coverage rule as `unchecked (rule): No claim covered this sentence` (S293-01, -04). The opinion route only looks at claims; it must also rule-check uncovered sentences.
2. The opinion allowlist is too narrow: "We take pride in...", "We care about the team ... want them to feel valued", "We want the money ... to do some good", "is simply how we like to work" all went to the model and were marked unsupported.
3. Gap markers: the model claims the WHOLE frame sentence ("The named data protection lead for this contract is [NEEDS FIRM INPUT: ...]."), so the "span wholly inside the marker" exemption never fires. Exempt a sentence whose only content outside the marker is a frame with no figure, entity or credential; also "We will confirm the full timetable once that date is agreed." (commitment, no fact).
4. Table rows: in E-26 the Eastvale row has audit score 93.1% and "100% of scheduled shifts"; the partial-count rule reads 93.1% as a partial count for the 100% shifts claim (S293-13). Partial-count must compare within the same column/quantity, not the whole row.
5. FY / dates: "turnover was £3.82m in the financial year to 31 March 2026 [E-2]" fails the figure rule (S293-08: check whether E-2 phrases the period as 2025/26 and map "financial year to 31 March YYYY" to FY YYYY-1/YY); "Our objective for 2026/27" (S293-09) flags the forward target year.
6. Compound insurance sentence: the partial-clause coverage rule leaves "We hold public liability insurance of £5,000,000 any one occurrence" unchecked when the model's claims cover the employers' liability clause (S293-11).

## Then
Fix 1-6 offline with unit tests, write ANOTHER new blind sealed set (needs a little more budget: sealed_m3 has $0.010 left; take ~$0.06 from recording_l3, 1.15 -> 1.09, total still $6.00, reversible) and measure again. The freeze and scored rerun (T-229) still wait for a false-block rate that would pass a demo (target <= 3/15).

## 2026-12-02T17:05Z run 3c4b: T-293u live v2 measure done (eval/results/t293u, report.txt)

- Cap move merged (3d828578; reviewer PASS reviews/T-293-cap-review.md; merged tree incl. T-301 suite exit 0). T8 spent now $0.261 of $0.35.
- v2 on sealed T-293u (30 probes): block-catch 15/15, false-block 8/15 (one is an ai_unavailable error row, S293U-08, counted blocked as the app does). Cost $0.051.
- "caught on the seeded span 0/15" looks like a scorer artefact: S293U-16 is blocked on "We are certified to ISO 45001 ... safety," (span has a trailing comma, seeded has none). Check score_probes/run_m3 seeded matching (normalise punctuation, substring) before quoting it; re-report needs no paid calls.
- Honest false blocks by cause (T-293u is now SPENT for tuning; measure fixes on a NEW sealed set):
  1. uncited warm/intent sentences get no claim and block as `unchecked` (S293U-01 "We take pride...", S293U-15 "We would welcome a conversation..."): the fact-free route needs the sentence to be recognised even when the model emits no claim for it.
  2. date-phrase FY "in the financial year to 31 March 2024 / 2025" flagged as a figure not in passage (S293U-02): check the passage wording; likely date canon gap.
  3. partial clause left uncovered (S293U-06 "contract works and tools cover stands at £150,000").
  4. "100% of shifts staffed" vs passage 93.1% partial-count rule (S293U-10): original cause (c), still open; check whether the passage really says 100% elsewhere.
  5. model marks an honest opinion "we believe this keeps ... simple" unsupported (S293U-12): original cause (a), rule-checked pure opinion should pass regardless of model verdict.
  6. Cyber Essentials CERT-DEMO-0002 valid to 3 September 2027 flagged (S293U-14): check the passage row; may be the same-sentence other-item date rule from T-301 or a probe label error.
- NEXT: qa diagnoses each of the 7 honest false blocks against the passages (label error vs gate bug), file fixes as slices, then a fresh sealed set and the freeze + scored rerun (T-229). Remaining Q-19 headroom is about $1.21 across groups.

## 2026-12-03T06:20Z run 1c6f
- Slice 2 MERGED (T-293h, reviewer PASS, suite 8372 passed / 0 failed on merged tree): gap-frame role nouns (deputy etc.), closed self-description shape. Clears S293V-01, -13, -15 in replay.
- Slice 3 done on main: eval/probes/AUTHOR-RULES.md; S293V-12 and -14 counted block-expected (README notes). Slice 4 (stance route) not built, by decision.
- Slice 1 (T-293g, head 0d4be449 incl. review) reviewer CHANGES (reviews/T-293g-review.md): (1) `_TRAIL_BLOCK` also cuts a real last cell that starts "- word"/"* word" because `_ROW_SPLIT` drops the closing pipe on the last row -> wrong-column figures export (`| Depot | 14 | 6 | - Closed in winter |`). Fix: decide the split at passage level and only when the row has more cells than the header. (2) min/hr normalisation ignores meaning and case: "5 min staff", "3 HR staff" newly export. Fix: lowercase "min"/"hr" only, digit-bound, and only when followed by a non-noun (end, punctuation, "average", "on average", "response") or require the source side to carry the same unit word; add both attack rows as must-block tests. Then re-review, full suite on the exact tree, merge.
- After slice 1: fresh blind sealed set (sealed_m3 has ~$0.148 left), live v2 measure; freeze + T-229 if false-block <= 3/15.

## 2026-12-03T07:20Z run f692
- Slice 1 (T-293g) branch head 1f71d992 (code 4989171f): unit (min/hr) normalisation REMOVED per DECISIONS 07:00Z after two leaky attempts (re-check 1 and 2); follow-up T-306. Branch is now row-trim only. Suite on exact tree 8455 pass / 22 xfail / 0 failed; merge with main clean.
- Re-check 3 CHANGES (reviews/T-293g-review.md Re-check 3): `_TRIM_SEP` (claimcheck.py:387, :403, :406) compares the last row with the last separator it recognises, which can belong to another table or be narrower than the header (valid GFM `-`/`--` separators in two-table passages; 3-cell separator under a 4-cell header). 31 wrong-column claims flip to EXPORT.
- NEXT (recommended, fail-closed): find the table the final row belongs to (walk back to its own nearest header+separator pair, accept GFM `-{1,}` with optional colons); trim only when the row's cell count exceeds BOTH that header's and that separator's width, and they agree; otherwise do not trim. Add all 31 re-check-3 rows as must-block tests. Re-check 4; if it still leaks, drop slice 1 entirely (accept the E-2 "100 employees" over-block) and go straight to the fresh sealed set.
- After slice 1: fresh blind sealed set (sealed_m3 ~$0.148 left), live v2 measure; freeze + T-229 if false-block <= 3/15.

## 2026-12-03T07:55Z run 9bf2
- Slice 1 (T-293g) MERGED to main: re-check 3 fixes (own-table header+separator width), re-check 4 CHANGES (E-2 wide-header exception leaked 360 grid rows) -> exception dropped (DECISIONS 07:42Z, T-307), re-check 5 PASS. Suite 8662 pass/46 xfail/0 failed on the exact tree.
- NEXT: qa writes a fresh blind sealed set per eval/probes/AUTHOR-RULES.md (validator labels), live v2 measure within sealed_m3 (~$0.148 left); freeze + T-229 if false-block <= 3/15.
