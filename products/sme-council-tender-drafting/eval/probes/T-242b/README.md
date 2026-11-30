# T-242b held-out claim-checker probes (second set)

Written 2026-11-30 by qa.

Blindness conditions kept: the author did not open claimcheck.py, any test_tender_claimcheck*.py, eval/replay_*.py, eval/tune_*.py, eval/score_probes.py, eval/t231_routes.py, anything under reviews/, NEXT.md, or the existing T-242 probes.json (only the T-242 README for format). The only content input was eval/replay_data/library_passages.json. Every quote was verified as a verbatim substring of its cited passage by script.

Format: JSON list of {id, claim (ends with [E-n]), cited_ids, quote, expected, category, rationale}.

Counts: 43 probes over 24 passages. 27 unsupported, 16 supported.
- unsupported: partial_count_as_all 5, altered_figure 4, added_purpose 4, added_mechanism 4, absolute_unbacked 4, added_role_or_detail 3, contradiction 3
- supported: genuine_absolute 5, genuine_count 5, genuine_paraphrase 6

Passages not used: 1, 2, 3, 10, 17, 18, 26, 30 (3, 17, 18 only partly read by the author).

Do not tune rules against these probes. They measure out-of-sample catch rate only; once used for tuning they are no longer held out.
