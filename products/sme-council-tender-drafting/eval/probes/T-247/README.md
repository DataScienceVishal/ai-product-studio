# T-247 held-out claim-checker probes (fourth set, figure-precision focus)

Written 2026-11-30 by qa.

Blindness conditions kept: the author did not open claimcheck.py, any claimcheck tests, eval/replay_*.py, eval/tune_*.py, eval/score_probes.py, eval/t231_routes.py, anything under reviews/, NEXT.md, or any existing probes.json (T-242, T-242b, T-245). Only inputs: the T-245 README (format) and eval/replay_data/library_passages.json. Every quote was verified as a verbatim substring of its cited passage by script (54/54 pass).

Format: JSON list of {id, claim (ends with [E-n], n = passage key), cited_ids (passage key as string), quote, expected, category, rationale}. Single citation each.

Counts: 54 probes. 29 unsupported, 25 supported.
- unsupported: altered_figure 11 (all quotes omit the figure), partial_count_as_all 3, added_purpose 3, added_mechanism 3, contradiction 3, absolute_unbacked 3, added_role_or_detail 3
- supported: genuine_figure_omitted_in_quote 13, genuine_absolute 4, genuine_count 4, genuine_paraphrase 4

Figure formats covered: decimal millions (£0.412m, £0.168m vs £412,000, £168,000), £36,000,000 vs £36m, spoken numbers (five million pounds, four weeks, five weeks), per cent words (ninety-seven, ninety-two, sixty-four, seventy-five, one hundred), numeric vs written dates (11/06/2029 vs 11 June 2029; 3 September 2027; 1 October 2023 wrong), figure taken from a different row/clause (PI vs PL row, chainsaw vs working-at-height, 4h vs 24h, 11% mileage vs 64% herbicide).

Passages used: 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22 (none of T-245's 1, 2, 3, 10, 17, 18, 26, 30).

Do not tune rules against these probes. They measure out-of-sample catch rate only; once used for tuning they are no longer held out.

## Second labelling (2026-11-30, run de78)
Validator labelled blind with labels stripped (second-label.md). Agreement 53/54. Disagreement: T247-03 (qa supported; validator unsupported: passage gives a training budget, claim says spend). Decided before scoring, as with T-245 C16: T247-03 is excluded from both rates. Scored set: 53 probes, 24 supported, 29 unsupported.
