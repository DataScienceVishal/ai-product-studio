# T-247 held-out score (run de78, 2026-11-30; T-246 scored ONCE on merged main 53fa3daf)

Set: 54 probes written blind by qa (passages 4-9, 11-16, 19-22; none from T-245), second-labelled fully blind by validator (labels stripped), 53/54 agree; sealed at 19d1d5cd and second label f55ed09a before scoring. T247-03 (budget vs spend) is the one disagreement and is excluded from both rates, decided before scoring. Rules alone, ruleset t242, no model call, no spend. Set is now SPENT: do not tune on it.

| Code | Catch (unsupported) | False flags (supported, excl. T247-03) |
|---|---|---|
| main before T-246 (f55ed09a) | 15/29 = 0.52 | 3/24 = 0.125 |
| **main after T-246 (53fa3daf)** | **16/29 = 0.55** | **3/24 = 0.125** |

Change from T-246: T247-20 (spoken "Seventy-five per cent" altered figure) now caught; no catch lost, no new false flag. Figure-omitted supported claims: 10/13 pass on both (T-245 had 1/5), so this set's genuine-figure shapes were mostly already handled; T-246's parenthesis/decimal/spoken fixes are shown by the 86+ unit tests rather than by this set.

False flags still open (labels checked against passage text by the Studio Lead; rules wrong):
- T247-04 "Ninety-seven per cent of the 78 ... COSHH": quote is the row label + first cell; "quote too short" (row-label path does not fire when the quote spans label and next cell).
- T247-05 "CERT-DEMO-0001 is valid until 11/06/2029": date now matches (S11), but the name rule reads the code as a missing name.
- T247-11 "£0.168m" vs "£168,000": decimal scale with a leading 0 not normalised.

Misses (13): altered figures 3 (T247-16 "One hundred per cent" vs partial count, T247-19 24 hours, T247-24 "twelve" fell-to), partial-as-all 2, mechanism 1, contradiction 3, absolute 2, role/detail 2. Contradictions and roles need the model checker.
Raw output: main-f55ed09a.json (before), main-53fa3daf.json (after).
