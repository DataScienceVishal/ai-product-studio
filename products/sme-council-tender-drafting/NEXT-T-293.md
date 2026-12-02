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
