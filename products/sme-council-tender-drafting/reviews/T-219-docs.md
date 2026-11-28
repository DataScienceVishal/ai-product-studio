# Review: p/sme-council-tender-drafting/T-219-docs

Reviewer, 2026-11-28. Diff `main...p/sme-council-tender-drafting/T-219-docs` (commit 5210973, docs only: DESIGN.md 4.4 note, EVAL.md "Ledger rules" row). Tests not run by instruction (a live eval run is in progress); this is a docs-against-code check.

**Verdict: CHANGES** (two small doc fixes, no code involved).

## Summary

| Check | Result | Evidence |
|---|---|---|
| (1) DESIGN 4.4 note matches the code | Yes, for the edited line | `app/tender/claimcheck.py:46-55` CLAIMCHECK_SPEC effort `"low"`, cap `CHECK_CAP`; `app/tender/draft.py:39` `CHECK_CAP = 6000`; `app/tender/llm.py:215` retry only when `allow_double_cap`; only `eval/run.py:218` (extract) and `eval/run.py:290` (default_claimcheck) pass `allow_double_cap=True` |
| (2) Retry cost figure | Wrong as an upper bound | see C1 |
| (2) Retry paid by its own hold | Yes | `llm.py:206` `budget.hold(...)` runs on every loop iteration, so the doubled call gets a fresh hold; `ledger.py:192-210` `reserve` checks the group (scored) and total caps for that hold |
| (3) Budget stop vs run_phase | Consistent | `eval/run.py:384-386` `except BudgetExceeded: stopped = str(e); break`; the item in flight is not written, results so far stay, `stopped` is in the returned dict; `run.py:571` prints it |
| (3) No contradiction with other EVAL rows | None found in EVAL.md | "Scored run" row's resume rule covers infrastructure failures only; a budget stop is a different case |

## Critical issues

**C1. EVAL.md line 29, "at most $0.024 more per check" understates the retry.**
$0.024 = 12,000 output tokens x $2.00/M (budget.json), which is right for the output part only. The retry is a whole second call: it re-sends the system prompt, the draft and the cited passages. Its hold (`ledger.py:233-238` `worst_usd`) is `12,000 x $2.00/M + (estimate - 12,000) x $0.25/M`, where the estimate counts input as bytes (`app/ai.py:173-176`). DESIGN 8.x puts a check call at about 4.5k input tokens, so real cost is about $0.025 and the hold about $0.028-0.029. An "at most" figure in a budget rule must be an upper bound.
Fix: "at most $0.024 of output plus the retry's input (about $0.03 held per retry)", or drop "at most" and state the hold formula.

**C2. DESIGN.md line 362 (risk table) now contradicts the edited 4.4 note.**
It says "an incomplete answer gets one retry at twice the cap" with no qualifier, while 4.4 (and `llm.py:181`, R3) say the app fails a truncated answer and only the eval harness retries. Fix: "the eval harness retries an incomplete answer once at twice the cap; in the app it fails (R3)".

## Suggestions

- **S1.** DESIGN.md lines 288 and 292 (cost section) still assume the claim check at medium effort ("3.0k out expected at medium effort", "reasons at medium effort"). Since T-224 it is low; either relabel as the pre-T-224 estimate or update when T1 calibration rewrites 8.3.
- **S2.** The budget-stop rule says "if a hold would pass the scored cap". `reserve` also refuses on the total cap ($6.00), and `preflight_scored` raises BudgetExceeded before a later scored phase starts. Say "scored cap or total cap", and state what happens to the scored phases after a stopped one (not run, all items fail?).
- **S3.** "Every item not reached counts as a fail" is a report rule; `eval/score.py` computes bars over the results present (`score_word_limits`, `score_gaps`, `score_seeded_claims` use the found rows as denominators). Before the scored report is written, either make the scorer take the planned item count as denominator or have the report writer apply it by hand and say so. Track as a follow-up.
- **S4.** "The $2.54 assumes no retry" also holds for the schema-repair retry (`llm.py:226-233`), which is a second full call at the normal cap. Worth one word: "assumes no truncation or repair retry".
- **S5.** A budget stop mid-item (e.g. the doubled claim check of a draft item) leaves money spent on that item with no result row. That is consistent with "not reached counts as a fail", but the report should list such items as "started, not finished" so spend per item reconciles with the ledger.

## Re-review: commit 9bd2c23 (2026-11-28)

**Verdict: PASS.** Only commit 9bd2c23 was checked. Tests not run, as instructed.

- **C1 fixed.** EVAL.md line 29 now says the retry re-sends the prompt, draft and cited passages: hold about $0.029, real cost about $0.025. Both figures match my earlier working: 12,000 x $2.00/M plus the input share at $0.25/M (input counted in bytes for the hold, per `ledger.py:233-238` and `app/ai.py:173-176`).
- **C2 fixed.** DESIGN.md line 362 now says the app fails a truncated answer as `ai_truncated` (matches `llm.py:219`) and only the eval harness retries once at twice the cap. That agrees with the 4.4 note.
- **S1 done.** DESIGN.md lines 288 and 292 now say the sizing was done at medium effort, before T-224.
- **S3 done.** The budget-stop note now says score.py does not add the unreached items yet and the report adds them by hand from the phase plan.
- **Still open, not blocking:** S2 (the stop can also come from the total cap or the scored preflight), S4 (the repair retry is also outside the $2.54) and S5 (an item stopped mid-way has spend but no result row).
