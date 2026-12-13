# T-449 review (slice 1: T-447 review suggestions 1, 3, 4)

Branch `p/sme-council-tender-drafting/T-449` at `b9862cd9`, diffed against `origin/main`. Reviewer: `reviewer` agent.

**Verdict: PASS.** Nothing blocks the merge. The findings below are non-blocking.

## Summary
- **Frontend reload (`frontend/src/pages/tender.tsx` PackPageView).** The requirements now reload in two cases: after a successful `draft` POST, and whenever the newest task's `id:status` key changes. `/status` orders tasks `created_at desc` (`routes/tender.py:403`), so `tasks[0]` is the newest task.
  - **No reload loop.** `reqs.reload()` only bumps `useLoad`'s tick. It never changes `status`, so nothing can feed back into the effect.
  - **No request storm while polling.** The effect runs on every poll because `status` is a new object each time, but it reloads only when the key string changes. That is at most one reload per task transition (queued, running, done), not one per poll.
  - **No double request on busy to idle.** `reloadAll` and the key-change reload are batched into one tick, so they send a single request. `useLoad`'s `alive` guard throws away stale responses.
  - **First load is skipped.** `seenTaskKey` starts as `null`, so the first status load causes no extra reload.
- **`scripts/e2e.sh:59-61`.** The extra settings are split under `set -f` into an array and passed through `env` to the API command only. They are no longer exported. The fixed settings come after the extras, so they still win on a clash, which matches the old `export` plus prefix-assignment order. `env` execs, and `setsid` does not fork because a background job in a non-interactive shell is not a group leader, so `api_pid` and the process-group trap behave as before.
  - The only existing user is the demo timing run (`tests/e2e/tender_first_user_timing.cjs:18`), which passes plain `K=V K=V` and works unchanged. That `.cjs` reads none of the `TRIAL_AI_*` variables from its own environment, so ending the export breaks nothing.
- **README row.** Checked against `backend/app/config.py:144-145,181-190` and `routes/billing.py:54-55`:
  - The defaults of 30,000 and 100,000 are correct.
  - Daily above monthly is refused, as stated.
  - The pool check applies only to an explicitly set daily figure (`model_fields_set`), as stated.
  - Both values are shown in `GET /api/billing/plans`.
  - The approval note matches CLAUDE.md section 6.

## Evidence (run in a separate worktree, `app/frontend`)
- `npm test`: 13 files, **426 passed (426)**.
- `npx tsc --noEmit`: clean.
- `npm run build`: built, with `index-*.js` at 330.23 kB (99.47 kB gzip).
- `bash -n scripts/e2e.sh`: OK.
- **Mutation check.** With the `if (path === "draft") reqs.reload()` line removed, the new T-449 test fails (1 failed). After restoring the line, it passes.
- **Dry run of the e2e split logic** under `set -euo pipefail` (bash 5.2):
  - an empty value gives only `ENV=dev`;
  - `A=1 B=*` reaches the child literally, with no glob expansion;
  - `FOO` and `A='x y'` both fail with `env: ... No such file or directory`, exit 127 (finding 1).
- The full e2e harness was not run because it needs Postgres. The build note says the same.

## Findings

### Blocking
None.

### Non-blocking
1. **A malformed `E2E_API_EXTRA_ENV` word becomes the command `env` runs** (`scripts/e2e.sh:60-61`).
   - **What happens.** A word without `=` (for example `FOO`), or a quoted value with a space (`A='x y'`), is taken by `env` as the program to run. The API exits 127 in the background, and the operator only sees the health-wait timeout. A word starting with `-` is read as an `env` option: `-i` would wipe the API's environment.
   - **Before this change.** `export` either ignored such a word (`FOO`) or failed loudly.
   - **Also.** `read` takes only the first line of a multi-line value.
   - **Why it is not blocking.** This is an operator-only harness and the only user passes plain `K=V` words.
   - **Fix.** After the `read`, check each word against `[[ $kv =~ ^[A-Za-z_][A-Za-z0-9_]*= ]]` and stop with a clear message if one fails. Also update the header comment on line 3 to say values cannot contain spaces.
2. **The key-change effect has no test of its own** (`tender.test.tsx`, new T-449 test).
   - **The gap.** The mock `/status` returns the same `draftTask("done")` before and after the POST, so `taskKey` never changes. The test covers only the `act()` reload. Remove the `useEffect` and it would still pass.
   - **Fix.** Add a test where `/status` moves from task `a:done` to a new task `b:done`, never busy, with no POST, and check that `GET .../requirements` is called again. Add a second check that a status poll with the same key does not reload.
3. **A draft click usually sends two requirements requests** (`tender.tsx:337-342`).
   - **Why.** Against the real backend, `refresh()` returns a new task id, so the effect reloads. `act()` then reloads again on a separate tick.
   - **Impact.** The first response is thrown away by the `alive` guard, so behaviour is correct and the cost is one extra GET per click.
   - **Fix.** Optional. Either keep both, since the `act()` reload also covers a backend that reuses a task id, or drop the explicit one once finding 2's test pins the effect.
4. **The empty array breaks under `set -u` on bash older than 4.4** (`scripts/e2e.sh:61`).
   - **Why.** On bash below 4.4 (macOS's `/bin/bash` 3.2), `"${extra_env[@]}"` on an empty array is an "unbound variable" error under `set -u`.
   - **Impact.** None on the studio's Linux runners (bash 5.2).
   - **Fix.** `${extra_env[@]+"${extra_env[@]}"}` makes it portable at no cost.
