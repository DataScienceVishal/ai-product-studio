# T-219 results review: commit 25f00a4 (EVAL.md L2 Results final, reviews/A9-check.md)

Reviewer, 2026-11-29. Scope: `git diff 25f00a4~1 25f00a4` (EVAL.md Results section, new reviews/A9-check.md). Docs-only change. I did not re-run the test suite. The freeze gate returned [] on this tree (caller), and no code or key file changed.

## Verdict: CHANGES

One overstated verdict (A9). Every number checks out and nothing frozen changed.

## (1) Numbers against sources: all match

| Row | EVAL value | Source checked | Recount |
|---|---|---|---|
| A2 | 0.920 (196/213) | E1-score.md:13, E1.score.json A2 | 196/213 = 0.9202 |
| A3 | 0.990 (98/99), 0 optional | E1-score.md:14 | match |
| A4 | 0.816 (417/511); 94 uncited, 33 heading merges, 0.872 | E2-score.md:9,17,19; E2.score.json | 0.8160; 417/478 = 0.872 |
| A5 | 0.72 (72/100); flip 5 borderline gives 0.77 | E2.review_sheet.qa.csv rows 1-100 | 72 yes / 28 no; borderline "no" rows 11, 41, 56, 57, 88 are tagged borderline in notes; 77/100 |
| A6a | 40/40, 10/10 per type; false flags 58/131 = 0.443; 70 model + 32 rule flags over 178 | E4.score.json, E4-score.md:12,13,28 | match |
| A6c | 28 found in the 100 cited rows; contradicted rows 4, 31, 98, 100; 0 in the 20 gap rows | qa CSV | 28 rows with `unsupported_or_contradicted_found=yes`, all 28 are exactly the not-supported rows; 20 gap rows all `no`; notes on 4, 31, 98, 100 describe contradictions of the cited passage |
| A7 | 1.000 (40/40) | E2-score.md:10 | match |
| A8 | 0.633 (19/30); 11 missing ids; human checklist 29 rows, blank | E3.score.json, E3-score.md:12 | ids match `missing`; CSV has 29 data rows, 0 judgements, 0 notes |
| A9 | 186.8 s; extract 30.8 s; drafts 23-38 s; pack S04 | R2.jsonl | 6 rows, all S04: 30.79 + 30.55 + 38.42 + 31.66 + 23.15 + 32.23 = 186.80 s. Also 20.8% of 900 s and 11.9 min headroom (A9-check.md) are correct |

Also checked: the qa CSV has the same 120 claim_ids, claims and passages as `E2.review_sheet.csv`, in the same order. Only the judgement columns are filled.

## (2) Frozen content: unchanged

The diff touches only the Results intro paragraph, the A5, A6c, A8 and A9 rows, and the closing "What failed" paragraph. No Run configuration row, Threat note, Known limit, Amendment or SPEC text changed.

## (3) Verdicts and honesty

### Critical

**C1. A9 is marked "PASS with caveat". It should be PENDING.** File: `EVAL.md`, Results table, A9 row; `reviews/A9-check.md`, line 3.
- SPEC section 6 A9 is "under 15 minutes of **user time**", measured by **stopwatch**. Nothing measured user time. The 186.8 s is sequential model time for one 5-question pack. It leaves out the checklist confirmation, the review of flagged claims and the export, which are the parts that make up user time.
- A9-check.md contradicts itself. The header says "PASS with caveat" but the conclusion says "A9 as defined: PENDING ... Do not claim A9 PASS without it." The EVAL row then took the header, not the conclusion.
- The claim check flags 44% of genuine claims (false-flag rate 0.443), and every E2 draft carries at least one flag (E2-score.md:28). So review time is the part most likely to break 15 minutes. "PASS" in the Result column is the overstatement a reader will carry away.
- **Fix:** set the Result to `PENDING (stopwatch not run); machine part 186.8 s on one 5-question pack, 20.8% of the 900 s budget`. Change A9-check.md line 3 to match.

### Suggestions (not blocking)

**S1. Add a short note on what A6c counted as "exports".** SPEC A6c counts unsupported claims "in the exported drafts". The pre-registered sampler draws from the E2 drafts (`eval/sample.py`), not from drafts that passed the A6b gate. Every E2 draft has at least one flagged claim, so none would export unedited.
- My approximate span match of the 28 qa-unsupported rows against the app's checker verdicts in `E2.jsonl`: about 21 were flagged unsupported or contradicted (so the gate blocks them), about 5 were marked **supported** by the checker (real escapes), and 2 were unchecked or unmatched.
- The FAIL stands under the pre-registered rule, and the escapes alone fail the 0 bar. One sentence saying this would tell the reader that the escapes are the real risk to the headline, and that the other 23 are mostly drafter quality.

**S2. The header Status line is stale.** It still says "Scored run L2 complete 2026-11-29 (results draft below)" while the Results section now says FINAL. If that line is outside the frozen set, update it with a dated note.

**S3. A8 row wording.** "The human half can only remove passes" is right under the pre-registered rule (a marker must be present). Citing E3-score.md:24 for the honest-refusal-in-prose pattern would show the reader that this was considered, not overlooked.

### What is honest and correct

- A5 and A6c are labelled qa-judged, with the owner spot-check of 20 rows pending (Q-21 option A), on the row and in the intro.
- The A5 robustness check (0.77 still fails) is correct.
- The demo-gate conclusion is correct: A6c fails, so the demo is not shown until T-229.
- The caveats cover a model checking a model, the A6a miss rate never meaning "zero risk", the 0.443 false-flag rate, and synthetic packs for A1-A3 (amendment T-194).
- A8's blank human half is stated.

## Round 2 (commit 0331f08): PASS

Checked `git diff 25f00a4 0331f08`. Only the Status line, the A6c and A9 rows, A9-check.md line 3 and this review file changed. No Run configuration row, Amendment, Threat note or Known limit was touched, and the freeze gate returns [] (caller).
- C1 is fixed. A9 is **PENDING (stopwatch not run)** in EVAL.md and in A9-check.md line 3, with the machine part (186.8 s, 20.8% of 900 s) given as context only. The "Honest verdict" section of A9-check.md ("A9 as defined: PENDING") now agrees with the header.
- S1 is done. The A6c row says the rows come from raw E2 drafts, that about 21 of the 28 were flagged by the checker and that about 5 are escapes. It is worded as approximate and the FAIL stands.
- S2 is done. The Status line reads "final for L2, owner spot-check of 20 A5/A6c rows pending".
- S3 (cite E3-score.md:24 in A8) was not taken up. It is optional and does not block.

Every number is unchanged from round 1, which I verified against the sources. Verdict: **PASS**.
