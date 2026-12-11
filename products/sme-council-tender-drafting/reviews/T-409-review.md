# Review: p/sme-council-tender-drafting/T-409 (commit 9b9d0e27)

Reviewer, 2026-12-11. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-409` (2 files, +7/-2).

## Summary

The branch fixes two red main-CI jobs:

1. **infra job.** Adds `python -m pip install --no-deps "pyyaml==6.0.4"` so the `import yaml` in
   `app/infra/test-tender-deploy.sh` (lines 96-97, workflow assertions) works. The step works and is placed
   before the script that needs it. But it is the only package install in either CI workflow that skips
   hash checking (see C-1).
2. **backend job.** `test_slice_b_adversarial_inputs_scale_linearly` now times with min of 5 repeats
   instead of max of 3. That is the right estimator for "is there a deterministic super-linear cost": noise
   only ever adds time, so min is closest to the true cost, and a real quadratic term shows up in every
   repeat. I measured it, and it is **exactly as sensitive as before** (evidence below). The test's
   sensitivity limit comes from the `+ 0.05` absolute slack, which was already there and is not new.

The earlier backend failure was **noise, not a T-403 regression** (evidence below).

## Evidence

### Was the CI failure a real regression from T-403?
- T-403 (9500b489, 5db65b88) and T-406 changed only `ingest.py`, `parse_broker.py`, `parse_worker.py` and
  `test_tender_parse_broker.py`. `trendparse.py`, the module under test, was last changed by T-382 (b21ae75f).
  `parse_passage` runs in-process and does not call the broker.
- Suite order: `test_tender_claimcheck_t346.py` is file 95. The broker and ingest tests are files 132 and 126,
  so they run after it and cannot load the CPU during it.
- Locally: 8 isolated runs of `-k scale_linearly` all passed. The whole suite in CI order, up to and
  including t346 (95 files, 9m43s), also passed.
- Clean timings for `status-long-label`: small 0.0018 s and big 0.0033 s (ratio 1.8). The CI value
  big = 0.2226 s is 67x the clean value and far beyond any quadratic in n (the size ratio is 4.25, so
  a quadratic would give about 18x). That pattern fits one scheduler stall in one of the three `max` repeats.

### Does min-of-5 still catch a quadratic regression?
I patched `tp.parse_passage` in a scratch harness, not in product code, by adding a pure-Python O(n^2) loop
(`for i in range(n): for j in range(0, i, step)`). Then I ran the old (max of 3) and new (min of 5)
assertions side by side:

| injected quadratic (step) | comparative-repeat big / ratio | old | new |
|---|---|---|---|
| none (baseline) | 0.0042 s / 4.3x | pass | pass |
| 16 | 0.013 s / 8.8x | pass | pass |
| 4 | 0.038 s / 14.4x | pass | pass |
| 2 | 0.071 s / 16.7x | pass | pass |
| 1 | 0.138 s / 18.8x | FAIL | FAIL |

`status-long-label` and `stops` showed the same pattern. In every case, old and new gave the same verdict, so
min-of-5 loses no sensitivity. The arithmetic: with linear cost L and quadratic cost Q (both at n=400), the
assertion fails only when 4.25L + 18Q > 12(L+Q) + 0.05, which means Q > 1.3L + 0.0083 s. So the
test catches a quadratic term only once it costs about 0.15 s per 5 parses at 1,699 chars (about 30 ms
per parse). A 16-18x growth that costs less than that (the step 2 to 16 rows) passes under both versions.
This weakness is pre-existing (S-1). It is not introduced here.

## Critical issues

**C-1. `.github/workflows/sme-council-tender-drafting-ci.yml:180-181`: the PyYAML install is not hash-checked.**
Every other Python package install in this repo's CI uses `--require-hashes` (lines 52 and 141, and
`_starter-ci.yml` lines 47 and 136). Actions are pinned to commit SHAs. `pyyaml==6.0.4` pins the version but
not the artifact, so a replaced or compromised wheel on the index would run inside a job that has a checkout
and Azure-adjacent tooling. It also duplicates the version: when `requirements.txt` gets bumped, this step
silently stays on 6.0.4. The fix keeps a single source of truth and reuses the 76 hashes already in
`requirements.txt`. I tested it locally in a clean venv, and it installs 6.0.4.

```yaml
      - name: Install PyYAML (hash-checked, from backend requirements.txt) for test-tender-deploy.sh
        run: |
          sed -n '/^pyyaml==/,/^[^ ]/{/^pyyaml==\|^    --hash/p}' \
            products/sme-council-tender-drafting/app/backend/requirements.txt > "$RUNNER_TEMP/pyyaml.txt"
          python -m pip install --no-deps --require-hashes -r "$RUNNER_TEMP/pyyaml.txt"
```

(The `pipx run pip-audit==2.10.1` line is the one version-only precedent. It is a tool run, not a package
installed into the job's interpreter, and it is out of scope here.)

## Suggestions (non-blocking)

- **S-1. Make the linearity test sensitive (follow-up task, not this branch).** The `+ 0.05` slack is
  about 10 to 25 times the clean `big` timing, so most quadratic regressions pass until they cost about
  30 ms per parse. Options: (a) loop `parse_time` until 0.05 s or more has elapsed and compare per-call
  times, then drop the absolute slack to about 0.005; or (b) assert `big / small <= 9` on min-of-N timings
  with a 1 ms floor on `small`. Min-of-N makes either option stable.
- **S-2. `status-long-label` does not test what its name says at n=1699.** `("a " * n)[:n] + " was stable."`
  is then cut to `[:1699]`, so the big input loses the " was stable." suffix. Small and big therefore
  exercise different grammars, which explains the 1.8x ratio. Use `("a " * n)[:n - 12] + " was stable."`.
- **S-3. Process leak in tests.** After the partial suite run, an orphaned `multiprocessing.forkserver`
  process (preloading `app.tender.claimcheck`) stayed alive. CI runners discard it, but a session-scope
  fixture that shuts the forkserver down would keep local runs clean. This is pre-existing and unrelated to T-403.
- The comment on the min-of-repeats change is good: it says why and cites the run id.

## Tests run
- `pytest -k scale_linearly` (t346) x8: all pass.
- Full backend suite in CI file order up to and including `test_tender_claimcheck_t346.py`: all pass, 9m43s.
- Quadratic-injection harness (scratch, outside the repo) results are shown above.
- Hash-checked PyYAML install from `requirements.txt` in a clean venv: installs 6.0.4.
- I did not run the infra job locally because the Bicep CLI is not available. The `yaml` usage is
  `yaml.safe_load` only.

Verdict: CHANGES

## Re-check 1 (ff78ba9d)

- **C-1 is resolved.** Commit ff78ba9d changes only the workflow (5+/2-). The PyYAML step now pulls the
  `pyyaml==6.0.4` line and its 76 hashes out of `app/backend/requirements.txt`, prints the extracted file to
  the log, and installs it with `--no-deps --require-hashes`. This brings the step in line with the repo's other
  installs, keeps a single source for the version, and passes the extracted file to pip without editing it.
  If pyyaml were ever removed from requirements.txt, the extracted file would be empty and the import would fail
  loudly in the infra job, not silently.
- **Branch CI run 48863750976 on ff78ba9d finished with conclusion success.** Jobs: backend success,
  frontend success, image success, infra success. In infra, "Successfully installed pyyaml-6.0.4",
  test-tender-deploy.sh reported "43 passed, 0 failed" (on main it was 42 passed, 1 failed), and the
  deploy-role check reported 67 passed. e2e was skipped, as designed: it runs only on `workflow_dispatch`
  or on a push to main.
- S-1 to S-3 have been filed as a follow-up by the coordinator. They do not block this branch.

Verdict: PASS
