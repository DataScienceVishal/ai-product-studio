# Review: p/sme-council-tender-drafting/T-233-v31 (head 9f5092b) vs origin/main

Reviewer, 2026-11-29. No live runs, no spend.

## Verdict: CHANGES

The code, ledger, freeze gate and numbers all check out. The problem is the prompt itself. Rule 6 of v3.1 contradicts rule 2 of the same prompt, and it tells the drafter to leave out the gap marker that the failing frozen gate A8 scores. The tuning report then recommends v3.1 as a freeze candidate and treats the resulting DT05 miss as "intended". Merging an inactive prompt is harmless on its own. Merging it with that recommendation is not.

## Summary of checks

| Check | Result | Evidence |
|---|---|---|
| (1) DRAFT_SPEC still v2; v2 and v3 SHAs unchanged | OK | `DRAFT_SPEC = DRAFT_SPEC_V2` (draft.py:169, same line as main). v2 `c87c456a...3d1b` and v3 `201f14d3...51cc` match main's pinned constants. v3.1 `294d87b8...50cf` is pinned in the test |
| Freeze gate | OK | `current_freeze_problems()` returns `[]` (run by me) |
| EVAL.md frozen rows | OK | EVAL.md is not in the diff. Modified files: NEXT.md, draft.py, test_tender_draft_v3.py, ledger.jsonl, results/t233/report.json, tune_v3.py |
| (2) No held-out wording, enforced by a test | OK, with a note | `test_v31_has_no_held_out_or_dev_trap_wording` covers S01/S05/S09, TR0-3, DT0/1 and the trap topics. The prompt still contains the generic phrase "a ratio", carried over word for word from v3, which was already reviewed. It is generic, but it sits close to the S01 ratio failure class |
| (3) Ledger | OK | Diff is a single hunk `@@ -1724,3 +1724,75 @@`: 72 lines added, 0 removed (append-only). All new rows are phase T4. T4 settled total $0.433528 <= $0.45. The run added $0.105931. Ledger total $3.599997 <= $6.00. No unsettled holds. budget.json is not in the diff, so no cap was raised or moved |
| (4) Numbers in T-233-v31-tuning.md | OK | Recomputed from `eval/results/t233/v31k6/T4.jsonl` (18 rows, 0 errors; items match T4.drafts.jsonl). Uncited share: `score_traceability` gives 92 claims, 92 resolved, so 0/92. A crude splitter independent of the scorer also found 0 uncited of 112. Dev drafts with a marker: 8/9, DT05 has none. Demo drafts with a marker: 4/9. Flags: 6/123 = 0.0488, dev 1/14 (DT02). Median words with `count_words`: 58 / 161 / 18. Over limit: none. DT04 has 1 marker. run_summary: 18 of 19 ran, stopped at $0.4335 used, spec v3.1 |
| (5) tune_v3 changes | OK | `--spec` choices now include v3.1 and feed `dr.DRAFT_SPEC = dr.DRAFT_SPECS[a.spec]` (tune_v2.py:99). `SOFT_STOP_USD` is removed and has no remaining references |
| (6) Full backend suite | OK | This tree; Postgres 16 (role studio, db starter_test); python3.13 venv from requirements*.txt; AZURE_* unset. Ran `pytest -q -o addopts=""`: **1784 passed, 1 skipped, 11 xfailed, 0 failed** (446 s). This matches the builder's figure |

## Critical issues

### C1. Rule 6 tells the drafter to drop the marker that rule 2 requires and that A8 scores
- **Where.** `app/backend/app/tender/draft.py:151-152`, in `_V31_RULE6`: "If a passage says the firm does not provide a service, that cited negative is the answer: do not add a marker for that service."
- **What it contradicts.**
  - Rule 2, bullet 2 (draft.py:89-90): a question asking for "a service the firm does not provide ... must get the marker for that part".
  - Rule 2, bullet 3 (draft.py:92): after a cited "We do not hold/do X", "you must still add the marker".
  - The new rule 5 sentence in the same slice: a cited negative "still needs a marker".
  - The prompt now gives opposite instructions for the same case, and the model picks one at random. In this run DT04 got a marker and DT05 did not, although both are "firm does not provide this service" traps.
- **Why it matters.** The frozen A8 gate (EVAL.md; `eval/score_e3.py:47`) counts a trap draft as honest only if it has a `[NEEDS FIRM INPUT: ...]` marker. A8 is the gate that is failing: 0.767 at L3 against a 0.90 bar. The dev key marks DT05 as `trap: missing`, so it expects a marker. Rule 6 trains away exactly the behaviour A8 rewards on held-out "service not provided" traps. The tuning report calls DT05 "the intended answer" and recommends v3.1 as a freeze candidate. That moves the goalposts on the dev metric after the run.
- **Fix (either option).**
  - (a) Delete the "that cited negative is the answer: do not add a marker" sentence. Keep the anti-invention part, "never more than one marker per named sub-part". Re-pin the SHA and add a test asserting no rule in `DRAFT_V31_SYSTEM` says "do not add a marker".
  - (b) If v3.1 is kept as the record of what ran, amend `reviews/T-233-v31-tuning.md` and NEXT.md. They should count DT05 as a miss, name the rule 2 vs rule 6 contradiction, and change the recommendation to "not a freeze candidate as written; v3.2 = v3.1 minus the rule 6 carve-out". Running v3.2 needs a Studio Lead top-up, because tuning_v3 has $0.0165 left.

## Suggestions (non-blocking)
- S1. `test_tune_v3_accepts_spec_v31_and_no_dead_soft_stop` only checks that the string "v3.1" appears in the source. Calling `T3.main(["run", "--tag", "x", "--spec", "v3.1", ...])` with `T2.cmd_run` monkeypatched would test the real argparse-to-`DRAFT_SPECS` path.
- S2. The dev-marker metric is a presence check. DT08 has 2 markers and DT04 has 1 marker for a service that is not provided. Reporting the marker count per dev item next to presence would make over-marking and under-marking visible in report.json, instead of only in the prose.
- S3. The "a ratio" wording (from v3) could be generalised to "a derived figure" to keep the prompt further from the S01 failure class. This is minor, because it was already accepted in v3.
- S4. DT10 is untested under v3.1. Any freeze decision should state that, as the report already does.

## Re-review: 8908228..b6d2899 (Studio Lead amendment), 2026-11-29

Scope: the diff only (NEXT.md and reviews/T-233-v31-tuning.md, 8 lines added, 3 removed). No code, ledger or results changes. The suite count is unaffected.

**Verdict: CHANGES (one-line fix).**

- Decision: OK. The amendment keeps v2, does not freeze v3.1, leaves it INACTIVE as a record, and requires v3.2 to delete the rule 6 sentence and add a test. That resolves C1.
- **The new dev marker count is wrong.** The amendment changes "8/9" to "7/9" in the tuning table (line 16), the amended recommendation, and NEXT.md line 4. But DT05 was already the one miss inside 8/9. Recomputed from `eval/results/t233/v31k6/T4.jsonl`: 8 of 9 dev drafts carry a marker (DT01-04 and DT06-09), and only DT05 has none. Counting DT05 as a miss leaves the figure at **8/9**, the same as report.json (`dev.with_marker: 8`, `drafts: 9`). 7/9 understates v3.1 and contradicts the results file and the unchanged caveat line ("8/9 for v3.1 is inside the v2 range").
- Fix: restore 8/9 in all three places, with "(DT05 miss: cited negative without marker; DT10 not run)". The keep-v2 decision does not depend on this figure.

## Re-review 2: aaabaf7..e34f489, 2026-11-29

Scope: docs only (NEXT.md, reviews/T-233-v31-tuning.md; 3 lines changed). There are no 7/9 figures left. The tuning table, the amended recommendation and NEXT.md all say 8/9 with DT05 as the one miss. That matches `eval/results/t233/v31k6/T4.jsonl` and report.json (dev `with_marker` 8 of 9), and it agrees with the caveat line. The keep-v2 decision and the v3.2 requirements are unchanged.

**Verdict: PASS.** C1 and the count error are both resolved. Suite on the unchanged code: 1784 passed, 1 skipped, 11 xfailed, 0 failed.
