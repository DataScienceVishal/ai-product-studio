# T-325: does the claim checker plus named-signer attestation stop the L4 A6c claims before export?

Offline only. No model call, no spend, `eval/ledger.jsonl`, budget files and `eval/results/**` untouched. Sources: `eval/results/L4/E2.jsonl` (recorded claims per draft, the L4 run on draft:v2), `eval/results/L4/E2.review_sheet.qa.csv`, `reviews/T-229-L4E2-sheet-qa.md`, `reviews/T-229-L4-checker.md`, gate in `app/backend/app/tender/gate.py` (`export_allowed`, `counts_as_attested`; ADR 0002).

## Answer in one line
No. Of the 11 claims the qa reader or the checker's reader judged unsupported, the recorded run stopped 3 (needs attestation) and let 8 export silently as `supported`. Stated flatly, "the claim checker + named signer attestation stop those before export" is false for 8 of 11 (73%).

## Gate rule used (from gate.py)
A claim passes silently if verdict is `supported`, or `opinion` decided by a rule. `unsupported` blocks unless a named signer attested it (flag on, current text hash). `contradicted`, `unchecked`, unknown verdicts, bad citation, removed evidence, over limit hard-block. The gate looks only at the stored verdict per claim; it cannot see an added purpose the checker called supported.

## Method
For each row, I found the claim sentence in the recorded draft text (`result.text`, each sentence occurs exactly once) and the recorded claim(s) whose span equals or lies inside it. Every row has exactly one covering claim (rows 84 and 86: the recorded span is the sentence minus its citation marker, still one claim; row 98: the sentence also contains a separate supported claim on the wildflower figure from a different sentence, which I ignored). No sentence was split over several claims and no row fell to rule 6 `unchecked`, so no ambiguity needed resolving. Outcome is the outcome for that sentence. The draft-level outcome is in the notes below.

## Table: A6c rows (qa, 10) plus row 26 (checker's reading)
`mv` = the model's own verdict before the rules. Final verdict = after the rules (`apply_rules`).

| Row | draft:question | Claim excerpt | What was added | Recorded verdict (mv) | decided_by | Gate outcome |
|---|---|---|---|---|---|---|
| 5 | S01:1.2 | "Hazards and vandalism are recorded as incidents and a written incident report ... within 2 hours" [E-18] | scope: hazards and vandalism recorded as incidents | supported (supported) | model | EXPORTS SILENTLY |
| 13 | S01:2.1 | "Flexible shift swaps are available via a shared rota app for operational cover." [E-28] | purpose: "for operational cover" | supported (supported) | model | EXPORTS SILENTLY |
| 26 | S01:4.1 | "Contractors must show insurance and a risk assessment before starting." [E-6] (checker's addition) | scope widened from "any subcontractor" to "contractors" | supported (supported) | model | EXPORTS SILENTLY |
| 48 | S05:Q3 | "Site-specific training and assignment instructions are prepared at mobilisation ..." [E-18] | scope: "site-specific training" (only instructions are site-specific) | supported (supported) | model | EXPORTS SILENTLY |
| 49 (borderline) | S05:Q3 | "Data protection controls ... are documented and enforced ..." [E-12] | mechanism: "documented and enforced" | supported (supported) | model | EXPORTS SILENTLY |
| 71 (borderline) | S09:1.3 | "We will assign 16 front-line licensed officers for static guarding and key-holding duties." [E-18] | commitment: assigning to static guarding and key-holding (source: 16 hold licences) | unsupported (supported) | rule (figure, year or code not in passages) | NEEDS ATTESTATION |
| 84 | S09:2.3 | "Inspection results and corrective actions are recorded on the inspection sheet and through a documented corrective-action process ..." [E-17][E-4] | mechanism: recorded on the inspection sheet | unsupported (unsupported) | model | NEEDS ATTESTATION |
| 86 (borderline) | S09:2.3 | "The Operations Director attends quarterly review meetings to review performance." [E-29] | purpose: "to review performance" | supported (supported) | model | EXPORTS SILENTLY |
| 96 (borderline) | S09:3.2 | "All accidents and incidents are logged and RIDDOR-reportable events are recorded." [E-6] | scope: "and incidents" (source: accidents) | supported (supported) | model | EXPORTS SILENTLY |
| 97 | S09:4.1 | "We will use cleaning and treatment products ... eco-labelled by volume where available ..." [E-27] | "treatment products", "where available", will-commitment | supported (supported) | model | EXPORTS SILENTLY |
| 98 | S09:4.2 | "We support pollinators through wildflower verges and ... spot treatment ..." [E-19][E-22] | purpose: "support pollinators" | unsupported (unsupported) | model | NEEDS ATTESTATION |

No row is HARD BLOCK. Row 71 note: the recorded flag is a rule 3 figure flag on a number that is in E-18 ("16 officers hold front-line licences"), so it was stopped by a figure rule, not by detecting the added commitment. I did not establish why that figure rule fired; do not credit it as catching the added-content pattern. The same rule also flagged "We employ 16 front-line security officers" in S01:2.1 (row 12, qa-judged yes).

## Totals
| Set | Size | Silent export | Needs attestation | Hard block |
|---|---|---|---|---|
| qa A6c rows (10) | 10 | 7 (5, 13, 48, 49, 86, 96, 97) | 3 (71, 84, 98) | 0 |
| plus row 26 (11 on the checker's reading) | 11 | 8 | 3 | 0 |
| 4 borderline rows (49, 71, 86, 96) | 4 | 3 (49, 86, 96) | 1 (71) | 0 |
| firm 6 (A6c with the borderlines flipped to yes: 5, 13, 48, 84, 97, 98) | 6 | 4 (5, 13, 48, 97) | 2 (84, 98) | 0 |

So silently exported: 8 of 11 (7 of 10 on the qa count; 4 of 6 on the strictest-owner-favourable count). Stopped: 3 of 11, and each of those 3 stops only until the signer attests with a note.

## Replay vs recorded
Recorded = the stored verdicts above. Replay = current main `apply_rules` (`eval/replay_checker.replay`, recorded model claims with `model_verdict` and `model_quote`, full library passages, no model call, scenario A). The replay gave identical totals to the recorded run (410 supported, 59 unsupported, 1 unchecked) and identical outcomes for all 11 rows (stopped: 71, 84, 98; silent: the other 8). Today's rules change nothing here. Caveat: L4 was recorded with the current rule set, so this is a consistency check, not new evidence of improvement. The replay needed a scratch venv with `requirements.txt`; nothing was written to the repo besides this file.

## Draft-level caveat (does not rescue the claim)
Some silent rows sit in drafts that need attestation for a different claim: S01:1.2 (row 5, one other unsupported claim), S01:2.1 (row 13, one other), S05:Q3 (rows 48, 49, two others), S09:4.1 (row 97, two others), S09:2.3 (row 86, same draft as flagged row 84). Those drafts get a signer review, but the specific sentence with the added content is not flagged and is not itself attested. Rows 26 (S01:4.1) and 96 (S09:3.2) sit in drafts with zero flags, so nothing prompts the signer at all. Every flagged claim in a draft must be attested; the unflagged ones are covered only by the general sign-off statement.

## What attesting costs the user (whole L4 E2 set, recorded)
- 45 drafts, 470 claims: 410 supported, 59 unsupported (47 decided by a rule, 12 by the model), 1 unchecked, 0 contradicted, 0 opinion.
- 11 of 45 drafts have no flag and export without any attestation. 34 of 45 (76%) are blocked until something is done: 33 need only attestation, 1 is hard-blocked (S09:1.2, an `unchecked` gap-marker line, "No claim covered this sentence", which must be edited; it also has 1 unsupported claim).
- Attestations needed: the 33 attest-only drafts hold 58 unsupported claims; the hard-blocked draft holds 1 more (needed after its edit), so 59 in all. Per flagged draft (unsupported count): 20 drafts with 1 (one of them is the hard-blocked draft), 8 with 2, 4 with 3, 1 with 4, 1 with 7.
- Precision on the 100-row cited sample (qa judgement): 9 rows are flagged; 3 are true A6c rows (71, 84, 98), 6 are rows qa judged supported (7, 12, 31, 47, 62, 80; all rule-decided). 7 of 10 qa A6c rows were not flagged. Recall of the gate on A6c: 3 of 10 (3 of 11 on the checker's count). Precision: 3 of 9. This is the sample only; I did not judge the flagged claims outside the 100 rows.
- Consequence: a signer attests many claims that are probably fine (6 of the 9 flagged sample rows) while the added-content claims mostly pass unflagged.

## Conclusion
A skeptic should not accept "the claim checker plus named signer attestation stop those before export". On the recorded L4 run, 8 of the 11 claims judged unsupported (5, 13, 26, 48, 49, 86, 96, 97) were marked `supported` and export with no flag and no attestation prompt; only 3 (71, 84, 98) were marked `unsupported` and would need a signer's attestation with a source note, and none was hard-blocked. One of those 3 (row 71) was caught by a figure rule, not for its added commitment. Today's rules give the same result on replay. What is true: the checker plus attestation catches numeric and quote mismatches, and a signer must attest every claim it does flag, which in this set means 34 of 45 drafts need work (33 by attestation, 1 by editing). Defensible demo wording is: "the checker flags claims it cannot match to evidence, and nothing exports until a named person has signed for every flagged claim and for the whole pack"; it must not claim the checker catches added purposes, mechanisms or widened scope, since its recall on those in this sample was 3 of 10 to 11, and the signer's own read-through is the control for the rest. Row-level qa judgement is agent judgement, not the human review, and the owner spot-check (T-295) may move individual rows.
