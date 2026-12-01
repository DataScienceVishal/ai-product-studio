# Review: p/sme-council-tender-drafting/T-262-part3 (commit 15289c21)

Reviewer, 2026-12-01. Scope: `eval/run_m3.py`, `eval/budget.json`, `eval/ledger.py`, `app/backend/tests/test_tender_run_m3.py`, constant updates in `test_tender_eval.py`, `test_tender_l3.py`, `test_tender_draft_v3.py`. Sealed probe set opened only to check format (36 rows, keys `id, draft, passage_ids, expected, seeded, category, rationale`; 18 block / 18 export; 6 categories x 6). No app code changed (`git diff main...HEAD --stat -- app/backend/app` is empty).

## Verdict: CHANGES

The spend is safe: the run cannot pass the sealed_m3 cap or the $6 total, and it never writes app `ai_usage` or `ai_cache`. Two problems could still waste the one paid shot at the sealed set. The budget is sized so the v3 half of the run is likely to stop part-way. And a provider failure can use up the cap on worst-case charges without recording a single result. Both fixes are small.

## Evidence

- `pytest tests/test_tender_run_m3.py tests/test_tender_eval.py tests/test_tender_l3.py tests/test_tender_draft_v3.py`: 134 passed, 0 failed. The worktree was clean afterwards, so the tests wrote nothing into `eval/results`.
- `eval.run.current_freeze_problems()` returns `[]`. `CLAIMCHECK_SPEC.prompt_version == "v2"`. `CLAIMCHECK_SPECS["v2"] is CLAIMCHECK_SPEC`. The v3 spec is only passed in.
- Ledger now: total spent $4.5247 of $6.00. recording_l3 has spent $0.2046 against its new $1.25 cap. sealed_m3 has spent $0. The group caps add up to 6.00.
- Preflight on the real 36 probes x 2 specs: 72 model calls (each probe needs the model). It prices the run at $0.1938 with 1,000 output tokens a call, $0.2298 with 1,250 and $0.2658 with 1,500.
- Past claimcheck calls in `eval/ledger.jsonl` average 1,194 to 1,444 output tokens in T3 to T7. T7 made 69 calls for $0.1955, about $0.0028 a call. Every earlier phase except L3E3 averaged more than 1,000 output tokens.

## Checks requested

1. **Does the run mirror the app path?** Mostly yes. `check_with_spec` (run_m3.py:83-95) repeats `claimcheck.check_draft` (claimcheck.py:2007-2015) line for line: cited/outside/available, `needs_model`, `check_payload`, `run_task`, `apply_rules`. `blocking` is the app's function. `probe_passages` collapses whitespace and cuts to `Limits().passage_chars`, as `live_passages` does. There is one deviation, suggestion S1 below: `allow_double_cap=True` on line 94, which the app never passes.
2. **Spend.** Every call takes a ledger hold (`Ledger.reserve`), and the hold is checked against both the group cap and the total under a file lock. `BudgetExceeded` stops the run (run_m3.py:208-210), and `ModelMismatch` is re-raised. Setting `provider.cacheable = False` plus `_NoCache` means nothing touches `ai_cache` or `ai_usage`. The preflight design is acceptable as a start-up sanity check, since the hard guarantee comes from the per-call hold. But calling it the "worst case" is wrong, and the 1,000-token default sits below the observed mean (C1).
3. **Frozen config.** Unchanged (see Evidence). T8 is outside `R.PHASES` and `R.LIVE_PHASES`, and the test checks this.
4. **Error rows and metrics.** Error rows have `blocked=None`. They are left out of both rates, listed under `errors`, and retried on the next run. Their spend is still counted in `usd`. That is correct. The catch rate, false-block rate, per-category counts, misses and false-block cases are all computed. Some gaps are listed in S2 to S4.
5. **Tests.** They test real behaviour: dry mode costs $0 and writes to `dry/`, T8 ledger rows only, cache never used, resume skips finished probes, preflight refuses, the run stops mid-way at the cap, budget totals, and freeze `[]`. One test's name overstates what it checks (S5).

## Critical issues

### C1. The v3 half of the run will probably not finish within the $0.20 group (run_m3.py:38 and 189-220)

- The preflight prices each call at 1,000 output tokens. The claimcheck history above averages 1,200 to 1,450, and v3 explicitly asks the model for more claims (every opinion and every sentence). At $0.0028 a call, 72 calls cost about $0.20, which is the whole cap.
- The mid-run guard also refuses a call once less than one per-call hold is left. That hold is about $0.018: input estimate plus the doubled 12,000-token output cap, all priced as output. So the spend you can actually use is about $0.18, or roughly 60 to 65 calls.
- The specs run one after the other (`for sp in specs:` on line 189), so all of v2 runs first and the shortfall falls entirely on v3. The `M3-xx` ids are ordered, so v3 would stop inside the last categories. Its rates would then be neither complete nor comparable with v2's. Re-running after raising the cap is possible, but needs another budget decision.
- **Fix, both cheap:**
  - (a) Interleave: loop over probes on the outside and specs on the inside, so a stop leaves matched v2/v3 pairs.
  - (b) Raise `PREFLIGHT_OUT_TOKENS` to at least 1,500, the observed mean plus a margin, and ask the Studio Lead to size sealed_m3 for that. That is about $0.27 plus one hold, so about $0.29. Take it from recording_l3, which has $1.05 unspent; the total stays $6.00.
  - Also fix the comment on lines 34-37: it calls the preflight a "worst case", but it is an expected-cost check.

### C2. A provider outage can use up the cap with no results (run_m3.py:213-215)

- Any exception other than `BudgetExceeded` or `ModelMismatch` writes an error row, and the loop carries on to the next probe.
- A call that fails and reports 0 tokens (an auth or deployment error, a 5xx, a timeout) is settled with `charged_worst` by `LedgerBudget.settle`. That charges about $0.018 a call.
- So about 10 failures in a row, for example from a wrong deployment name, would put about $0.18 of phantom spend on sealed_m3. The run would then stop with no data, and the cap could not be recovered without a new budget decision.
- **Fix:** stop the run, with its own exit code, after 2 errors in a row, or after the first error that reported 0 tokens. Optionally make one canary call before the loop. Add a test using a provider that raises `AIUnavailable` with 0 tokens: the run stops after N calls and sealed_m3 spend is at most N x hold.

## Suggestions

- **S1. Double-cap retry differs from the app (run_m3.py:94).** The app never passes `allow_double_cap`: a truncated check fails there with `ai_truncated`, and that draft cannot be exported. With the retry, the harness can report a verdict the app would never produce. `eval/run.py` does the same, so this follows the harness's own rule, but the docstring says "the exact app path". Either pass `False`, so a truncation becomes an error row reported as "the app would block" (closer to the gate's real behaviour), or keep it and record `doubled: true` on the row. Without the retry, the per-call hold also halves, which helps C1.
- **S2. The opinion count is always 0 (run_m3.py:102-104 and 242-247).** `blocking_reasons` drops `opinion` verdicts, so `false_block_causes["opinion"]` is always 0, and the report prints `opinion=0` as if it had been measured. Count `unchecked`, `unsupported` and `contradicted`, and split by `decided_by` (rule or model). The by-rule/by-model split is the useful one for deciding whether v3 matters.
- **S3. The catch rate counts any block, not the seeded error.** A block probe counts as "caught" if some unrelated sentence is flagged `unchecked`. A gate that blocks everything would score 100%. Rows hold `reasons[].span`, cut at 160 characters, and probes hold `seeded`. Add `caught_on_seeded`: a blocking claim whose span contains or overlaps the seeded substring. Report it per category next to the gate-level rate.
- **S4. Rows do not keep the full claim list.** Only blocking claims are stored, with spans cut to 160 characters. The sealed set is scored once, so store every checked claim in the row (span, kind, cited_ids, verdict, decided_by, evidence_quote). Then later analysis needs no second paid run.
- **S5. A test name overstates what it checks.** `test_same_result_as_check_draft_when_the_spec_is_v2` never calls `check_draft`, and its `sessions=None` parameter is unused. Make it a real equivalence test: run `cc.check_draft(... sessions=M.no_cache_sessions, allow_double_cap=True)` and `M.check_with_spec(cc.CLAIMCHECK_SPEC, ...)` with the same scripted provider, and assert that the claim lists and token counts match. That pins the "mirrors the app" claim against future changes to `check_draft`.
- **S6. `run()` and `report()` change the module-level `OUT` (lines 162-170 and 259-262).** Calling `report(--dry)` twice in one process gives `dry/dry`. A live `run()` after a dry one in the same process would write into `dry/`. And a test that passes `out=` leaves `OUT` pointing at its tmp dir for later tests. Work out a local `out_dir` and pass it to `_path`, `_rows` and `_done_ids`.
- **S7. A crash after settling but before the row is written causes a second charge.** Small cost, but worth one sentence in the docstring.

## Re-review (6f4384d1)

Reviewer, 2026-12-01. Scope: `git diff ee93dc3f..6f4384d1` (commits a88f5042 and 6f4384d1): `eval/run_m3.py`, `eval/budget.json`, `eval/ledger.py` and four test files. I did not open the sealed probe contents for this pass. No app code changed.

### Verdict: PASS

Both critical issues are fixed, and S1 to S7 are all addressed. The paid run is now sized to finish. If it is cut off, the v2/v3 rows stay paired. An outage costs at most two worst-case holds.

### Evidence

- I ran only tests that need no database (the Studio Lead had the shared Postgres in use). I used `--noconftest` with `TEST_DATABASE_SHARED` unset, so the autouse `_clean` and `database` fixtures could not touch any DB. Results: `tests/test_tender_run_m3.py` 15 passed, `tests/test_tender_draft_v3.py` 72 passed. I could not collect `test_tender_eval.py` or `test_tender_l3.py` without conftest (they need the DB fixtures and imports), so I checked their changed assertions inline. Caps: sealed_m3 0.30, recording_l3 1.15, sum 6.0 = total. `current_freeze_problems() == []`. L3R1/L3R2 worst cases are 1.20 and 0.40. The worktree was clean afterwards.
- **C1 fixed.** The loop is now probes on the outside and specs on the inside (run_m3.py, `for p in probes: ... for sp in specs:`). `test_interleaved_per_probe_and_every_claim_kept` asserts the hold order `v2:X1, v3:X1, v2:X2, v3:X2`. `PREFLIGHT_OUT_TOKENS = 1500`, and the comment now calls it an expected-cost check. The double-cap retry is off (S1), which roughly halves the per-call hold to about $0.01. Sizing: about $0.266 expected at 1,500 output tokens plus one hold of about $0.01, against a $0.30 cap. That leaves about $0.02 of margin, which is enough for the observed 1,200 to 1,450 mean.
- **C2 fixed.** `MAX_CONSECUTIVE_FAILURES = 2` gives exit 9. `test_two_failed_calls_in_a_row_stop_the_run_and_resume_works` stops after 2 calls with spend at most 2 x $0.02, and a rerun redoes the failed rows. Truncation (`ai_truncated`) is kept apart: it is a final blocked row, it does not count as an outage, and it is not retried. That matches the app, which blocks export on a truncated check.
- **S1 to S7.** `allow_double_cap` now defaults to False. `opinion` has been dropped from the causes, `contradicted` added, and a by-decider split added. `caught_on_seeded`, `seeded_catch_rate` and `caught_elsewhere` are reported overall and per category. Each row keeps its full `claims` list (dataclass `asdict`) with uncut spans. `test_same_result_as_check_draft` is now a real equivalence test against `cc.check_draft`. There is no module-state leak: `out_dir` is local, and `test_no_module_state_leaks` checks it. The crash-then-recharge case is documented in the `run()` docstring.

### Suggestions (non-blocking)

- **R1. The failure counter is shared across specs (run_m3.py, `failures = 0` on any success).** With interleaving, a failure that hits only v3 and reports 0 tokens (for example, the provider rejecting only the v3 schema) alternates with v2 successes. The counter then never reaches 2, and each v3 failure is charged a worst-case hold until the cap stops the run. v3 has already run live in T4 to T7, so this is unlikely. Still, keep a per-spec counter (`failures[sp]`) and stop when any spec reaches 2.
- **R2. Failed rows count as blocked in the rates.** That is faithful to the app, but after an exit-9 stop, `report` would show inflated catch and false-block rates. They are listed under ERROR, but put an "INCOMPLETE: N failed rows, rerun before reading the rates" line at the top of the report when any `error_type == "failed"` row exists.
- **R3. Check that `seeded` is a usable substring before the paid run.** The test fixture's `seeded` was changed to a draft substring. If the sealed set's `seeded` values are labels rather than draft text, `seeded_catch_rate` will be 0 across the board. A `run --dry` then `report --dry` prints `caught on the seeded span x/18` at $0 and shows this without anyone reading the probes. Do it before the live run.
- **R4. Two test comments and assertions are stale.** In `test_tender_l3.py:27`, the comment still says "R1 alone (1.20) fits". It no longer does: 0.945 remains in recording_l3. It did not fit at 1.25 either, so this is not a new restriction (L3R2 still fits). Also, `0.20 <= cap` on line 127 is a much weaker bound than before. And `test_run_stops_mid_run...` now asserts 0 calls, so it no longer shows that a call fits and the next one is then refused. That is acceptable, but the old two-step check was the stronger test.
