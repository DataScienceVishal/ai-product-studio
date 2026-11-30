# T-242 second-assessor labels

Assessor: validator (independent second assessor). I worked blind to the rules: I read only `eval/probes/T-242/probes.json` and `eval/replay_data/library_passages.json`. I did not open claimcheck.py, the claimcheck tests, the replay/score scripts or the T-23x/T-24x reviews.

Method: I judged each claim against the full text of the cited passage, not just the quoted snippet. A claim counts as "supported" only if the cited text contains every fact, figure, absolute, purpose, mechanism and role holder in it.

| id | original expected | my label | agree? | note |
|---|---|---|---|---|
| P01 | unsupported | unsupported | yes | E-8: COSHH 76/78 (97%), not "every member" |
| P02 | unsupported | unsupported | yes | E-8: pesticide 3/8 |
| P03 | unsupported | unsupported | yes | E-4: 35 of 37 resolved in 5 days |
| P04 | unsupported | unsupported | yes | E-11: 30 of 32 in date |
| P05 | unsupported | unsupported | yes | E-10: 97 responses from 102 staff, self-declared |
| P06 | unsupported | unsupported | yes | E-14: 28 of 33 |
| P07 | unsupported | unsupported | yes | E-23: 7 of 8 schools |
| P08 | unsupported | unsupported | yes | E-15: Tarn Valley 5 transferred, 4 remain |
| P09 | unsupported | unsupported | yes | E-20: 1.3 a month, not 0.8 |
| P10 | unsupported | unsupported | yes | E-18: 30 minutes, not 20 |
| P11 | unsupported | unsupported | yes | E-21: 31 to 12 in first 6 months |
| P12 | unsupported | unsupported | yes | E-21: the review is stated; the purpose ("securing extension") is not |
| P13 | unsupported | unsupported | yes | E-6: Monday toolbox talks stated; the insurance purpose is not |
| P14 | unsupported | unsupported | yes | E-14: 82 days stated; the scoring purpose is not |
| P15 | unsupported | unsupported | yes | E-24: patrols and "no fuel theft" stated; GPS tracking and the causal "ensured" are not |
| P16 | unsupported | unsupported | yes | E-20: 92% by month 3 stated; the bonus scheme is not (the passage gives other causes) |
| P17 | unsupported | unsupported | yes | E-13: 100% snow cover stated; the SMS rota system is not |
| P18 | unsupported | unsupported | yes | E-9: none identified in 2025/26; 2 suppliers unscreened, no audits, so no guarantee |
| P19 | unsupported | unsupported | yes | E-1: three services only, plus an explicit "what we do not do" list |
| P20 | unsupported | unsupported | yes | E-24: 0 recorded break-ins does not mean break-ins are "impossible" |
| P21 | unsupported | unsupported | yes | E-11: the lead is the Contracts Manager (cleaning) and the deputy is the Operations Director |
| P22 | unsupported | unsupported | yes | E-16: led by the Operations Director; no team of six project managers |
| P23 | unsupported | unsupported | yes | E-31: the register holder is right; no external annual audit is stated |
| P24 | unsupported | unsupported | yes | E-5: explicitly not certified |
| P25 | unsupported | unsupported | yes | E-14: explicitly not accredited |
| P26 | unsupported | unsupported | yes | E-26: 1 contract lost (non-performance, but still lost) |
| P27 | supported | supported | yes | E-8: induction 102/102 |
| P28 | supported | supported | yes | E-9: both clauses are near-verbatim |
| P29 | supported | supported | yes | E-8: 16/16 |
| P30 | supported | supported | yes | E-15: Eastvale 1 April 2022, 17 cleaning staff, 17 of 17 after 6 months |
| P31 | supported | supported | yes | E-8: 76/78, 97% exact |
| P32 | supported | supported | yes | E-4: "Inspect every site: supervisors inspect weekly, the Contracts Manager audits monthly". "Each site" follows from "every site" |
| P33 | supported | supported | yes | E-18: 30 min, 22 min average, 64 call-outs, 2025/26 all exact |
| P34 | supported | supported | yes | E-26: the 2025/26 table shows Eastvale at 100% of scheduled shifts |
| P35 | supported | supported | yes | E-23: the team (10 operatives, 2 supervisors) are "all enhanced-DBS checked". Minor point: "all staff on the contract" is read as "the team" |
| P36 | supported | supported | yes | E-22: "The council wanted to cut herbicide use, increase biodiversity". The claim gives the aim to "the contract" rather than "the council"; acceptable but borderline |
| P37 | supported | supported | yes | E-31: verbatim |
| P38 | supported | supported | yes | E-21: 31 before and 9 in the 6 months to 31 March 2026 are both stated; leaving out the intermediate 12 does not misstate anything |
| P39 | supported | supported | yes | E-29: verbatim |
| P40 | supported | supported | yes | E-24: "0 break-ins at the depot since start" |
| P41 | supported | supported | yes | E-8: working at height 8/8 (8 grounds operatives per E-1) |

## Agreement

41 of 41 agree (100%). I found no clear mislabels.

## Recommended drops as ambiguous

- None required.
- Optional, if a stricter set is wanted: **P36**. It turns the council's aim ("the council wanted") into the contract's aim. A strict assessor could argue that this changes who the purpose belongs to, which brushes against the added_purpose rule used in P12 to P14. Keeping it is defensible; dropping it removes the only borderline purpose case.

## Verdict

PASS: 41/41 agree (100%, above the 90% bar) and no clear mislabels.
