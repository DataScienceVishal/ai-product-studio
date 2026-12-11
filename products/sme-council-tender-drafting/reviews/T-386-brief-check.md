# T-386 brief check (reviewer, independent gate)

Brief: `products/sme-council-tender-drafting/BRIEF.md` (branch `p/sme-council-tender-drafting/T-386`, base commit `921b55ba`). Standard: `playbooks/comprehension-brief.md`. Maker self-check: `reviews/T-386-brief-selfcheck.md` (not relied on).

**Verdict: PASS** (after three small factual fixes made directly in BRIEF.md, listed below).

## Structure
All 8 template sections are present, in order: 1 One-picture overview (labelled ASCII diagram plus the sample-data diagram), 2 60-second story, 3 One small example (input/output table), 4 How each part works (4.1 to 4.9, code paths, ADR links, failure modes), 5 Buyer Q&A (exactly 15, covering price, security, accuracy, wrong AI, setup time, integrations, UK GDPR and DPDP, support), 6 Demo map, 7 Limits and roadmap, 8 Self-check quiz (10 questions, answers at the bottom). `app/BRIEF.md` is a pointer linking `../BRIEF.md`, which resolves.

## Spot-checked claims (24 checked, 21 correct as written, 3 fixed)

| # | Claim in brief | Checked against | Result |
|---|---|---|---|
| 1 | 34 of 45 drafts had at least one flagged sentence (Q13) | `gtm/SALES-SHEET.md:34`; `EVAL.md:133` item 3 | Correct |
| 2 | 40 of 40 planted wrong facts (Q1, L4) | `EVAL.md:98` (A6a 40/40, L4) | Correct |
| 3 | 15 of 130 L4 false-flag (0.115) | `EVAL.md:98` | Correct |
| 4 | Competitor 99 GBP a month "quoted in the sales sheet" (Q5) | `SPEC.md:5,108,126` say £99; `gtm/SALES-SHEET.md` "Honest comparison" says "published by the vendor (not repeated here)" | **Fixed**: price is right, attribution to the sales sheet was wrong; cite changed to SPEC lines 5, 108, 126 |
| 5 | Sample: 32 evidence files, 12 requirements, 5 drafts, tests assert them | `app/backend/tests/test_tender_demo_seed.py:43,62,94,96`; `ls app/backend/app/tender/sample/evidence` = 32 | Correct |
| 6 | 3 `checked_ok`, 2 `blocked` | Counted `recorded_s04.json`: 4.1, 4.2(b), 4.4(a) checked_ok; 4.2(a), 4.3 blocked | Correct |
| 7 | Four questions left undrafted | `recorded_s04.json`: 4.4(b), 4.5, 4.6, 4.8 are questions with 0 drafts | Correct |
| 8 | Draft model label "scripted-demo (offline, not a live AI run)" | `recorded_s04.json` all 5 drafts | Correct |
| 9 | `state/DECISIONS.md` line 1267 cite (18/20, 0/10, $0.0669) | line 1267 = run 2466 T-341 PASS entry with those numbers | Correct |
| 10 | `state/QUESTIONS.md` line 204 cite (Q-25 answered A 2026-12-11) | line 204 = Q-25 header "answered A 2026-12-11T08:29:48Z" | Correct |
| 11 | T-341: 18 planted blocked, D08 and D12 not, 10 honest not blocked, 1 attempt each | Counted `eval/results/t341/v2.jsonl` (30 rows) | Correct |
| 12 | Cost $0.0669 = sum of 30 `usd` | Sum = 0.066852 | Correct |
| 13 | Sealed sha `b141f9b2...` in every row | All 30 rows `items_sha256` start `b141f9b2` | Correct |
| 14 | Label check 28 OK, 2 fixed, 0 dropped | `eval/t341/LABEL_CHECK.md:37` | Correct |
| 15 | Config lines 42 to 52: 15 MB, 60 pages, 40 MB, 10 uploads/h, 300 pages/day | `app/backend/app/config.py:42-52` | Correct |
| 16 | `billing_enabled = False` | `config.py:132` | Correct |
| 17 | `RULES_TIME_LIMIT_S = 10.0` | `claimcheck.py:5024` | Correct |
| 18 | Top 8, max 3 per doc, 300 candidates; draft sees 6 passages of 1,700 chars | `evidence.py:13`; `draft.py:36-37` | Correct |
| 19 | Recall@8 0.738, PRF off | `eval/results/retrieval_heldout.json:10`; `EVAL.md:17` | Correct |
| 20 | A8 18 of 30, bar 90% | `EVAL.md:102` | Correct |
| 21 | Machine time 186.8 s, 5-question pack | `reviews/A9-check.md:3,9` | Correct |
| 22 | DOD summary PASS 10, PARTIAL 11, GAP 3, N-A 2; G4 not passed | `DOD.md` summary paragraph | Correct |
| 23 | 12 new tables with composite tenant FKs | `DESIGN.md:250,347` | Correct |
| 24 | Attest note at least 12 characters | `routes/tender.py:636-647`; `gtm/DEMO-SCRIPT.md:31` | Correct |
| 25 | Button "Try with sample data", `SAMPLE_BANNER`, `SAMPLE_BUYER` "Fictional council (sample data)" | `tender.tsx:60,573`; `routes/tender.py:36,49` | Correct |
| 26 | "a 4-thread race test left exactly one pack" (4.8) | `reviews/T-381-review.md:30` (4 threads was a temporary, uncommitted probe); committed `test_two_parallel_loads_make_one_pack` uses `range(2)` | **Fixed**: now states both |
| 27 | T-382 "still `doing`" (intro, section 7 table, quiz answer 10) | `state/BOARD.md:266` on this branch and on main: `[todo]` (commit `2f9fa280` checkpointed with 1 red test and released the claim) | **Fixed**: now "todo, checkpointed, claim released, not merged" |

## Fixes made in BRIEF.md
1. Q5: competitor price attribution corrected (SPEC.md, not the sales sheet; sales sheet deliberately omits it).
2. Section 4.8 Safety: race test corrected (reviewer probe 4 threads, uncommitted; committed test 2 threads).
3. T-382 board state corrected from `doing` to `todo` in the intro paragraph, section 7 table and quiz answer 10.

## Suggestions (non-blocking)
- Define BM25, Responses API and composite foreign keys in one plain line each (maker already flagged this).
- `gtm/DEMO-SCRIPT.md` still treats Q-25 as open and cites `app/BRIEF.md`; update it in a follow-up (the pointer keeps the link working).
- Line-number cites into `state/DECISIONS.md` and `state/QUESTIONS.md` are correct today but fragile; prefer the entry timestamp or Q id.
