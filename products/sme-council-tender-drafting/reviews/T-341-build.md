# T-341 build: full-draft eval driver and Q-24 ledger

Branch `p/sme-council-tender-drafting/T-341` (from origin/main c3932595). No live call was made and nothing was spent. The blind set
(`eval/t341/sealed_set.json`) was never opened.

## What changed
- `eval/t341_live.py`: CLI `run [--dry] / preflight / report`, same shape as t340_live. Items are whole drafts
  `{id, label planted|honest, passages {n: text}, draft, planted_sentence}`.
- `eval/ledger.py`: approval `Q-24` (answer A), `eval/budget_q24.json`.
- `app/backend/tests/test_eval_t341_live.py` (45 tests), `eval/t341/fixture_dry.json` (3 invented drafts).

## Driver design
- One model call per draft through the production form of `claimcheck.check_draft` (T-351): passages cut by `keep_lines` at
  `Limits().passage_chars`, flattened with `flat_passage` for the model and rules, `check_payload`, `llm.run_task` with spec v2 only
  (no double-cap retry), `apply_rules(..., kept=)`, `blocking`. NOTE: t340_live used the older flat form (whitespace-collapsed
  passages, no `kept`); this driver follows production now, so tables keep their rows for the trend parser. `apply_rules` is called
  directly (not the forked `apply_rules_guarded`); same result unless the rules time out.
- Retry: at most one retry on a failed or truncated call, each attempt through its own ledger hold (the failed call is charged what the
  provider reports). Two failures: row final, `blocked=False`, `error_type=failed`, listed in the report; counts as not caught
  (planted) and not blocked (honest). A rerun never makes a third attempt. Two drafts in a row failing twice stops the run (exit 9).
- Overlap (`overlap_ok`): locate the planted sentence and the claim span in the draft (exact match, else on the lowercased
  alphanumeric normal form mapped back to draft offsets, so spacing, punctuation, quote style and `[E-n]` brackets do not matter). All
  occurrences are located; overlap = any range of the span shares at least one character with any range of the planted sentence
  (adjacent ranges do not overlap). If the span cannot be located (model re-worded it), fall back to normalised containment either way
  (span at least 12 normalised characters). Empty span or sentence: no overlap. `load_items` refuses a planted item whose sentence is
  not found in the draft, so a bad label cannot waste a call.
- Blocking claim = not (supported, or opinion decided by a rule): the predicate inside `claimcheck.blocking`, per claim.
- Pass rule: caught >= 14 of 20 and false blocks <= 3 of 10; for other counts `caught needed = floor(14*P/20)`, `allowed = ceil(3*H/10)`,
  integer arithmetic. A report with drafts not run says INCOMPLETE, never PASS. `report --dry` says "not a result".
- Diagnostics per draft: outcome, each blocking claim's `by` (model or rule), verdict and reason; lists of planted drafts blocked only
  elsewhere, caught by a rule only, failed drafts, retried drafts; tokens and USD. Results: `eval/results/t341/v2.jsonl`.

## Ledger design (Q-24)
Choice: reuse `ledger_q23.jsonl` with a new group, not a second ledger file. Reason: the $0.50 is one pot. With one file, Q-23's settled
spend and the new run's spend are summed by the same `Ledger.reserve`, which checks the TOTAL cap ($0.50) over every row of the file
under one file lock. A second file would need a cross-check that reads the other file; that check could be dropped or go stale. Here
it cannot: no hold, from either config, can take the file past $0.50.
- `APPROVALS["Q-24"]`: answer A, total 0.50, groups `sealed_t340` 0.136 (closed) and `sealed_t341` 0.364, ledger `ledger_q23.jsonl`.
  Q-23 settled $0.135676 (240 rows, 120 settled holds, no open hold), rounded up to $0.136, so sealed_t341 = 0.50 - 0.136 = $0.364
  (total room is $0.364324; the $0.000324 gap is the rounding, on the safe side). The two caps must add up to the total (existing check).
- Pinned in code like Q-19/Q-23: an edited budget file cannot change caps, close state, groups, model or total (tests).
- `load_budget_config` already refuses unless `state/QUESTIONS.md` has `## Q-24 (status: answered A ...`; it does today.
- `sealed_t340` stays closed under both configs; the Q-23 config does not know phase T11 (BudgetConfigError).
- `t341_live.open_ledger()` additionally asserts Q-24, total 0.50 and group `sealed_t341`.
- `Ledger.__init__` still pins the file to the committed `eval/ledger_q23.jsonl` (name and path).

## Money
Preflight on the synthetic fixture (3 drafts, about 1,350 input tokens each): expected $0.0043 per draft (2,000 output tokens), worst
$0.0147 (hold at the doubled output cap). For 30 drafts: expected about $0.13 to $0.20 (larger real drafts), fits $0.364.
Worst case for 30 drafts is about $0.44, ABOVE $0.364, so `preflight` will refuse to start unless the lead passes
`--accept-worst-case`; the per-call holds under the lock remain the guard and no call can pass the cap. If many calls truncated the cap
could stop the run part-way (exit 8); a rerun resumes.

## Test output
- `tests/test_eval_t341_live.py`: 45 passed (overlap edge cases, scoring, pass-rule scaling, report, Q-24 config pinning and refusal,
  cap across both groups, total cap binding past the sub-cap, closed sealed_t340, preflight arithmetic, dry run, scripted live path,
  retry, double failure, exit 8 and 9).
- With t340, ledger Q-23, eval and score_attest tests: 372 passed in 33 s. The lead runs the full suite.
- `python -m eval.t341_live run --dry` and `preflight` on the fixture ran as expected (dry rows all blocked: no claims, rules only).

## For the reviewer
- Q-24 sub-cap figures (0.136 / 0.364) and that sharing the Q-23 ledger file is acceptable.
- Production-form passages (`keep_lines` plus `kept`) differ from t340's; deliberate.
- Overlap fallback leniency: any located occurrence of a repeated short span counts.
- Worst-case preflight needs `--accept-worst-case` for 30 drafts.


## Round 2 (review CHANGES: C1, C2, S1, S2, S6)
- C1: `overlap_ok` now places a claim at the ONE occurrence apply_rules judges (`judged_range`: first occurrence whose own sentence carries a
  marker, else the first; uses `claimcheck.sentence_spans`, `_occurrences`, `_cite.cited_ids` imported, not copied). The paraphrase
  fallback is dropped (dead for real claims, as the reviewer showed). A span not found exactly is located by normalised form and judged
  the same way. `load_items` now refuses a planted sentence that occurs other than exactly once. New diagnostic `wide_span_catches`
  (a catch only by spans reaching outside the planted sentence, e.g. a whole-draft span). Tests: "ISO 9001", "We", "We hold ISO 9001",
  "[E-2]" repeated cases (not counted when pinned to an honest sentence, counted when the plant is the first marked occurrence), whole-draft span.
- C2: the retry loop wraps only the model call (`call_model`); a `_CountingBudget` counts placed holds. A `failed` row is written only if a
  hold was placed for the failed call. An error with no hold (disabled provider, local bug, `prepare` error) stops the run, exit 10, no row;
  a rerun retries it. Rules run ONCE after the loop; a rules exception stops with exit 10 and no row, no second paid call (the paid call
  stays in the ledger; a rerun pays again, noted).
- S1: every row has `items_sha256`; a results file written for a different items file is refused (exit 11); report prints the sha.
- S2: failed attempts' tokens (`TaskFailed.task_tokens` / AIUnavailable tokens) are added to the row's tokens and `failed_attempt_tokens`.
- S6: the driver now uses `claimcheck.apply_rules_guarded`, the function check_draft uses (fails closed on a rules crash or timeout). S5 also done
  (`call_model` asserts the spec is the app's active one). Dry rows now show attempts 0 (no call).
- Tests: test_eval_t341_live.py 53 passed; with ledger Q-23, t340 and tender_eval files 335 passed. No live call.
