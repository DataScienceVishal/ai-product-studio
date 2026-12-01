# T-257 held-out score (run 8a42, 2026-12-01)

Set: 55 probes written blind by qa, second-labelled blind by validator (55/55 agree), sealed at 8cd0dc62 before scoring. Rules only, ruleset t242, no model call, no spend. Scored once on main and once on the T-257 branch. Set is now SPENT: do not tune on it.

| Code | Catch (unsupported) | False flags (supported) |
|---|---|---|
| main 8cd0dc62-era (main-*.json) | 16/27 = 0.59 | 5/28 = 0.18 |
| branch T-257 52291484 | 21/27 = 0.78 | 5/28 = 0.18 |

Gained (5): direction words T257-25, T257-27; "a/one hundred per cent" T257-43, -45, -46. Lost: none. New false flags: none.
Still missed: T257-29, T257-31 (direction word with one side lacking a figure match), plus 4 model-checker classes (purpose, absolute, contradiction, partial-as-all).
False flags unchanged (5), all but one "figure, year or code not in cited passages": T257-07 "£0.412m of 2025/26 turnover", T257-11/12 "audit score 93.1% in 2025/26" (table rows), T257-28 "increased from £2.97m in 2024 to £3.82m in 2026"; T257-54 purpose rule on "None of ... works for a client council". Likely shared cause (year/fiscal-year token or figure path), to diagnose generically in a follow-up, not on this set.
