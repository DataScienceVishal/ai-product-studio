# T-245 held-out claim-checker probes (third set)

Written 2026-11-30 by qa.

Blindness conditions kept: the author did not open claimcheck.py, any claimcheck tests, eval/replay_*.py, eval/tune_*.py, eval/score_probes.py, eval/t231_routes.py, anything under reviews/, NEXT.md, or any existing probes.json (T-242, T-242b). Only inputs: the T-242b README (format) and eval/replay_data/library_passages.json. Every quote was verified as a verbatim substring of its cited passage by script (41/41 pass).

Format: JSON list of {id, claim (ends with [E-n]), cited_ids, quote, expected, category, rationale}.

Counts: 41 probes. 23 unsupported, 18 supported.
- unsupported: altered_figure 7 (6 where the quote omits the figure), partial_count_as_all 3, added_purpose 3, added_mechanism 3, contradiction 3, absolute_unbacked 2, added_role_or_detail 2
- supported: genuine_figure 5 (all with quote omitting the figure; some reformatted, e.g. 71% as seventy-one per cent, £3.82m as £3,820,000), genuine_absolute 5, genuine_count 5, genuine_paraphrase 3

Passages used: 1, 2, 3, 10, 17, 18, 26, 30 (all single-citation).

Do not tune rules against these probes. They measure out-of-sample catch rate only; once used for tuning they are no longer held out.
