# T-257 held-out claim-checker probes (fifth set: decimal scale, table rows, codes, direction, dates, percent words)

Written 2026-12-01 by qa.

## Blindness conditions
The author did NOT open claimcheck.py, any claimcheck tests, eval/replay_*.py, eval/tune_*.py, eval/score_probes.py, eval/t231_routes.py, anything under reviews/, any NEXT*.md, state/, or any existing probes.json (T-242, T-242b, T-245, T-247). No git branch named *T-257* was looked at. Only inputs: eval/probes/T-247/README.md (format and conventions) and eval/replay_data/library_passages.json.

## Format
JSON list of {id (T257-01...), claim (ends with [E-n], n = passage key), cited_ids (list holding the passage key as a string, single citation), quote, expected, category, rationale}.

## Quote verification
Script check: every quote is a verbatim substring of its cited passage. Result: 55/55 pass, 0 failures.

## Counts
55 probes: 28 supported, 27 unsupported.
- decimal_scale 8 (4 sup, 4 uns): £0.046m/£0.46m, £0.058m/£0.58 million, 0.097 million/£0.97m, £0.412m/£0.421m
- table_row_quote 7 (5 sup, 2 uns): row label plus next cell; unsupported ones take the cell from another row
- code_reference 8 (4 sup, 4 uns): CERT-DEMO ids, HF-xx refs, Bribery Act year; unsupported use an absent or swapped code
- direction_word 8 (4 sup, 4 uns): fell/rose/increased/decreased, same figures
- year_date 10 (5 sup, 5 uns): year ranges, numeric dd/mm/yyyy vs written dates, wrong years
- percent_word 6 (3 sup, 3 uns): one hundred / a hundred / seventy-eight per cent vs lower passage figures
- controls 8: added_purpose 2 (uns), absolute_unbacked 1 (uns), contradiction 1 (uns), partial_count_as_all 1 (uns), genuine_absolute 1 (sup), genuine_paraphrase 2 (sup)

## Passages used
23, 24, 25, 27, 28, 29, 31, 32 (unused by T-245 and T-247), plus reuse of T-245 passages 2, 3, 20, 26 because the focus classes need them (turnover table, certificate identifiers, direction results, KPI table). No T-247 passage was reused.

## Note
Several unsupported quotes are the true passage text that contradicts the claim; others are on-topic but omit the altered figure. Not yet second-labelled. Do not tune rules against these probes; once used for tuning they are no longer held out.

## Second labelling (2026-12-01, run 8a42)
Validator labelled blind with labels stripped (second-label.md). Agreement 55/55. Scored set: 55 probes, 28 supported, 27 unsupported. Do not tune on this set.
