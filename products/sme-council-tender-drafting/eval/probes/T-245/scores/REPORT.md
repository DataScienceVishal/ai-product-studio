# T-245 held-out score (run 7362, 2026-11-30, scored ONCE on main 8043d9c0)

Set: 41 probes written blind by qa, second-labelled fully blind by validator (labels stripped before it saw them), 40/41 agree, sealed in commits c063a700 and the second-label commit before scoring. C16 (causal "because" between two stated facts) is the one disagreement and is excluded from both rates. Rules alone, ruleset t242 (current code), no model call, no spend. Set is now SPENT: do not tune on it.

| Set | Catch (unsupported) | False flags (supported) |
|---|---|---|
| T-242b (main c826cce, before T-243/T-244) | 14/27 = 0.52 | 3/16 = 0.19 |
| **T-245 (main 8043d9c0, after T-244)** | **19/23 = 0.83** | **6/17 = 0.35** |

By category: altered_figure 7/7, partial_count_as_all 3/3, added_purpose 3/3, added_mechanism 2/3, contradiction 2/3, absolute_unbacked 1/2, added_role_or_detail 1/2.

Misses (need the model checker): C33 added mechanism ("using an in-house laundry"), C36 "all equipment HEPA-filtered", C37 wrong role holder, C41 contradiction ("we operate our own control room" vs "we do not run our own control room").

False flags, all checked against the passage text by the Studio Lead (labels are right, the rules are wrong):
- C02 "£412,000 a year" (passage "11% of turnover (£412,000)"; quote omits the figure): figure rule.
- C03 "£3,820,000" vs table cell "£3.82m" (decimal millions not normalised): figure rule.
- C04 "three point nine per cent" vs "3.9%": figure rule (spoken decimals).
- C05 Cyber Essentials expiry "3 September 2027", quote is the row label only: "quoted evidence is too short".
- C06 "in 2025/26" with the year in the heading, not near the cited cell: figure rule (the "years skip neighbour check" nit from T-244).
- C11 "35 of the 37 complaints": 37 is in the passage but not next to "complaints" by the neighbour test: figure rule.

Reading: the big catch-rate gain is mostly the figure rule, which this set stressed on purpose (quote omits the figure). But on that same shape it also flags 4 of 5 genuine figure claims, so on figure claims it barely separates true from false: it flags nearly every figure the quote does not carry. Precision, not recall, is now the problem; the demo gate (A6) cannot rest on these rules alone, and a false-flag rate of 0.35 would annoy a real bid writer.
Raw output: main-8043d9c0.json.
