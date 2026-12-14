# T-360 review: T-356 review lows S1, S2, S3

Branch `p/sme-council-tender-drafting/T-360`, head 28d57c8c, diffed against origin/main (`git diff origin/main...HEAD`). origin/main has not moved since the branch base, so the tested tree is the merged tree.

**Verdict: PASS.** No must-fix items. No model call, nothing spent.

## Summary

- **No product code changed.** `git diff --stat`: two test files (+23 each), EVAL.md (+1 row), the build note, and state files (BOARD, DECISIONS, DIGEST_NOTES, ideas/T-464-scout.md from run 3ce4). No file under `app/` outside `tests/`, no `eval/*.py`.
- **S1 (64 KB timing test)** asks for a test that catches a modest quadratic term. `test_apply_rules_16_to_64kb_ratio_is_near_linear` compares 16 KB with 64 KB, best of 3 per size, interleaved, re-measures once before failing, bound 8x. The docstring maths is right: (4L + 16q) / (L + q) > 8 only when q > L/2. That is tighter than the 8 to 32 KB test, which needs a quadratic share of about 4x the linear cost.
- **S2 (run()-level closed-group test)** asks for the non-dry `run()` path. `test_run_refuses_a_closed_group_and_writes_nothing` uses the committed Q-23 config, where `sealed_t340` is closed. It asserts `rc == 7`, that stderr names the closed group, and that `out` does not exist. In `eval/t340_live.py`, `run()` calls `check_preflight` before `out_dir.mkdir` and before the item loop, so the test pins the real order.
- **S3 (EVAL.md)** asks for the escape hatch to be documented. The new "Ledger test hook" row names `eval.ledger._TEST_ALLOW_ANYWHERE`, says only the boolean `True` opens it, says the conftest monkeypatch is the only setter, and says no env var remains. This matches the code.

## Evidence

- Tests: `tests/test_eval_ledger_q23.py` and `tests/test_tender_claimcheck_t321.py` were run with an existing venv at /tmp/t360venv. There is no venv under `app/`; this one appears to be the builder's. Result: **98 passed in 28.6 s**, matching the build note. The full suite was not re-run; the build note reports 13886 pass / 0 fail.
- Timing margin on a quiet 4-core box, best of 3, 5 trials per unit:
  - "2025 ": 16 KB about 0.12 s, 64 KB about 0.43 s, ratio 3.3 to 3.7.
  - "2025 / ": ratio 3.2 to 3.4.
  - Small-size times are well above the 0.02 s floor, so the floor never masks the ratio.
- Timing under load, with 6 busy-loop processes on 4 cores:
  - Single-pass ratios were 2.4 to 6.2 (one 6.17, the rest at or under 4.8).
  - The test itself passed **5/5** runs under that load, together with the older linear test.
  - Failing needs two measurements in a row over 8x, so I judge it not flaky in practice.
- Mutation check of the S2 test, run from a scratch file outside the repo:
  - With `check_preflight` turned into a no-op, the test fails.
  - With the output dir created before the refusal, the test fails.
  - The unmutated test passes.

## Critical issues

None.

## Suggestions (low, do not block)

1. **The provider tripwire in the S2 test proves less than its comment says** (`tests/test_eval_ledger_q23.py`, the `Provider` class).
   - `load_items` is stubbed to `[]` and `estimates` is stubbed, so no code path could read the provider even if the refusal were bypassed.
   - Inside the item loop, `run()` catches `except Exception`, so an `AssertionError` raised by `__getattr__` would be recorded as a failed row, not surfaced.
   - "No provider call" is therefore actually guaranteed by the `not out.exists()` assertion, because the loop only runs after `mkdir`.
   - I confirmed this: a mutation that touches `provider.complete` inside the patched `estimates` did not trip the guard, because the test's own `estimates` stub replaces it.
   - Fix: have `load_items` return one item, record attribute reads in a list rather than raising, and assert that list is empty.
2. **Assert that the ledger file was not created.** `assert not (tmp_path / "t" / "ledger_q23.jsonl").exists()` would also pin "nothing written" for the ledger, which is the money-relevant file.
3. **Unrelated state commit on a product branch.** ef25ce9a (T-464 scout, BOARD/DECISIONS/DIGEST_NOTES) belongs on main per CLAUDE.md section 9. origin/main still shows T-464 as `doing`. Merging this branch will carry it over, which is fine, but check BOARD.md for conflicts at merge time.
4. **`not (out / "dry").exists()` adds nothing.** It is implied by `not out.exists()`. Harmless.
