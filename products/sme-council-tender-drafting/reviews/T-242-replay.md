# T-242: negative-count check and tighter row backing, offline replay

Offline. No model call, no spend. `eval/results/**`, `eval/probes/**`, `state/`, ledger, budget, prompt specs and SHAs untouched. Code: `app/backend/app/tender/claimcheck.py` (`partial_counts`, `partial_count_missing`, `_has_absolute`, `_row_backed(level)`; cue level 3 is the default, level 2 = T-241). Tests: `tests/test_tender_claimcheck_t242.py`. Scripts: `eval/replay_sheet.py` (new rule set `t242`; `t241` now means level 2), `eval/score_probes.py` (new; for the sealed T-242 probe set, `--ruleset t241|t242` compares before and after; tested only on a tiny synthetic file in the scratchpad, never on eval/probes).

## Rule
1. A claim with an absolute (all, every, each, everyone, none, no one, the whole, without exception, fully, complete/completed with an all-word or passive, 100%) is `unsupported` when a table row or clause of the cited evidence that shares content words with the claim gives n of m with n < m (`76/78`, `76 of 78`, `98 out of 102`) or a percentage below 100. Reason: "all/complete claimed but the evidence gives a partial count 76 / 78 (words)". Counting is limited to the best-matching clause(s) among ALL clauses that share a non-generic word (ties count; a clause that says "all" or gives a full count and wins backs the claim), judged per conjunct of the claim (split at and/but/while/comma) and only conjuncts that carry the absolute themselves are matched, so "all cleaning staff completed manual handling" is judged against the manual handling row (78/78), not the COSHH row that shares only "cleaning". Evidence is cut into clauses at ";". Generic words (staff, site, work, time words, the absolute words) and words that more than a third of the units share do not count as shared.
2. Not a partial count: performance figures in a clause with score, target, average, within, inside, against, by volume, spend, saving, discount ("resolved 94% inside 5 working days", "audit score 90.9%"). First version without this flagged 4 of 94 L3 and 4 of 72 L2 qa-supported rows (all were such figures or an unrelated clause), so it was added.
3. A claim that states the partial count itself (its numbers include n and m) is not flagged. "every 6 months" and "every six months" are not absolutes.
4. `_row_backed`: a row or sentence with a partial count never backs "all", even with the word "all" or a full count for another column.

## Replay numbers (L2 = eval/results/E2.review_sheet.qa.csv rows 1-100, 28 A6c rows, 72 qa-supported; quote variant S, F identical)
| Measure | T-241 (level 2) | T-242 (level 3) |
|---|---|---|
| L2 A6c caught by rules alone | 14/28 | 15/28 |
| L2 new flags on 72 qa-supported rows vs T-241 | - | 0 (variants S and F) |
| L3 new flags on 94 qa-supported rows vs T-241 | - | 0/94; L3 A6c 6/6 unchanged |
| A6a (E4 seeded, replay_checker on L3) | 40/40 | 40/40 |
| E4 false-flag (bar 0.15) | 10/130 = 0.0769 | 10/130 = 0.0769 |
| replay_checker E2 on L3 flags | 47 | 47 |

Newly caught L2 A6c row (after the review fixes only row 98; row 11 "all operatives and supervisors" was lost because its partial-count word sits in a conjunct with no absolute): row 98 ("All supervisors and site staff complete induction and required safety training", E-8: safeguarding supervisors 30/32 = 94%; qa reason COSHH 76/78, GDPR 97/102, safeguarding 30/32) and row 11 ("induction and training programme ... all operatives and supervisors", E-8). Row 98 is caught on the shared word "supervisor" and the row `Safeguarding ... supervisors | 30 / 32`; the COSHH row itself shares no non-generic word with that claim, so the reason names 30 / 32, not 76 / 78.

## Review fixes (T-242-review.md, CHANGES)
C1: best match is taken over all clauses, not only count-bearing ones (synthetic regressions: 25% of operatives, 1 of 3 complaints, 4 of 14 vans); conjunct-wise matching keeps row 98 and row 11. Partial-count hits now carry their own reason ("A cited passage gives a partial count (76 / 78) for what the claim says is all or complete."). "76 of the 78" and "76 of our 78" are parsed. `partial_count_missing` also cuts a clause at a full stop before a digit (S3; `_SENT_SPLIT` itself unchanged because figure scoping uses it). A unit whose partial the claim states itself is skipped whole. Replay after the fixes: L2 A6c 14/28 -> 15/28 (row 98 caught, row 11 lost), 0 new flags on 72 L2 and 94 L3, A6a 40/40, E4 false-flag 10/130, replay_checker E2 47 -> 47 (re-run; an intermediate version without the carries-the-absolute rule gave 11/130 and 50 flags on "100% renewable tariff" vs "61% of office ...").

## Limits
- Split cells (`| 76 | 78 |`), and "76/78 trained; COSHH" where subject and count sit in different ";" clauses, are not read; a clause with a skip word is skipped wholesale.
- All in-sample: the code was written looking at L2 rows 98 and 11 (the spec named them) and tuned against the L2/L3 false flags above. It is not a held-out measure; the sealed probe set (`eval/probes/T-242`, scored with `eval/score_probes.py`) is.
- Only counts written as n/m, n of m, n out of m or %. "Two of the staff", word numbers and counts spread over two cells are not read. A count in a clause with a performance word is ignored (a real "76/78 within deadline" partial would escape).
- The shared-word match is lexical; a claim about a different measure of the same group may be flagged or missed.
- Real model quote is not on the sheet: S and F variants stand in.
