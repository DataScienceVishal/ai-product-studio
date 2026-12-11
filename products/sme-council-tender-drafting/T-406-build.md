# T-406 build note: broker clears ambient capabilities (T-403 review M1, L-g)

Branch `p/sme-council-tender-drafting/T-406` (from main; not merged).

## What changed
- `app/backend/app/tender/parse_broker.py`: new `clear_ambient_capabilities()` (`prctl(PR_CAP_AMBIENT=47, PR_CAP_AMBIENT_CLEAR_ALL=4, 0,0,0)` via ctypes). `main` calls it right after `make_undumpable()`; if either fails it logs one stderr line and returns 1 (fail closed). Permitted and effective CAP_SETUID/CAP_SETGID are untouched, so `Popen(user=10002)` still works. Workers now start with zero capabilities from the kernel. Module docstring corrected.
- `app/backend/app/tender/parse_worker.py`: `drop_privileges` docstring rewritten (defence in depth; no longer says "holds no capabilities" or "harmless no-op"). `process_info()` now also reports `cap_prm` and `cap_amb` (the `_proc` dict; the ingest log uses `.get`, unaffected).
- `app/backend/tests/test_tender_parse_broker.py`: stale comment and assertion near line 509 updated (worker before the drop: cap_eff, cap_prm, cap_amb all zero); 3 new tests (below).
- `app/SECURITY.md` T-403 section and `app/launch.sh` header comment updated to the new behaviour.

## New tests
- `test_broker_main_fails_closed_when_the_ambient_clear_is_refused` (monkeypatched prctl returns -1: main returns 1, no Broker created, one log line).
- `test_broker_main_clears_the_ambient_set_after_make_undumpable` (order: undumpable, ambient, broker).
- `test_a_worker_spawned_by_a_broker_that_keeps_setuid_has_no_capabilities_before_the_drop` (root only; setpriv chain as launch.sh, child via Popen(user=10002) reads CapEff/CapPrm/CapAmb = 0; broker keeps CapEff c0). Verified it fails when the clear is removed.
- The existing root-only `launch.sh` end-to-end test now asserts worker `cap_eff`/`cap_prm`/`cap_amb` zero before the drop.

## Test runs (as root; Postgres 16 started; uids 10001-10003 created in the container)
- `cd app/backend && python3 -m pytest tests/test_tender_parse_broker.py tests/test_tender_ingest.py -q -rs -o addopts=""`: 151 passed, 0 failed, 0 skipped (the 5 root-only tests ran).
- `cd app/backend && python3 -m pytest -q -rs -o addopts=""` (full backend): 13542 passed, 0 failed, 61 skipped (pre-existing, unrelated claimcheck/l4 skips), 31 xfailed, 985 s.

Commit SHA: see the branch head (`git rev-parse p/sme-council-tender-drafting/T-406`).
