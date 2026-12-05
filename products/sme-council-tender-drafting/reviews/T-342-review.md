# Review: p/sme-council-tender-drafting/T-342

Code commit 2acc19d9, head aaea59db (the head commit adds only T-342-build.md). Diff against origin/main. Scope: T-340 review lows L1, L2 and L3.

## Summary

All three lows are fixed, and the change fails closed.

- **L1.** `APPROVALS` now pins a `"ledger"` file name for each approval: `ledger.jsonl` for Q-19 and `ledger_q23.jsonl` for Q-23. `Ledger.__init__` (eval/ledger.py:202-210) raises `BudgetConfigError` for a non-dry ledger in two cases: the approval has no pinned name (`want is None`), or the path's basename is not the pinned name. The check runs before any file is touched, so a refusal writes nothing. `TaskCapLedger` inherits `__init__`, so it is covered too.
- **L2.** `sealed_t340` is closed in both `APPROVALS["Q-23"]["closed"]` and budget_q23.json. `load_budget_config` already requires the config's closed set to equal the pinned set, so an edited JSON cannot re-open the group (tested). `reserve()` refuses a closed group before it opens the file.
- **L3.** `scored_preflight_worst_usd` is required again when `qid == "Q-19"`. A missing key raises `KeyError`, the same as before T-340, so the Q-19 behaviour is literally unchanged. Q-23 keeps `.get(..., 0.0)`.

## CLI callers (grep of eval/*.py and app/)

Every live caller still pairs the right config with the right file name, so none breaks:

| Caller | Ledger | Config | Result |
|---|---|---|---|
| run.py:788 | `LIVE_LEDGER` = eval/ledger.jsonl | Q-19 | OK. The dry path uses `ledger.dry.jsonl` with `dry_run=True`, which is exempt. |
| run_m3.py:185 | `R.LIVE_LEDGER` | Q-19 | OK |
| tune_v2.py:104 | `TaskCapLedger(R.LIVE_LEDGER)` | Q-19 | OK |
| tune_v4.py:227 | `R.LIVE_LEDGER` | Q-19 | OK |
| t340_live.py:121 | eval/ledger_q23.jsonl | Q-23 (budget_q23.json) | OK at construction. The first hold is then refused because the group is closed. |
| tune_v3.py | (via tune_v2) | | OK |
| app/tender/llm.py | docstring mention only | | not affected |

I loaded the real objects without calling any model. The committed Q-23 config loads with closed={sealed_t340}. Spend on ledger_q23.jsonl is $0.1357 of $0.50. Q-19 loads with `scored_preflight_worst=2.54`.

## Tests run (no model calls, no network)

- tests/test_eval_ledger_q23.py, test_tender_draft_v33/v34/v35, test_tender_l4, test_tender_tune_v2: **176 passed, 1 skipped** (20.9 s)
- tests/test_tender_eval.py (Postgres): **256 passed** (31.8 s)
- test_tender_draft_v4, test_tender_claimcheck_t340, test_tender_run_m3, test_tender_l3 (the CLI-adjacent tests): **114 passed** (18.6 s)
- `git status` was clean afterwards, so no test wrote to the committed ledgers.

The new tests check behaviour, not just shape:
- Four mismatch cases (Q-23 config on ledger.jsonl, Q-19 config on ledger_q23.jsonl, and each config on a fresh name). Each is refused and no file is created.
- The happy paths, and the dry-ledger exemption.
- A closed-group hold is refused with nothing written, and an edited config cannot re-open the group.
- An unknown approval is refused.
- Q-19 still requires the key.

The hold-arithmetic tests now re-open the group explicitly on a copy of the config, so they still exercise the cap maths instead of passing vacuously through the closed-group refusal. Renaming temp ledgers to `<tmpdir>/ledger.jsonl` is mechanical and correct.

## Critical issues

None.

## Low / suggestions

**L1 (Low, accepted). The check uses only the file name.** `Ledger(Path("/elsewhere/ledger_q23.jsonl"), q23cfg)` passes and starts a fresh $0.50 budget. I judge this acceptable as Low, for three reasons:
- (a) Every CLI hard-codes the committed `HERE / name` path. Reaching another directory takes a code edit, and a code edit could also remove the check.
- (b) The fix closes the realistic mistakes: a mismatched approval/file pair, and a casually named fresh file.
- (c) Tests need temporary live ledgers.

If it is tightened later, one option is to require `path.resolve() == (HERE / want).resolve()` unless an explicit keyword-only `_test_ledger=True` is passed, or unless the path sits under a pytest tmp dir. Not needed for merge.

**L2 (Low). Preflight does not know about closed groups.** `t340_live.remaining()` and `check_preflight()` ignore `closed_groups`. `python -m eval.t340_live preflight` therefore still prints "left under the Q-23 cap $0.3643 ... OK to start", and the run is then refused at the first hold. This still fails closed (the hold is the real guard, and nothing is written or spent), but the message is misleading. Suggested fix: have `remaining()` return 0 when `cfg.group_of(PHASE) in cfg.closed_groups`, or have preflight report "group closed".

**Nit. The unknown-approval error message is unclear.** It reads "a Q-99 ledger must be a file named None". This path is unreachable in practice, because `load_budget_config` already refuses an unknown qid. A clearer message would be "no ledger is pinned for Q-99".

**Note (existing behaviour, out of scope).** A ledger with `dry_run=True` skips `reserve()` entirely, so it enforces no cap. The new exemption for dry ledgers does not widen this: dry ledgers were never capped. run.py ties dry mode to the fake provider. Worth keeping in mind if a dry ledger is ever paired with a real provider.

## Verdict

**PASS.** It fails closed, every CLI pairing still works, Q-19 behaves the same, and the tests are meaningful. The two Lows can go to a follow-up.
