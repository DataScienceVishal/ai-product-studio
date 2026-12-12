# T-421 review: T-420 / T-419 review suggestions

Reviewer, 2026-12-12. Branch `p/sme-council-tender-drafting/T-421` (750dc29a) vs `origin/main`. Tests-only change (3 files, +39/-3); no product code touched.

## Verdict: PASS

## Summary
- `_broker_pid` now escapes ERE metacharacters in the launch-dir paths and asserts exactly one PID.
- New `test_make_undumpable_carries_the_errno_when_refused` covers `use_errno=True` + errno propagation.
- U4 e2e predicate now requires `POST` on the exact path `/api/packs/${packId}/draft` with status 401.

## Evidence
- `/usr/bin/python3 -m pytest tests/test_tender_parse_broker.py` (root, uids 10001-10003): 10 runs; 9 x `47 passed`, 1 x `1 failed, 46 passed`. The single failure was `test_a_peer_with_the_wrong_uid_is_not_served` (BrokenPipeError at tests/test_tender_parse_broker.py:48), a test this branch does not touch; see suggestion 1.
- ERE escaping checked empirically against procps `pgrep -f`: a process launched with a path containing `. + ( ) [ ] { } ^ $ |` (`.../a.b+c(d)[e]{f}^g$h|i/backend/app/tender/parse_broker.py .../run/parse.sock 10001`) was matched by the escaped pattern exactly (one PID, rc 0). The escape set `.[]()*+?{}|^$\` is the full POSIX ERE special set outside brackets; leaving `-` and `/` unescaped is correct (`\-` is undefined in ERE).
- Single-PID assertion cannot match the restart loop: launch.sh line 46 runs `sh -c 'while :; do "$0" -I "$1" ...' "$PY" "$BROKER" "$SOCK" ...`. The sh process's cmdline holds the literal `"$0" -I "$1"` in the script text and then `$PY $BROKER $SOCK`, so the sequence ` -I <dir>/backend/app/tender/parse_broker.py <dir>/run/parse.sock ` never appears in it. pgrep excludes itself; `launch_tree` uses a fresh `mkdtemp` per test so no prior broker shares the path. The broker's worker children (`parse_broker.py:130`) run `parse_worker.py`, so after exec they do not match; the fork-to-exec window is microseconds and neither caller has a request in flight (line 541: no requests yet; line 582: `run_worker` already returned).
- U4 predicate matches the frontend: `frontend/src/pages/tender.tsx:303` `act("draft")` calls `api(\`/api/packs/${id}/draft\`, { method: "POST" })`; backend `routes/tender.py:35` `APIRouter(prefix="/api")` + `:503` `@router.post("/packs/{pack_id}/draft")`; the spec navigates to `/pack?id=${packId}` so `id === packId`. `new URL(r.url()).pathname` drops any query string, so the exact compare is robust. It now excludes `PUT /api/requirements/{id}/draft`.
- make_undumpable test: the fake `CDLL` asserts `use_errno=True` and sets errno via `ctypes.set_errno`, which is what `ctypes.get_errno()` reads in `parse_broker.py:55-56` for a non-`use_errno` fake too, but the explicit kwarg assertion closes that gap. Mirrors the existing ambient-caps test. Good.
- E2E not re-run by the reviewer: the worktree has no `frontend/node_modules`, so `npx vite build` exited before the servers started. The predicate was verified statically above; the build note records U4 E2E PASS on the same commit.

## Critical issues
None.

## Suggestions (non-blocking, for a follow-up task)
1. **Pre-existing flake (1 in 10 runs here):** `test_a_peer_with_the_wrong_uid_is_not_served` (tests/test_tender_parse_broker.py:132) can raise `BrokenPipeError` from `s.sendmsg` in `ask()` (line 48) when the broker closes the rejected peer before the client finishes sending. The test means "closed, no reply", so `ask()` should treat `BrokenPipeError`/`ConnectionResetError` as a `None` reply. Not introduced by T-421, but it will fail a gate run eventually.
2. `ere = lambda ...` inside `_broker_pid`: a module-level `_ere()` helper with a one-line docstring would read better and be reusable (pkill in the `launch_tree` teardown, line 468, still uses an unescaped path pattern; harmless today since `mkdtemp` names have no metacharacters except possibly none, but consistent escaping would be tidier).
