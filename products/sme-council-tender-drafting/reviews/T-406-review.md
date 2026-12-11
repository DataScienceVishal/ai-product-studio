# Review: p/sme-council-tender-drafting/T-406 (head e834f502)

Scope: `git diff main...e834f502`. This branch fixes T-403 review "Re-check 1" M1 (workers got CAP_SETUID and CAP_SETGID through the ambient set) and L-g (the `drop_privileges` docstring was stale).

## Summary

The code fix is correct and small. `parse_broker.main` now calls `clear_ambient_capabilities()` (`prctl(47, 4)`) right after `make_undumpable()`. If either call fails it logs one line and returns 1, before any `Broker` exists. The broker's permitted and effective sets are untouched, so `Popen(user=10002)` still works. The rest of the reasoning:

- A 10003 to 10002 switch never goes through uid 0, so the kernel keeps P and E. At the worker's `execve`, with the ambient set empty and no file capabilities, the permitted and effective sets become 0.
- The broker has no_new_privs (from `setpriv`), so the worker inherits it. File capabilities therefore cannot add anything.
- Nothing re-adds ambient caps. The only ambient writes are the broker's clear and the worker's own clear in `drop_privileges`. Each restart of the `sh` loop re-runs `main`, so it clears again.

The tests catch the regression. The docs in the touched files are accurate. However, one deploy runbook line elsewhere is now wrong (C1).

## Evidence

- Tests: I ran these as root with Postgres up and uids 10001 to 10003 present, from `app/backend`. The 5 root-only tests ran.
  - Command: `python3 -m pytest tests/test_tender_parse_broker.py tests/test_tender_ingest.py -q -rs -o addopts=""`
  - Result: **151 passed in 40.41s**, 0 skipped.
- Mutation checks: I ran each mutation on the working tree, then restored the original. `git status` was clean afterwards.
  1. `clear_ambient_capabilities` returns without calling prctl. 3 tests fail:
     - `test_launch_sh_leaves_the_app_with_no_capabilities_and_the_worker_as_10002`
     - `test_broker_main_fails_closed_when_the_ambient_clear_is_refused`
     - `test_a_worker_spawned_by_a_broker_that_keeps_setuid_has_no_capabilities_before_the_drop`
  2. `main` no longer calls `clear_ambient_capabilities`. 3 tests fail: the launch.sh end-to-end test, the fail-closed test, and the ordering test.
  3. prctl is still called but its failure is ignored. The fail-closed test catches this.
- The end-to-end launch.sh test now asserts the worker's `cap_eff`, `cap_prm` and `cap_amb` are all zero BEFORE the drop, and that `run_worker_ok` is True. So the broker can still switch uid after the clear, which shows CAP_SETUID and CAP_SETGID are still in its P and E.
- The new root test asserts that the broker still has CapEff `c0` and CapAmb 0, and that the child has CapEff, CapPrm and CapAmb all 0.

## Critical issues

- **C1 (docs, must fix): the first-deploy smoke check now expects the old, insecure value.**
  - **Where:** `products/sme-council-tender-drafting/app/infra/README.md:93` says the app log "must contain one line `parse_worker_uid=10002 cap_eff_before=00000000000000c0 cap_eff_after=0000000000000000 configured_uid=10002`".
  - **What changed:** after T-406 the real line is `cap_eff_before=0000000000000000`. `SECURITY.md` on this branch already says so.
  - **Why it matters:** this smoke step is the only check of this property on Azure Container Apps, which the branch has not tested. An operator following it would see a mismatch. They would either treat the correct, secure result as a failed release, or "fix" it toward `c0`.
  - **Fix:** change the expected line to `cap_eff_before=0000000000000000`. Optionally add "(`c0` here means the broker did not clear its ambient set: stop the release)".

## Suggestions (non-blocking)

- **S1:** the docstring of the new root test says it runs "parse_broker.main for real". In fact `chain.py` calls `make_undumpable()` and `clear_ambient_capabilities()` directly. The `main` path is covered by the launch.sh test and the ordering test, so only the wording needs to change.
- **S2:** the broker's error is `OSError("prctl(PR_CAP_AMBIENT_CLEAR_ALL) refused")` with no errno. The worker uses `ctypes.get_errno()`, so do the same here for a more useful log line.
  - Not tolerating EINVAL here (unlike the worker) is correct. `launch.sh`'s `--ambient-caps` already needs kernel support for ambient capabilities, and fail closed is right for the broker.
- **S3:** the worker still starts with CapInh `c0`, inherited from the broker. It is harmless: P is 0, no_new_privs is set, ambient raise needs P, and `drop_privileges` zeroes it anyway. Still, a one-line assertion on `CapInh` in the new root test would record that this is known and intended.
  - Alternative: the broker could also capset its own inheritable set to 0. Its ambient set is already empty, so it no longer needs inheritable caps.
- **S4:** the `test_tender_ingest.py:1280` fixture still uses `cap_eff="00000000000000c0"`. It only tests log formatting, so that is fine, but zero would match the deployed reality.

## Verdict

The code and tests are a PASS on their own: M1 and L-g are closed, the regression tests are real, and the suite is green with 151 passed. The one blocker is C1, a one-line runbook fix. Merge after C1 is fixed. A re-check needs only the README diff.

Verdict: CHANGES

## Re-check 1

I re-checked head 342cea47 by reading `git diff 913220f9..342cea47`. Only `app/infra/README.md` changed, by 1 line. I did not re-run the tests because no code changed. The last run, at e834f502, was 151 passed.

- **C1 in `app/infra/README.md`: fixed.** Line 93 now expects `cap_eff_before=0000000000000000` and says that `c0` means "stop the release". This is accurate.
- **C1 in `HANDOVER.md`: still open.** `products/sme-council-tender-drafting/HANDOVER.md:208` has the same first-deploy smoke step, and it still says the log "must contain one line `parse_worker_uid=10002 cap_eff_before=00000000000000c0 ...`".
  - This is the same issue as C1, in the document that goes to the person who will run the product.
  - I missed it in the first review because my search output was truncated. That was my error.
  - **Fix:** apply the same edit as in the README.
  - Evidence: `grep -rn "cap_eff_before=00000000000000c0" products/sme-council-tender-drafting --include=*.md` (excluding `reviews/`) finds only HANDOVER.md:208.
  - Fixing the code-level fixture at `test_tender_ingest.py:1280` later is fine. It is S4, not blocking.
- I accept leaving S1 to S4 for a follow-up.

After the HANDOVER.md fix, a re-check needs only that diff and a re-run of the grep above. The grep must return nothing.

Verdict: CHANGES

## Re-check 2

I re-checked head e0922597 by reading `git diff 1d8acc95..e0922597`. Only `HANDOVER.md` changed, by 1 line. I did not re-run the tests because no code changed. The last run, at e834f502, was 151 passed.

- **C1 is closed in both places.**
  - `HANDOVER.md:208` and `app/infra/README.md:93` now both expect `must contain one line parse_worker_uid=10002 cap_eff_before=0000000000000000 ...`.
  - Both also say that `cap_eff_before=00000000000000c0` "means the ambient clear did not take effect: stop the release".
- **The grep check now matches only those warning sentences.** Outside `reviews/`, `cap_eff_before=00000000000000c0` appears only in the two warning sentences above. No smoke step still expects `c0`.
- S1 to S4 are deferred to a follow-up.

Verdict: PASS
