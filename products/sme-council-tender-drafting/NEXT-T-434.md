# NEXT: T-434 (branch p/sme-council-tender-drafting/T-434)

Status: reviewer CHANGES (reviews/T-434-review.md) addressed; waiting for the reviewer re-check. Do NOT merge before PASS.

Done in this round:
- C1/C2: `runner.will_requeue(error, task)` is the single rule (run_one uses it). `extract_handler` skips `_reset_pack_status` when it is true; `_extract`'s final write locks the pack and acts only in `PACK_STATES_BEFORE_CONFIRM`. `claimcheck_handler` calls `finish_check` on success, and on an exception only when no requeue follows, then re-raises.
- S3: a requeued row gets `lease_until = now + REQUEUE_DELAY (3 s)`; `claim_next` skips queued rows with a future `lease_until`. Nothing else reads `lease_until` of queued rows (reaper matches `running` only).
- S4: clearer log "already requeued; nothing to settle". S6: e2e F3 asserts draft attempts == 2.
- Build note T-434-build.md corrected (S1, S2, idempotency of extract and claimcheck).
- Tests: handler-level extract (requeue keeps `extracting`; confirmed pack not moved back), claimcheck (requeue keeps `checking`, rerun ends `ready`; last attempt still releases), runner (will_requeue, delay, log).

Left: S1 (settle write lost -> billed call uncounted, capped at 2 attempts) is a known limit, noted in the build note; log a follow-up task if wanted.

Verify: `cd app/backend && .venv/bin/python -m pytest -q` ; `cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh` (needs `npm ci` in app/frontend and Postgres with role studio).
