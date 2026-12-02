# Review: p/sme-council-tender-drafting/T-301-dry (037ddd6d)

Reviewer, 2026-12-02. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-301-dry`, 2 files, +27/-5.

## Summary

Fixes the HURDLES.md 2026-12-02 (run 7eff) bug: `run_m3 run --dry --out DIR` wrote dry rows into DIR, so a later live run on the same DIR counted every probe as done, made no calls, and reported the dry rows as live results. The new `results_dir(out, dry)` in `eval/run_m3.py` (lines 164-168) puts dry rows under `<out>/dry` whether `--out` is given or not, and `run()` (line 178) and `report()` (line 302) both use it. Live paths are unchanged: `results_dir(out, False)` returns `out`, or the default `OUT`.

## Correctness

- **run, live:** `out_dir` is the same as before for both default and explicit `--out`. `_done_ids`, the failed-row cleanup and `preflight(..., out_dir)` all read the live dir only, so dry rows can't be seen as done.
- **run, dry:** writes to `<out>/dry` or `OUT/dry`. Before any call is made, `dry` sets `budget=None` and `usd=0.0`, and the live branch (env check, ledger, provider build, preflight) is skipped as before. The patch doesn't change how `dry` is derived (`bool(args.dry)`), so no new route can reach a paid call.
- **report:** `report --dry --out X` reads `X/dry` and `report --out X` reads `X`, so the two match the runs that wrote them.
- **Ledger and budget:** a live run on a dir that only had a dry run before now has an empty done set. Preflight therefore prices every probe, where before the fix the contaminated dir made it price $0. The `BudgetExceeded` refusal (exit 7) and the per-call `LedgerBudget` are untouched. This is safer than before, not looser.
- **Existing data:** the fix can't clean a live dir that was already contaminated before it landed. I checked the run_m3 result dirs on the branch (`eval/results/t262p3`, `t293s`, `t293t`, `t293u`). None has dry-signature rows (zero tokens, empty claims, no error_type). Each t293* v2 file has 2 zero-cost rows, but those have non-empty claims, so they are not dry rows. Nothing to purge.

## Tests

- Full suite on the branch tree (`cd products/sme-council-tender-drafting/app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, local Postgres 16 via `scripts/test-env.sh`): **7919 passed, 1 skipped, 16 xfailed, 0 failed, exit 0** (550 s).
- Revert check: with `eval/run_m3.py` restored from origin/main and the branch's tests kept, `tests/test_tender_run_m3.py` gives **3 failed, 14 passed**: `test_dry_run_costs_nothing_writes_rows_and_reports`, `test_dry_with_explicit_out_writes_under_out_dry_only`, `test_live_run_after_dry_run_same_out_is_not_skipped`. With the fix back in place it gives 17 passed. The new tests test the behaviour. The dry-then-live test checks `prov.calls == 4` and that every live row has `usd > 0`, which is the exact failure in the hurdle.

## Security and performance

No new input surface, no secrets, no new I/O beyond one subdirectory. No change to AI cost per run.

## Critical issues

None.

## Suggestions (non-blocking)

1. Defence in depth: add `"dry": true` to dry rows, and have a live run drop or refuse rows marked dry in its out_dir. A hand-copied file or a dir contaminated before this fix would then still be caught.
2. `--dry --out results/x/dry` now writes to `results/x/dry/dry`. This is harmless, but the `--out` help text could say "pass the live dir".
3. HURDLES.md 2026-12-02 (run 7eff) can be marked fixed by T-301 once this is merged.

## Verdict

**PASS**
