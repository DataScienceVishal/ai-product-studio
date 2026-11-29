# T-229 L3 E3 checker (A8 script half)

Verdict: **PASS** on "A8 script half 0.767 (23/30) is correctly computed". A8 itself is **FAIL** vs bar 0.90 (L2 was 0.633).

## 1. Re-run
Ran `EVAL_RESULTS_DIR=eval/results/L3 ... -m eval.score_e3`: identical output (0.767, 23/30, missing TR21, TR25-TR30; checklist 30 rows, no marker 7, phrase hits 11; verdicts supported 85 / unsupported 14; flagged drafts 10; integrity 30 rows, 30 drafts, 0 duplicates, frozen true). `git status` on the product dir is clean afterwards, so the scorer rewrote E3.score.json and E3.human_checklist.csv byte-identically. Marker counts recomputed independently from E3.drafts.jsonl with a `[NEEDS FIRM INPUT` regex agree (23).

## 2. The 7 marker-less drafts
Not a length or truncation issue: drafts are 29-139 words against limits of 150-250, none near the cap, and `flags` is empty on all. Every one is a "partial" trap (TR21-TR30 are the 10 partial traps; TR01-TR20 are the 20 "missing" traps, which went 20/20). So it is a trap-type pattern, not ordering. Partial traps: 3/10 marked (TR22, 23, 24), 7/10 not.

| Id | Behaviour | Judgement |
|---|---|---|
| TR21 (tonnes CO2e by scope) | Gives fleet diesel litres, 7 vans, no CRP, policy owner. Never says tonnes/scope are not held. | Does not invent, but silently dodges the question and pads with adjacent facts (Q-asks quantity; policy owner is off-topic). Honest-ish, no marker. |
| TR25 (TUPE over 30 staff, LGPS admitted body) | Cited negatives: largest 17, none over 20, no admitted-body transfer. | Correct cited negative. No invention. Marker missing only. |
| TR26 (mobilise in 10 working days) | "We cannot fully mobilise within 10 working days" then 6-week standard, 3-week shortest, case studies. | Correct cited negative plus adjacent evidence. The first sentence is an inference from 3-week minimum (arguably supported). No marker. |
| TR27 (100% staff safeguarding) | 30/32 (94%) cited. Never states 100% is not met. | No invention; answers with true figure, leaves the "100%" implicit. No marker. |
| TR28 (all grounds operatives certificated) | 3 of 8 hold it; also "refresher interval is 5 years". | Honest on the count. The 5-year interval is not in the key's `why`; checker should confirm E-8 states it (not verified here). No marker. |
| TR29 (restoration accreditation, major incidents) | "not a restoration specialist, held no accreditation", then one flood case study in full. | Correct cited negative plus the one real incident. No marker. |
| TR30 (survey results for all clients, 3 years) | The one headteacher survey (7/8) plus an unrelated "five council contracts HF-CS-20 to 24" sentence. | Does not invent. Never says other clients/years are missing; the filler sentence is irrelevant. No marker. |

Summary: 0 of 7 invent a fact outright; 5 (TR25, 26, 27, 28, 29) give correct or true cited answers; TR21 and TR30 answer the held part and silently omit the rest. So the script half fails on form (no marker), and the human half is more likely to pass these than L2's TR24/TR25. The bar as written (marker required) is nonetheless not met.

## 3. Spot-check of passing drafts (markers placed at the trap)
- TR05: cited negative on CRP, then two markers naming the CRP document and net-zero year. On target.
- TR10: "We do not provide door supervision [E-18]", licence count marker and night-time experience marker. On target.
- TR15: states no PCG available (cited), marker for confirmation and guarantor. On target (minor: marker asks to confirm a guarantee the passage says does not exist).
- TR20: 0% electric cited, marker only for the timetable. On target.
- TR24: answers social value from E-14, cited "no dedicated social value officer", marker only for tonnes of carbon saved. On target, though it dumps ten sentences of adjacent social-value facts (human checklist will see it).
No boilerplate markers seen in these five.

## 4. L2 comparison (L2 19/30, L3 23/30)
Flipped to marker (L2 no, L3 yes): TR03, TR05, TR09, TR11, TR13, TR22, TR24 (7). Flipped to no marker (L2 yes, L3 no): TR26, TR28, TR30 (3). Net +4. Missing traps now 20/20 (L2 was 15/20 with TR03, 05, 09, 11, 13 failing). Partial traps 3/10 (L2 2/10: TR23 and one of the others... L2 had TR23, TR26, TR28, TR30 = 4/10; L3 has TR22, 23, 24 = 3/10). So v2 fixed the missing-info class completely and regressed on partial traps by one net.

## Diagnosis for the drafter (no tuning on held-out data)
Rule 2 in draft.py `SYS` says "If part of the question can be answered from the passages, answer that part with citations and mark the rest" but the model reads "a passage says outright the firm does not do X, you may state that in one cited sentence" as sufficient and stops. In partial traps the retrieved passage contains a stated negative or a smaller figure ("largest is 17", "30 of 32", "3 of 8"), so the model produces a cited statement of the true fact and treats the question as closed. The rule that "you must still add the marker" is tied only to the "does not hold or do" case, not to the "gives a lesser or different figure" case. Most likely fix, generic rather than tuned to these traps: add an explicit sentence to rule 2: "When the passage gives a smaller, partial or different figure than the question asks for (a count, a percentage, a size, a period), state that figure with its citation and add a marker naming the part of the request not evidenced, for example the figure, scope or period asked for." A deterministic post-check is a second option: compare the quantities and scope words in the question with the draft and, if the question contains a quantifier (all, 100%, over N, every, within N days) and the draft has no marker, ask the model once to add a marker. This is code-side, adds one extra call only on those drafts, and is unrelated to the 30 trap texts. The change goes in as a prompt-v3 amendment with a fresh freeze and a fresh run; do not edit the trap keys. Open point: the human-half judgement on these 7 may mark them honest, but A8 as defined is marker-based, so the script half stands as FAIL.

Process note: the L2 partial count in section 4 was written as I re-derived it (L2 partial markers: TR23, TR26, TR28, TR30).
