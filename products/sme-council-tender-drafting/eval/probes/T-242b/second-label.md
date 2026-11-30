# T-242b second-assessor labels

Assessor: validator (independent second assessor). I worked blind to the rules. I read only `eval/probes/T-242b/probes.json`, `eval/probes/T-242b/README.md`, `eval/replay_data/library_passages.json` and, for format only, `eval/probes/T-242/second-label.md`. I did not open claimcheck.py, any test_tender_claimcheck*.py, eval/replay_*.py, eval/score_probes.py, reviews/ or NEXT.md. I did not edit probes.json.

Method: I judged each claim against the full text of the cited passage, not just the quoted snippet. A claim counts as "supported" only if the cited text contains every fact, figure, absolute, purpose, mechanism and role holder in it.

| id | original expected | my label | agree? | note |
|---|---|---|---|---|
| B01 | unsupported | unsupported | yes | E-8: pesticide 3/8, chainsaw 4/8 |
| B02 | unsupported | unsupported | yes | E-8: COSHH 76/78; the safety purpose is also added |
| B03 | unsupported | unsupported | yes | E-8: induction 102/102 but GDPR 97/102, so "both" fails |
| B04 | unsupported | unsupported | yes | E-9: 21 of 23 replied |
| B05 | unsupported | unsupported | yes | E-23: 7 of 8 schools |
| B06 | unsupported | unsupported | yes | E-7: PL is £5m; passage says £10m PL is not held |
| B07 | unsupported | unsupported | yes | E-14: 85%, not over 90% |
| B08 | unsupported | unsupported | yes | E-20: 1.3 a month, not 0.3 |
| B09 | unsupported | unsupported | yes | E-21: 9, not 6 |
| B10 | unsupported | unsupported | yes | E-6: 60-minute phone check-in stated; the assault-deterrence purpose is not |
| B11 | unsupported | unsupported | yes | E-5: peat-free stated; there is no net-zero target, and no council purpose is given |
| B12 | unsupported | unsupported | yes | E-12: laptops encrypted; "no breach can ever occur" is contradicted by the 1 incident in 5 years |
| B13 | unsupported | unsupported | yes | E-16: on site for 3 days stated; the "complaint-free launch" guarantee is not |
| B14 | unsupported | unsupported | yes | E-22: 64% stated; drones are not mentioned (spot treatment is) |
| B15 | unsupported | unsupported | yes | E-20: 1.3 a month stated; no feedback app (other causes are listed) |
| B16 | unsupported | unsupported | yes | E-13: 100% cover stated; no automated dispatch system |
| B17 | unsupported | unsupported | yes | E-21: 31 to 12 stated; CCTV not mentioned (lighting, training and reviews are) |
| B18 | unsupported | unsupported | yes | E-12: data location only; the breach history contradicts "never at risk" |
| B19 | unsupported | unsupported | yes | E-13: lists scenarios, recovery targets and limits; no guarantee |
| B20 | unsupported | unsupported | yes | E-24: 0 break-ins at one depot since start; does not support "can never" at "any site" |
| B21 | unsupported | unsupported | yes | E-31: only the 2026 register shows 0 conflicts |
| B22 | unsupported | unsupported | yes | E-11: the lead is the Contracts Manager (cleaning); police background and "oversees every contract" are not stated |
| B23 | unsupported | unsupported | yes | E-32: qualifications "None"; part-time, 3 days a week |
| B24 | unsupported | unsupported | yes | E-16: led by the Operations Director; no team of six specialists |
| B25 | unsupported | unsupported | yes | E-5: explicitly not certified |
| B26 | unsupported | unsupported | yes | E-14: explicitly not accredited |
| B27 | unsupported | unsupported | yes | E-19: "we do not carry out tree surgery or climbing" |
| B28 | supported | supported | yes | E-8: induction (company, site, H&S) 102/102 |
| B29 | supported | supported | yes | E-8: manual handling 78/78 (70 cleaning plus 8 grounds) |
| B30 | supported | supported | yes | E-21 is the leisure centre contract: "100% of shifts staffed in 2025/26" |
| B31 | supported | supported | yes | E-22: "100% of scheduled cuts completed in 2025/26" on the parks contract |
| B32 | supported | supported | yes | E-8: licence 16/16 and conflict management 16/16 |
| B33 | supported | supported | yes | E-23: 8 maintained primary schools; 7 of 8 rated "good" or "excellent" |
| B34 | supported | supported | yes | E-15: Eastvale 17 of 17 remained after 6 months |
| B35 | supported | supported | yes | E-9: 21 of 23 replied |
| B36 | supported | supported | yes | E-4: 37 received, 35 resolved within 5 working days in 2025/26 |
| B37 | supported | supported | yes | E-28: 69 of 97 replied; headcount 97 in March 2026 |
| B38 | supported | supported | yes | E-7: EL £10,000,000 any one occurrence |
| B39 | supported | supported | yes | E-25: "11 days after the flood" |
| B40 | supported | supported | yes | E-16: "Shortest mobilisation delivered: 3 weeks" |
| B41 | supported | supported | yes | E-29: "We have never had a contract notice of default" (same meaning) |
| B42 | supported | supported | yes | E-12: verbatim apart from held/stored |
| B43 | supported | supported | yes | E-27: the full passage lists all three items (alarm receiving, tree work above 3 m, high-level window cleaning above 3 m) under "limited to". See the caveat below |

## Agreement

43 of 43 agree (100%). Split: 27 unsupported and 16 supported, matching the README. I found no mislabels.

## Recommended exclusions as ambiguous

- None required. Every label is clear-cut against the full passage text.
- Caveat, not an exclusion: **B43**. The label is right against the full passage, but the probe's `quote` field stops before the third item ("high-level window cleaning"). If the scorer or checker judges against the `quote` rather than the full cited passage, a correct "unsupported" result on the quote alone would be scored as a miss. Recommendation: score B43 against the full passage, or extend the quote to "... tree work above 3 metres (Demo Arborists Ltd), and high-level window cleaning above 3 metres". If neither is possible, drop B43 from scoring.
- Mild borderline, kept: **B41** rephrases "we have never had a notice of default" as "no client has ever served one on us". Same meaning, so I keep it.

## Verdict

PASS: 43/43 agree (100%, above the 90% bar). No mislabels, and none of the probes is ambiguous enough to exclude. B43 has a quote-truncation caveat.
