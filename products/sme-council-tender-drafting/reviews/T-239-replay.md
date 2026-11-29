# T-239: claim-checker rule 3b (added purpose, mechanism, trigger, judgement), probe and offline replay

Offline. No model call, no spend. `eval/results/**`, `eval/ledger.jsonl` and `eval/budget.json` are untouched. Code: `app/backend/app/tender/claimcheck.py` only (`added_purpose_missing`, one `elif` in `apply_rules`). Tests: `app/backend/tests/test_tender_claimcheck_t239.py` (27 tests: 6 probes, 17 backed-cue negatives incl. inflected verbs, "not met" and "failure", 3 other positives and untouched cases, 1 timing bound; all passing). Review fixes (24ab8e0): stemmer made symmetric (ensures/ensure), trigger compared on its own outcome word, trigger regex linear; replay numbers unchanged. Method as T-235: `eval/replay_checker.py` (`e4`, `e2`) with `RESULTS` pointed at `eval/results/L3`, new `apply_rules` against the recorded model claims and the full library passages; the L3 rows keep `model_verdict` and `model_quote`, so the rule side is exact.

## Why this lever

The L3 E2 qa sheet has 6 claims judged unsupported (A6c bar 0). Rows 10, 11, 33, 44, 68, 69. In all six the numbers are right and the claim adds a framing the cited passage does not state: a purpose, a mechanism, a trigger or an interpretation (reviews/T-229-L3E2-sheet-qa.md).

## Probe table (step 1)

"Recorded" = the checker as it ran in L3 (model verdict and quote as recorded; the checker in the recorded run saw the passage cut at 1700 characters, the sheet holds it whole; results are the same cut or not). "Rules alone" = model verdict forced to `supported`, with the model's own quote, or where the model gave none (33, 68, 69) the sentence of the passage a model would quote.

| Row | Added content | Recorded checker (before) | Rules alone, before 3b | Rules alone, after 3b |
|---|---|---|---|---|
| 10 | "Key risks include ... the absence of a second depot and ISO 22301" | flagged (rule 3 figure, only because the model quote was a different bullet) | caught by accident (same quote defect); a clean quote ("we have no second depot and no ISO 22301 certification") escapes | caught by 3b ("Key risks": no "risk" in E-13) |
| 11 | "we can rely on key-holder alarm response performance ..." | flagged (rule 2, model quote spanned two passages) | caught by accident (same quote defect); a clean quote escapes | caught by 3b ("can rely on": no "rely") |
| 33 | "... to comply with COSHH requirements" | flagged (model said unsupported) | escapes | caught by 3b ("comply", "requirements" not in E-6) |
| 44 | "All accidents are logged and incidents are reviewed" | NOT flagged (model supported, quote fine) | escapes | caught by 3b ("incident" does not stand before a form of "review") |
| 68 | "these reviews feed into corrective actions and management review" | flagged (model said unsupported) | escapes | caught by 3b ("feed" not in E-4/E-5) |
| 69 | "If a target is missed we log corrective actions ..." | flagged (model said unsupported) | escapes | caught by 3b ("missed" not in E-4/E-29) |

Rows caught: recorded checker 5 of 6 (row 44 escapes); rules alone before 3b 2 of 6, both by a quote defect; after 3b the rules alone catch 6 of 6 (4 rows newly, 2 by a real rule).

Honest limit: the cue list was written from these six rows. The six are in-sample; the false-flag numbers below are the check, plus the L2 drafts as an out-of-sample read.

## The rule (step 2)

A claim clause with one of these cues is `unsupported` when the cue's words are in none of the cited passages (stems, `match_tokens` normalisation, joined cited passages):

- purpose, whole clause checked (cue verb and the content words up to the clause end): "in order to", "so that", "to comply with / ensure / meet / satisfy / demonstrate / guarantee / prevent / reduce / protect / safeguard / assure";
- mechanism or judgement, only the cue words: "feed(s) into" (needs "feed", "fed", "inform"), "can/could/may/will rely/depend/count on" (needs rely, reliable, depend ...), "key/main/principal/biggest/major risk(s)" (needs risk, hazard, threat), "if/whenever/should a/the target/KPI/SLA/standard/deadline/threshold is missed / not met / breached / exceeded / failed" (needs the subject word and miss, breach, fail or exceed);
- passive review: "<subject> is/are reviewed": the last content word of the subject must stand within 30 words before a form of "review" in the evidence (30: a first try of 12 flagged "Assignment instructions are reviewed every 6 months", F04, whose subject stood 13 words before "reviewed").

Not touched: any claim without a cue, rules 1 to 6, the claimcheck prompt and its SHA.

Negative tests: each cue with the purpose in the passage ("to comply with COSHH requirements" when the passage says so, feed, rely, key risks, missed target, a supported passive in two forms) is not flagged; a claim without a cue is untouched; a cue word that is only in an uncited passage does not back the claim.

## Numbers (step 3)

| Measure | Main before T-239 | After |
|---|---|---|
| A6a seeded caught, L3 E4 replay | 40/40 | 40/40 |
| False-flag rate, L3 E4 replay (bar 0.15) | 10/130 = 0.0769 | 10/130 = 0.0769 |
| Flags, L3 E2 drafts (505 claims, 45 drafts) | 45 | 47 |
| Drafts with zero flags, L3 E2 | 22 | 21 |
| New flags among the 94 qa-yes cited rows (rows 1-100 of the sheet; the sheet has 111 yes in all, the other 17 are gap-marker rows that assert nothing) | n/a | 0 of 94 |

The two new flags on L3 E2 drafts (a new rule 3b flag on a claim the model called supported):

1. S05 Q12, "All accidents are logged and incidents are reviewed; ..." = sheet row 44, a true positive (qa judged it unsupported).
2. S05 Q8, "System-level performance and objectives are reviewed at the management review each January where measurable objectives are set or revised [E-4]". E-4 says "Review the system at a management review each January and set measurable objectives". This one is arguably a false flag (the subject "objectives" is named after "review" in the passage, "performance" is not stated); it was not in the 100-row sheet sample. The passive cue cannot tell it from row 44 by words alone, and I kept it: one claim in 505. If the Studio Lead prefers zero, dropping the passive cue loses row 44 only (5 of 6 then).

False-flag estimate on real drafts: 0 of 94 qa-yes rows; 1 arguable false flag in 505 claims of the L3 E2 drafts (about 0.2%); 0 added on the 130 L3 E4 claims (the earlier 12-word window had added one, F04, fixed by the 30-word window).

Out-of-sample read, L2 E2 drafts (v1 prompt, 584 claims, scenario A): flags 302 to 315, 13 new, all with model verdict `supported`. They read as added purposes ("to reduce waste and exposure", "to reduce paper copies", "to reduce downtime", "to ensure continuity of pay", "to ensure rosters ... are confirmed", "to meet annual totals", "to reduce weed pressure"). I read them against the claim text only, not against each passage; a few may be backed. L2 E4 replay unchanged (false-flag 49/130, A6a 40/40).

## What stays open

- Row 44 is caught only through the passive cue; the cue is lexical and has the false-flag cost above.
- Purpose phrased with other verbs ("so as to", "aimed at", "which allows us to", "this gives ...") is not covered.
- A purpose cue checks words, not meaning: "to meet the specification" passes when "meet" and "specification" are anywhere in the cited passages.
- The rule acts on claims the model marked `supported`; claims the model never listed are still covered only by rule 6.
