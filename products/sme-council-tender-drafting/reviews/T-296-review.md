# Review: p/sme-council-tender-drafting/T-296

Reviewer: reviewer agent, 2026-12-02. Diff: `git diff origin/main -- products/` (one test file, +8/-1).

## Summary

`test_upload_has_no_path_while_the_worker_runs` now gets a private temp dir: `monkeypatch.setattr(tempfile, "tempdir", ...)`,
`monkeypatch.setenv("TMPDIR", ...)`, and an assert that `tempfile.gettempdir()` returns it. The app's `_open_input`
(`app/tender/ingest.py:121`) calls `tempfile.TemporaryFile(prefix="tender-parse-")` with no `dir=`, so it resolves through
`tempfile.gettempdir()`. That makes the private dir the one the app really uses. Both `_tmp_snapshot()` calls in the test also go
through `gettempdir()`, so the snapshot covers that same dir. Other xdist workers' files in the shared /tmp can no longer reach the diff.

## Evidence

- `pytest -q tests/test_tender_ingest.py`: 98 passed.
- `pytest -n 4 tests/test_tender_ingest.py`: 98 passed in 43.5s, then 6 more `-n 4` runs, all rc=0.
- Ran the target test 3 times while a background loop created and deleted 400 files in /tmp: 3/3 pass.
- Mutation A (a pytest plugin replaces `_open_input` with `NamedTemporaryFile(delete=False)`): FAILS. It fails first at
  `nlink == 0` (`assert (384 == 384 and 1 == 0)`).
- Mutation B, which isolates the temp-dir check: a named `tender-parse-*` side file is written via `tempfile`, and the real
  anonymous file is returned, so `nlink` stays 0. FAILS at `assert (not {'tender-parse-kprwjkut'})`. The new-file-in-temp-dir
  check still detects a leaked upload path on its own.
- Restore: a plugin fixture captured state after teardown. `tempfile.tempdir` went back to `'/tmp'`, the value cached when
  monkeypatch saved it (pytest's `tmp_path` had already called `gettempdir()`). `TMPDIR` went back to `'/tmp'`. Neither leaks
  into later tests.
- Other users of `tempfile` in the file are unaffected because each has its own per-test monkeypatch: the `mkstemp` at line 852,
  and the `ingest.tempfile.TemporaryFile` patch at line 1149. `_tmp_snapshot` is used only by this test.

## Critical issues

None.

## Suggestions (non-blocking)

1. The comment says the private dir is for "app and worker". `_run` starts the worker with `env={}` (`ingest.py:168`), so
   `TMPDIR` never reaches it, and the worker would use the system /tmp. The worker uses no `tempfile` today, so nothing is lost.
   Still, the comment overstates what the test does, and `setenv("TMPDIR")` only affects the parent. Suggested wording:
   "for the app's temp files". Or drop the setenv.
2. The closing `_tmp_snapshot() == before` now covers only the private dir, so it would not catch a worker that leaves files in
   the real /tmp. That check was the source of the flake, and `test_worker_process_sees_no_upload_path` covers the worker's
   view (its argv, cwd and fds), so this is acceptable.

## Verdict

PASS
