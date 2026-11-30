# T-242 held-out claim-checker probes

Written 2026-11-30 by qa, blind to the checker rules: the author did not open claimcheck.py, its tests, the replay/tune/route eval scripts, or any T-23x/T-24x review. The only input was eval/replay_data/library_passages.json (plus the task brief).

Format: probes.json is a JSON list of objects with id, claim (ends with [E-n] citation), cited_ids, quote (verbatim substring of the cited passage, verified by script), expected (supported|unsupported), category, rationale.

Counts: 41 probes over 21 passages. 26 unsupported, 15 supported.
- unsupported: partial_count_as_all 8, altered_figure 3, added_purpose 3, added_mechanism 3, absolute_unbacked 3, added_role_or_detail 3, contradiction 3
- supported: genuine_absolute 6, genuine_count 6, genuine_paraphrase 3

Do not tune rules against these probes; they are for measuring out-of-sample catch rate only. If a probe is used for tuning, it is no longer held out.
