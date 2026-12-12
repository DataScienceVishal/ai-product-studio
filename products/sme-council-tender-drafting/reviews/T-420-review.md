# T-420 review: root broker tests independent of interpreter path; errno on make_undumpable

Branch `p/sme-council-tender-drafting/T-420` at e7ac7293, diffed against origin/main (`git diff origin/main...p/sme-council-tender-drafting/T-420`): 3 files, +11/-5.

**Verdict: PASS**

## Summary
This branch carries out T-408 review suggestions 1-4:
1. The S2 fake `CDLL` now asserts `use_errno=True`, so a later regression that drops `use_errno` would fail the test. Without it, `ctypes.get_errno()` would return a stale value.
2. `make_undumpable` raises `OSError(ctypes.get_errno(), ...)`. That makes it consistent with `clear_ambient_capabilities`. The only product change is the extra errno argument. The control flow and the fail-closed behaviour are the same as before.
3. `_broker_pid` no longer anchors on `^{sys.executable}`. It matches `" -I {d}/backend/app/tender/parse_broker.py {d}/run/parse.sock "` instead. `ps -eo` gained `-ww`, because without it the args were truncated to 80 columns under pytest and the uid filter found no rows.
4. The T-408-build.md wording is corrected: the cause was the test harness, not the container.

## Evidence
- I ran this in an isolated worktree at e7ac7293, as root, with uids 10001-10003 present and setpriv installed:
  - `/usr/bin/python3 -m pytest tests/test_tender_parse_broker.py` gives **46 passed** with no skips (14.1s). PATH `python3` is `/usr/local/bin/python3`, so the interpreters differ. This is the case the fix targets.
  - `python3 -m pytest tests/test_tender_parse_broker.py` (/usr/local/bin/python3) gives **46 passed**, rc=0.
- On the main tree (7595a5f, which has the old `_broker_pid`), the same `/usr/bin/python3` command fails: `pgrep -f '^/usr/bin/python3 -I /tmp/tender-launch-.../parse_broker.py '` exits 1. This reproduces the bug the maker described.
- **Pattern uniqueness:** I reproduced launch.sh's exact restart loop, `sh -c 'while :; do "$0" -I "$1" "$2" ...' "$PY" "$BROKER" "$SOCK" 10001 10002 10002`, with a stand-in broker script. Running `pgrep -af` with the new pattern returned **count=1**, and that one match was the python broker child, not the sh loop. The sh loop's argv has the literal `-I "$1"` followed later by `python3 BROKER SOCK`, so the substring ` -I <broker> <sock> ` (leading space, `-I`, script, socket, trailing space) only appears in the python process. pgrep never matches itself. The script path and socket path both include the per-test mkdtemp directory, so other test runs cannot collide.

## Critical issues
None.

## Suggestions (non-blocking)
1. `tests/test_tender_parse_broker.py:491`: the pattern is passed to pgrep as an extended regex without escaping. Today the only metacharacters are the `.` in `parse_broker.py` and `parse.sock`, and the mkdtemp paths use only `[a-z0-9_]`, so it is harmless. Wrapping the paths in `re.escape(...)` would make it robust to unusual TMPDIRs.
2. `_broker_pid` returns `out.split()[0]`. If the pattern ever matched two processes, it would pick one without warning. Asserting `len(out.split()) == 1` would make the uniqueness guarantee explicit.
3. There is no unit test for the new `make_undumpable` errno. A small mirror of `test_clear_ambient_capabilities_carries_the_errno_when_refused` that monkeypatches `ctypes.CDLL`, asserts `use_errno=True`, sets EPERM, and checks `ei.value.errno == errno.EPERM` would lock in suggestion 2.

## Security and behaviour
- The only product change is the errno on an error path that already raised. The broker still fails closed, and there is no change in privileges or in uid/capability handling.
- `ps -ww` makes the "all rows are uid 10003" assertion stricter, because it now actually sees rows. It does not make the check weaker.
