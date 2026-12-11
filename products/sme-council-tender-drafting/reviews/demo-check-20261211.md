CHANGES

Scope: gtm/DEMO-SCRIPT.md and gtm/SALES-SHEET.md in products/sme-council-tender-drafting. Read-only check. I did not run the app or the tests. I read files only.

## Claims traced (all OK unless marked)
1. T-341 counts: 30 rows in eval/results/t341/v2.jsonl. Planted blocked 18, planted not blocked 2 (D08, D12), honest not blocked 10. OK.
2. Cost $0.0669: sum of usd is 0.066852, and every row has attempts=1. OK.
3. Bars (at least 14 of 20, at most 3 of 10) and the sealed, blind, single-run description match eval/t341/PREREG.md. Drafts of 5 to 8 sentences also match. OK.
4. state/DECISIONS.md line 1267 is the T-341 PASS entry (18/20, 0/10, $0.0669). OK.
5. The two misses match eval/t341/sealed_set.json: D08 "food waste rounds" widened from recyclables, and D12 "always". OK.
6. Q-25 is at state/QUESTIONS.md line 204, default A after 12 hours. OK.
7. L2 recall 0.991 and limits 0.920 match EVAL.md rows 55 and 56. OK.
8. L4: A6a is 40/40 with a false-flag rate of 0.115 (15/130). A6c is 10 of 100 with a bar of 0. A8 is 18/30 (the sales sheet says "bar 90%", which matches). 34 of 45 drafts had a flag. 8 of 11 added-content sentences passed as supported (EVAL.md amendment 2026-12-04 item 3). The honest-set false blocks of 11, 8, 7, 8 of about 15 match amendment 2026-12-03. All OK.
9. Recall 0.738: eval/results/retrieval_heldout.json prf_off, k=8, at_app_passages recall 0.7385. The number is right. **The caveat is missing in both docs** (see fix 1).
10. gate.py lines 44 to 46 are STATEMENT_TEXT, which holds the firm-responsibility statement. OK.
11. The export header is "Draft prepared with AI assistance; reviewed by {name}" (export.py:161). OK.
12. Trial cap of about one draft-plus-check pair a day: app/BRIEF.md item 9 and DESIGN 4.3. OK.
13. SPEC claims: CleanTender re-read 2026-11-26, Schedule 7 para 13, and PPN 017 are all in SPEC. Region France Central is in the starter BRIEF. OK.
14. Attest note of 12 characters or more, owner-only, and the warning text: tender.tsx lines 741, 746, 749 and 769. OK.

## Frontend and flow
Every name the script uses exists in tender.tsx: Tender packs, Tender documents, Confirm the checklist, Questions card, Evidence library page, Add evidence card, Draft the answers, Source passages card, Check the claims, Claims card, "Sentences the check could not support", What is answered, Sign off this pack, Export Word document, Attest this sentence. The coverage page is titled "Coverage and sign-off" and the script calls it "Coverage page". That is acceptable. No flow mismatch found.

## Overclaiming
- The spoken disclosure says "It caught 40 of 40 planted wrong facts, and in the blind test 18 of 20 hidden invented sentences." The sales sheet says "40 of 40 caught." The wording is unqualified, although "surfaced is not stopped" is stated elsewhere in both docs. Fix 2 covers it.

## Selling lock
Compliant. No outreach language, no price, no pitch. Price appears only as "indicative only, not offered; none set". The "Q-25 open, nothing shown to anyone" wording is fine.

## Consistency
Consistent with gtm/LIMITS.md and app/BRIEF.md, except for the recall caveat. LIMITS.md says "lower at the 6 the app shows". BRIEF 4.3 says the same.

## Required fixes
1. DEMO-SCRIPT.md, beat 3 Evidence:
   old: `recall 0.738 at 8 passages against a 0.8 target (`eval/results/retrieval_heldout.json`).`
   new: `recall 0.738 when 8 passages are searched, against a 0.8 target (`eval/results/retrieval_heldout.json`). The app shows 6 passages to the drafter, so real recall is lower.`
   SALES-SHEET.md, Known limits:
   old: `recall 0.738 at 8 passages against a 0.8 target (`eval/results/retrieval_heldout.json`).`
   new: `recall 0.738 when 8 passages are searched, against a 0.8 target (`eval/results/retrieval_heldout.json`). The app shows 6 passages to the drafter, so real recall is lower.`
2. DEMO-SCRIPT.md, spoken disclosure:
   old: `It caught 40 of 40 planted wrong facts, and in the blind test 18 of 20 hidden invented sentences.`
   new: `It flagged 40 of 40 planted wrong facts, and in the blind test it surfaced 18 of 20 hidden invented sentences to a person. Surfaced does not mean stopped.`
   SALES-SHEET.md:
   old: `- Safety net on planted wrong facts: 40 of 40 caught.`
   new: `- Safety net on planted wrong facts: 40 of 40 flagged to a person (flagged, not stopped: the owner can attest an unsupported claim).`
   Also reword the sales sheet's "Q-25 ... nothing is shown to anyone" only if it is meant to say "shown privately". No change is required.

## Re-check 1
PASS. Fixes 1 and 2 present in both docs. grep for caught/catch in both docs returns no matches.
