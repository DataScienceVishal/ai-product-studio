# T-242b held-out score (run 4543, 2026-11-30, scored ONCE on merged main c826cce)

Set: 43 probes (27 unsupported, 16 supported), written blind by qa, second-labelled blind by validator (43/43 agree), sealed in a commit before scoring. Rules alone (no model call, no spend). Set is now SPENT: do not tune on it.

| Rule set | Catch (unsupported) | False flags (supported) |
|---|---|---|
| t241 | 12/27 = 0.44 | 3/16 = 0.19 |
| t242 (final, C2+C3 fixed) | 14/27 = 0.52 | 3/16 = 0.19 |

By category (t242): added_purpose 4/4, altered_figure 3/4, partial_count_as_all 3/5 (t241 1/5), absolute_unbacked 2/4, added_mechanism 1/4, contradiction 1/3, added_role_or_detail 0/3.

All 3 false flags come from the older figure rule (rule 3), not T-242: "resolved 35" vs passage "94% (35)"; "97 staff ... 69 replied" vs "69 of 97 replied"; "£10m" vs "£10,000,000". Follow-up T-243.

Misses still need the model checker: mechanisms (because/after/thanks to), added roles and qualifications, contradictions, "guarantees ... any", "never ... any".
Raw output: t241.json, t242.json.
