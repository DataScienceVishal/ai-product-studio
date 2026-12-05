# T-356 review: T-343 review lows S1, S2, S3

Branch `p/sme-council-tender-drafting/T-356`, head e76b8221, diffed against main (`git diff main...p/sme-council-tender-drafting/T-356`). Files: eval/ledger.py, eval/t340_live.py, app/backend/tests/conftest.py, tests/test_eval_ledger_q23.py, tests/test_tender_claimcheck_t321.py, T-343-build.md.

**Verdict: PASS.** No must-fix items. No model call was made and nothing was spent during this review.

## Summary

- **S1 (ledger escape is now a module attribute).** `eval/ledger.py:35` adds `_TEST_ALLOW_ANYWHERE = False`. Line 220 now checks `_TEST_ALLOW_ANYWHERE is not True`, so only the boolean `True` opens it; `1`, `"1"` and other truthy values stay refused. Nothing outside Python can set it. The conftest autouse fixture turns it on with `monkeypatch.setattr` and restores it after each test.
- **S2 (closed-group message).** `check_preflight` (`eval/t340_live.py:98-100`) now raises `BudgetExceeded("group <g> is closed ...")` before the dollar checks. Both callers already catch `BudgetExceeded` and return 7: `run()` at line 147-151 and `preflight_cmd()` at line 239-243. `remaining()` still returns 0.0 for a closed group, so the printed "left $0.0000" line is unchanged.
- **S3 (timing test).** Small and big runs now alternate, each size takes its best of 4, the bound is 12x, and the test re-measures once before failing. It is steadier under load and still catches clearly quadratic growth. It is less sensitive than the old 9x bound to a modest quadratic term on top of the linear base (numbers below).

## Evidence

- Requested tests: `python3 -m pytest -q -o addopts="" tests/test_eval_ledger_q23.py tests/test_tender_claimcheck_t321.py tests/test_tender_eval.py` gave **352 passed in 95.40s**. The full suite was not run, as instructed.
- **Can the escape be opened from outside Python?** I ran a fresh `python3 -c` with `STUDIO_LEDGER_TEST_ANYWHERE` and `_TEST_ALLOW_ANYWHERE` both set in the environment to each of `1`, `True` and `true`. A live Q-19 `Ledger` in a temp directory was **refused** every time. Setting the attribute to the integer `1` in-process was also refused (`is not True`). The only ways left in are arbitrary code in the same interpreter (sitecustomize, .pth files). Anyone who can do that can already bypass any check, so that is outside the threat model.
- **Leftover users of `TEST_ANYWHERE_ENV`.** `git grep` on the branch finds no code reference to `TEST_ANYWHERE_ENV` or `STUDIO_LEDGER_TEST_ANYWHERE`. The env var name only appears in docs (T-343-build.md, the T-343 review, the board line) and in the new negative assertion in test_eval_ledger_q23.py:135. Neither `scripts/` nor `eval/run.py` uses it.
- **Could the monkeypatch miss because ledger is imported under another name?** Every eval module imports it as `from .ledger import ...`: tune_v2, tune_v4, run_m3, run, t340_live. Every test imports `from eval import ledger` or `from eval.ledger import ...`. No `spec_from_file_location` or bare `import ledger` loads ledger.py as a second module, and app/backend has no `eval` package to shadow it. So `eval.ledger` is the only module object, and the fixture patches the global that `Ledger.__init__` reads.
- **Subprocesses.** Before this change, test subprocesses inherited the env var. Now they cannot get the escape at all. I checked whether any test relied on the inherited value:
  - test_tender_l4.py:238 runs `eval.run config`.
  - test_tender_l3.py:150 imports the score modules.
  - test_aicost.py and test_cost_guard.py do not touch the ledger.
  None of them opens a live ledger outside eval/, so none depended on it.
- **S2 placement.**
  - In `run()`, `check_preflight` comes before `out_dir.mkdir` and before any provider call. A closed group therefore returns 7 with nothing written and nothing spent.
  - In `preflight_cmd`, `remaining()` runs first and prints `$0.0000`, then `check_preflight` raises the new message, which is printed as `REFUSED: group ... is closed` and returns 7.
  - `group_of(PHASE)` raising `BudgetConfigError` for an unknown phase behaves as it did before, because `remaining()` already called it on both paths.
  - test_eval_ledger_q23.py:156 now pins the message (`match="group sealed_t340 is closed"`) and the `preflight_cmd` exit code 7.
- **Does S3 still catch quadratic growth?** I simulated it in a scratch script (outside the repo) by wrapping `cc.apply_rules` with a `sleep(k * (len/8000)^2)`. The machine was loaded by a concurrent full-suite run. Measured real times: 8 KB 0.04-0.05 s, 32 KB 0.18-0.19 s (ratio about 4, which is linear).

  | Simulated growth | Result |
  |---|---|
  | Pure quadratic, k = 0.015 / 0.025 s | **caught** (0.24 s / 0.40 s at 32 KB) |
  | Pure quadratic, k = 0.005 s | missed: the existing 0.02 s floor means 12 x 0.02 = 0.24 s |
  | Real linear cost plus a quadratic term, k = 0.10 / 0.15 / 0.30 s | **caught** (32 KB 1.7 / 2.5 / 5.0 s) |
  | Real linear cost plus a quadratic term, k = 0.01 to 0.05 s | missed (32 KB about 0.35-1.0 s) |
  | Linear term, k = 0.05 s | passes (correct) |

  The pre-T-321 regression (41 s at 30 KB) is caught by a wide margin, both here and by the absolute 3 s bound in `test_apply_rules_30kb_adversarial_span_is_fast`.

## Critical issues

None.

## Suggestions (low, non-blocking)

1. **S3 sensitivity window (tests/test_tender_claimcheck_t321.py:142-159).** For mixed linear-plus-quadratic cost, the 12x bound only catches a quadratic share of about 0.1 s or more at 8 KB. The old 9x bound caught about 0.04 s or more. A regression that takes 32 KB from 0.19 s to about 1 s now passes this test and also stays under the 3 s absolute test. To restore sensitivity without becoming flaky, add a third size (for example 64 KB, best of 3) and assert on the 16 KB to 64 KB ratio. A quadratic term then dominates more and the linear base dilutes it less. Alternatively, assert `big - small <= 6 * small` on the min-of-4 values. Low priority: the real hot paths found in T-321 were catastrophic, not marginal.
2. **No direct `run()`-level closed-group test.** The new check is shared code, and `preflight_cmd` is covered. One test that calls `T.run(...)` non-dry with a closed ledger and a fake provider would pin three things: `run` returns 7, the message is the closed-group one, and `out_dir` is not created.
3. **Docs.** The T-343 review text still describes the env var. That is fine as history. T-343-build.md is updated. Consider one line in eval/README (if it documents test hooks) that names `_TEST_ALLOW_ANYWHERE` as the only escape.
