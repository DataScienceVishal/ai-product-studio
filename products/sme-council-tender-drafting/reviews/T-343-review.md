# T-343 review: T-342 review lows (ledger path binding, closed-group preflight, error text)

Branch `p/sme-council-tender-drafting/T-343`, head 2aeecb35, diffed against main. Files: eval/ledger.py, eval/t340_live.py, tests/conftest.py, tests/test_eval_ledger_q23.py, T-343-build.md.

## Summary

All three items are fixed, and each one fails closed. No model call was made and nothing was spent during this review.

- **L1 (path binding).** A non-dry `Ledger` must now resolve to `HERE / APPROVALS[qid]["ledger"]` (eval/ledger.py:217). `HERE` is already resolved, so `..`, relative paths and symlinks are normalised before the comparison. The name check still runs first (line 213).
- **L2 (closed group).** `t340_live.remaining()` returns 0.0 when `group_of(PHASE)` is closed (t340_live.py:90-91). `check_preflight` therefore raises, and `preflight` exits 7.
- **Nit.** An unknown approval now gets "no ledger file is pinned for approval 'Q-99' in ledger.APPROVALS". The test asserts that "None" no longer appears.

## Evidence

- Targeted tests, run in a scratch worktree with Postgres 16: `tests/test_eval_ledger_q23.py`, **26 passed in 4.10s**. There is no separate t340 test file; the t340 tests live in this file.
- Path probes, run with the env var unset (`env -u STUDIO_LEDGER_TEST_ANYWHERE`) and the real Q-23/Q-19 configs:
  - Refused: `tmp/ledger_q23.jsonl` (a relative path, cwd=tmp); `LEDGER_Q23.jsonl` (different case); a Q-23 config on `ledger.jsonl`; a Q-19 config on `ledger_q23.jsonl`; env=`true` (only the exact value `"1"` opens the escape).
  - Allowed: `ledger_q23.jsonl` (relative, cwd=eval); `./x/../ledger_q23.jsonl`; a directory symlink to eval/. All three resolve to the committed file, so they share the committed budget. That is correct.
  - A hard link elsewhere is refused, because `resolve()` does not follow hard links. That fails closed.
- Live CLI with the real committed Q-23 ledger and budget, no API key: `python -m eval.t340_live preflight --items <1 item>` printed `left under the Q-23 cap $0.0000` / `REFUSED: expected cost $0.0066 is above the $0.0000 left` and **exited 7**. "OK to start" was not printed.
- Every live constructor in eval/ (run.py:788, run_m3.py:187, tune_v2.py:104, tune_v4.py:227, t340_live.py:125) passes the hard-coded `HERE / <pinned name>` path. So no CLI is broken by the new check.
- Full suite, `python -m pytest -n 8 -q` in app/backend: **1 failed, 10070 passed, 24 skipped, 50 xfailed in 567s.**
  - The failure is `test_tender_claimcheck_t321.py::test_apply_rules_time_grows_linearly`, a wall-clock ratio test: big 0.292s against a bound of 9 x 0.0299s = 0.269s, under 8-way load. It passes on its own (that file: 77 passed). It does not touch code in this diff. I count it as a load flake, not a regression.
  - The builder reported 10684 passed. My run gives 10070 passed (10144 collected outcomes). The builder's figure came from counting dots and should not be quoted again.

## Money-safety judgement on `STUDIO_LEDGER_TEST_ANYWHERE`

- It is set in exactly one place: the autouse fixture in tests/conftest.py:236-239, through `monkeypatch.setenv`. Monkeypatch restores the environment after each test, so the value never outlives a test in the pytest process. A separately launched live run does not inherit it unless an operator exports it in their shell.
- No script, CI file, playbook or production module sets it (`git grep` over the branch finds only the conftest, the test and the constant).
- Even when it is set, every live CLI still opens the committed file, because the path is hard-coded. The escape only matters if code builds a `Ledger` on a different path. That needs a code edit, which could equally remove the check. The name binding to the approval (T-342) still holds under the escape, and so do the pinned caps, the closed groups and the QUESTIONS.md check.
- Worst case if the escape is misused: we are back to the T-342 behaviour, which the T-342 reviewer accepted as Low. This change cannot make spend exceed an approved cap.

So it is acceptable, but it is wider than it needs to be (see S1).

## Critical issues

None.

## Suggestions (non-blocking)

- **S1 (Low, money-safety hygiene).** An environment variable is a process-wide, inheritable switch. A shell `export` or a subprocess spawned during a test would carry it into a live CLI. A narrower mechanism cannot be set from outside Python: a module attribute such as `ledger._TEST_ALLOW_ANYWHERE = False`, turned on in the fixture with `monkeypatch.setattr(L, "_TEST_ALLOW_ANYWHERE", True)`. Cheaper alternative: also print a loud stderr warning whenever a live ledger is accepted through the escape.
- **S2 (Nit).** The closed-group preflight refusal reads "expected cost $0.0066 is above the $0.0000 left". "group sealed_t340 is closed (Q-23 run done)" would tell the operator why.
- **S3 (Nit).** `test_apply_rules_time_grows_linearly` is load-sensitive under `-n 8`. Consider a looser bound or marking it serial. That belongs in a separate task.

## Verdict

**PASS.** L1, L2 and the nit are fixed, and each fails closed. The tests check behaviour, including the refusal with the env var removed. The only full-suite failure is a timing flake in untouched code that passes on its own.
