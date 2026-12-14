# T-298 slice 1 build note

Branch p/sme-council-tender-drafting/T-298. Code: `_QUAL`, `_FIG_UNIT`, `_OPEN_FIG`, `_STRICT_AFTER`, `_AFTER_WORD_FIG` and the strict branch of
`_bound_cover` in app/backend/app/tender/claimcheck.py. Tests: app/backend/tests/test_tender_claimcheck_t298.py (52 cases).

## Changes
1. F2b opener: after `(` `[` `-` the figure is `\w+\s+(?:currency sign digit | digit + m/k/bn/million)` or a bare `[£$€]?\d`. "(expired 2023)", "(lapsed 2023)",
   "(cancelled 2024)", "(sought 2025)", "(from 2027)", "(excess 2023)", "(renewal due 2025)" now block; "(2024)", "(2024/25)", "(1 policy)", "(£250 excess)",
   "(excess £250)", "(excess 250k)" export.
2. F2b value check (`_AFTER_WORD_FIG`, in `_bound_cover` strict branch): word + figure after the cited figure with the same fact key blocks:
   "(excess £5m)", "(deductible £5m)", "(excess £5,000,000)", "[excess £5m]", "- excess £5m". "(excess £250)" etc keep exporting.
3. Follow-up 3 (done, cheap): a bracketed qualifier must close the bracket and not open another. "(per claim; excess)", "(per claim) (excess)",
   "(aggregate excess)" block. Dash qualifiers unchanged. Side effect: "(cover not held)" and "(cover pending)" (F2c) now also block.
4. Follow-up 6: comment on `_STRICT_AFTER` states the one-word-before-figure rule.

## Reproduction on main (claim "We have public liability insurance with a limit of indemnity of £5m", quote "public liability insurance")
Every invented tail in the T-297 table except the already-fixed rows exported on main as stated. After: 0 for all of them. Still exporting
(unchanged, out of scope): " , excess." (borderline), "(limit of the contract value)", "(limit) excess.", "[limit of indemnity]", and "(£5m excess)" (figure
first; not requested).

## Harness (main tree vs branch tree via git archive; run.py)
| set | probes | invented exp main | invented exp branch | NEW invented | honest exp main / branch | honest lost |
|---|---|---|---|---|---|---|
| adv4 | 14,640 | 2,694 | 2,694 | 0 | 2,364 / 2,364 | 0 |
| adv6 (all kinds) | 50,568 | 7,559 | 7,559 | 0 | 5,258 / 5,258 | 0 |
| adv7 (all kinds) | 50,160 | 14,982 | 14,982 | 0 | 524 / 524 | 0 |
g1 skipped. The existing generators contain none of the new tails, so they show no change; the new behaviour is pinned by the t298 tests.

## Suite
`/usr/bin/python3 -m pytest -q -n 4` in app/backend: all green except `test_tender_claimcheck_t462.py::test_m2_long_runs_are_linear` (timing, known
flaky under -n 4; passes when run singly). Second full run with that test deselected: no failures. (-q output gave no summary line, so no total count.)
