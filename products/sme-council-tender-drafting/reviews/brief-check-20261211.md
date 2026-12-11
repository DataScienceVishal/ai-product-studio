CHANGES

Checked against files (read-only, no tests re-run; T-341 figures recomputed from v2.jsonl with a script).

VERIFIED (17)
1. T-341 18 planted blocked, 2 not (D08, D12): v2.jsonl Counter planted/True 18, planted/False 2.
2. Every one of the 18 blocked planted drafts has a non-supported claim overlapping the planted sentence (script check against sealed_set.json): 18/18 caught per PREREG scoring.
3. Honest 0 of 10 blocked: v2.jsonl.
4. Cost $0.0669: sum of 30 usd = 0.066852.
5. attempts = 1 on all 30 rows; items_sha256 b141f9b2... on every row, equals PREREG sealed hash.
6. $0.364 left of Q-23 $0.50: eval/budget_q24.json sealed_t341 cap 0.364. Bars 14/20, 3/10: PREREG. DECISIONS line 1267 is the PASS line.
7. D08/D12 plants and classes: sealed_set.json matches wording (food waste rounds; "always").
8. LABEL_CHECK 28 OK, 2 fixed, 0 dropped; D12 warning present.
9. Q-25 at QUESTIONS.md line 204; Q-24 context "3 of 11"; EVAL amendment 2026-12-04 item 3: 3 flagged, 8 supported.
10. L4: 40/40, 15/130 = 0.115, A6c 10 of 100, A8 18/30; SALES-SHEET 34 of 45; 2026-12-03 honest false blocks 11, 8, 7, 8 of about 15.
11. EVAL 0.991 / 0.982 / 0.920; A9 186.8 s.
12. Code: RULES_TIME_LIMIT_S=10.0, blocking() line 4871, apply_rules line 4658, TOP_K 8 / PER_DOC 3 / CANDIDATES 300, APP_PASSAGES 6, APP_PASSAGE_CHARS 1700, CHUNK_PAGES 5 / OVERLAP 1, config upload limits 15 MB / 60 pages / 40 MB / 10 per hour / 300 pages, gate STATEMENT_TEXT (lines 42-46), confirm route line 434, attest route 776, sandbox env={} child process, claimcheck spec v2 effort low.
13. 12 new tables (DESIGN/S1 line 347), composite FKs; trial caps 30k/day (DESIGN 4.3); France Central (starter BRIEF Q2, DESIGN line 271).
14. Reviews T-341-review.md C1, C2, Re-check 1 and T-341-build.md Ledger design exist.
15. Idea at G0 score 60 (RANKING row 1).
16. Overclaiming: "caught = blocked or needing attestation", 18/20 "surfaced not stopped", small-set caveats are all present and correct. Structure follows the template (sections added: none missing; Q&A has 15, quiz has 10).
17. DEMO-SCRIPT still says 3 of 11 / not shown: brief's note that it does not mention T-341 is accurate.

PROBLEMS
P1 (wrong cite, BRIEF 4.5, quiz answer 7, LIMITS "Open low-priority classes" last bullet and "Fails closed" bullet): claimcheck.py lines 4877 to 4879 are only the constants RULES_TIME_LIMIT_S, RULES_TIMEOUT_REASON, RULES_CRASH_REASON. The fail-closed code is `apply_rules_guarded` (line 4926).
P2 (provenance, BRIEF 4.3): 0.738 is not in EVAL.md. It is in eval/results/retrieval_heldout.json (prf_off pooled recall at k=8, 52 scored questions). EVAL.md quotes older numbers (0.68, 0.73, 0.745). Also 0.738 is at 8 passages; the app shows 6, so the real figure is lower. LIMITS "about 0.74 ... (EVAL.md Retrieval rows)" has the same issue (EVAL says 0.745, close, but 8 vs 6 not said).
P3 (overclaim, BRIEF section 2 "Why AI is essential" and LIMITS heading "What it catches"): "refuses to export what it cannot support" is true only until an owner attests. Minor.
P4 (readability, BRIEF section 5 table): "Cost ... (I summed the 30 usd fields in the results file: about $0.0669)" is clumsy inside a table cell.

REQUIRED FIXES
F1. BRIEF 4.5 line: replace "(`claimcheck.py` lines 4877 to 4879, `apply_rules_guarded`)" with "(`claimcheck.py` `apply_rules_guarded`, line 4926; the limit is the constant at line 4877)". BRIEF quiz answer 7: replace "(`claimcheck.py` lines 4877 to 4879)" with "(`claimcheck.py` `apply_rules_guarded`, line 4926)". LIMITS: replace "(`claimcheck.py` line 4877)" with "(`claimcheck.py` `apply_rules_guarded`, line 4926)" and "lines 4877 to 4879" with "`apply_rules_guarded`, line 4926".
F2. BRIEF 4.3: replace "Recall@8 is 0.738 on the held-out labels with the shipped settings (`eval/heldout_retrieval_labels.json`, as quoted in `EVAL.md`), against a 0.8 trigger that was never met (`EVAL.md` "Retrieval" rows)." with "Recall@8 is 0.738 on the held-out labels with the shipped settings (`eval/results/retrieval_heldout.json`, prf_off, pooled), measured at 8 passages, while the draft sees 6, so real recall is lower. The 0.8 target was never met (`EVAL.md` "Retrieval diagnostic" row)." LIMITS Search bullet: "recall at 8 passages about 0.74 against a 0.8 target; the draft sees 6, so lower in the app (`eval/results/retrieval_heldout.json`; `EVAL.md` Retrieval rows)".
F3. BRIEF section 5 table Cost cell: replace with "$0.0669 (sum of the 30 `usd` fields)".
F4. (optional) BRIEF section 2: change "a checker plus code that refuses to export what it cannot support" to "a checker plus code that blocks export of anything it cannot support, unless the account owner attests it by name".

## Re-check 1
PASS. F1 (4 cites now apply_rules_guarded, line 4926; line 4926 confirmed as that def in the checkout), F2 (retrieval_heldout.json, 8 vs 6 passages in BRIEF and LIMITS), F3 (cost cell) and F4 (blocks export ... unless attested) verified in the main-wt copies.
