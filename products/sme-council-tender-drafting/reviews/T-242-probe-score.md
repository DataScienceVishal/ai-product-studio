# T-242 held-out probe score (scored once, 2026-11-30 01:31Z, run ba05)

Probes: eval/probes/T-242/probes.json, 41 probes (26 unsupported, 15 supported), written by qa blind to the rules,
sealed at commit 848e949 before the rule code was committed (b877f0e) or scored; second-labelled blind by validator,
41/41 agree (second-label.md). Scorer: eval/score_probes.py, rules only, model verdict forced "supported", quote = probe quote.
Raw output: eval/probes/T-242/scores/probes-t241.json, probes-t242.json.

| ruleset | catch rate (unsupported) | false flags (supported) |
|---|---|---|
| t241 (level 2) | 12/26 = 0.46 | 2/15 = 0.13 |
| t242 (level 3, partial counts) | 14/26 = 0.54 | 3/15 = 0.20 |

Per category, t241 -> t242: partial_count_as_all 3/8 -> 5/8; altered_figure 3/3; contradiction 2/3; added_purpose 2/3;
added_mechanism 1/3; added_role_or_detail 1/3; absolute_unbacked 0/3 (both).

t242 misses: P02, P07, P08 (partial counts), P14 (purpose "helping us win"), P16, P17 (mechanism "through", "activated through"),
P18, P19, P20 (absolutes "no ... anywhere", "any", "impossible"), P22, P23 (added roles/detail), P25 (contradiction).
False flags: P30 and P34 (figure rule; both also flagged under t241), P35 NEW in t242: "All staff on the Tarn Valley schools
contract are enhanced-DBS checked [E-23]" flagged as added purpose/mechanism although the passage says "all enhanced-DBS checked".

Reading: rules alone catch about half of unsupported claims out of sample; the T-242 change is a small net gain with one new
false flag. These probes are now spent as a held-out set (they have been seen); any fix made after reading this file must be
measured on a NEW sealed set.
