Verdict: CHANGES

# T-272 review: parse worker reads the upload from stdin; "section N" labels

Branch `p/sme-council-tender-drafting/T-272`, head `5996fab825c8b3e19f8b501ab5f8c2cf40d63556`, diffed against `origin/main`
(`git diff origin/main...5996fab8`: 12 files, +266/-120). Reviewer: `reviewer` (opus), 2026-12-01.

## Summary

The fd handoff itself is correct and well built. I checked it with real processes, not only mocks: the worker gets
exactly fds 0, 1 and 2; fd 0 is the anonymous file, O_RDONLY, at offset 0, and writing to it fails with EBADF; it has
uid 10002, no supplementary groups and cwd `/`; and pypdf, python-docx and zipfile all parse from it under a
setuid+setgid-only bounding set. Timeouts, the output cap, rlimits, `env={}` and the never-500 contract are unchanged.
The label change is additive for API consumers (`page_label` is a new field, and the frontend treats it as optional).
The tests are good, and 10 of the 11 new or changed tests fail on main's code.

It is CHANGES for one reason. The new SECURITY.md paragraph says the change "also closes the T-267 review finding" that
same-uid workers can read each other's input. It does not. I showed that a second worker running as the same uid
10002 can read the first worker's memory through `/proc/<pid>/mem`, and that memory holds the other tenant's upload. In
the default mode (no uid switch) it can also open `/proc/<pid>/fd/0`, which is a path. The behaviour is the same as on
main, so this is not a regression, but the docs now claim more than the code does. Either a small worker fix or a
reworded sentence clears it (see C1).

## Evidence

| Check | Command | Result |
|---|---|---|
| Backend, full suite on the exact head | `cd products/sme-council-tender-drafting/app/backend && env -u AZURE_OPENAI_API_KEY -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_DEPLOYMENT -u AZURE_OPENAI_DEPLOYMENT_MINI -u OPENAI_API_KEY -u ANTHROPIC_API_KEY TEST_DATABASE_URL=.../rev272 /tmp/v311/bin/python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` (Python 3.11.18, local Postgres) | **3520 passed, 1 skipped, 8 xfailed, 0 failed** in 530 s. Same as the builder. The one skip is `test_spa.py:166` (frontend not built). The 8 xfails are the known claimcheck limits. |
| Frontend types | `npx tsc -b` | clean |
| Frontend tests | `npx vitest run` | **265 passed (265)**, 7 files |
| Do the new tests fail on main? | main worktree with the branch's `test_tender_ingest.py` and `test_tender_export.py` | **10 failed, 4 passed.** The 4 that pass are `test_parse_works_for_each_kind_from_the_descriptor[pdf,docx,txt]` (regression guards, expected to pass on both) and the unchanged `..._pieces` test. `test_worker_process_sees_no_upload_path` fails on main as it should. |
| Real-uid probe, full caps (root, `PARSE_WORKER_UID=10002`) | `run_worker` for txt, pdf and docx | all three ok |
| Real-uid probe, `setpriv --bounding-set=-all,+setuid,+setgid --inh-caps=-all` | same | all three ok, so CAP_CHOWN and CAP_DAC_OVERRIDE are not needed |
| Real-uid probe, CAP_SETGID only | same | `PermissionError`; each of the three returns `parse_failed`, and the log line names CAP_SETUID and CAP_SETGID (fails closed) |
| What the worker sees (stand-in worker, uid switch, parent holding 3 extra open files) | `/proc/self/fd`, `fcntl(0)`, `lseek(0)`, `os.write(0)` | fds `0 -> /tmp/#688207 (deleted)`, `1 -> pipe`, `2 -> /dev/null`, nothing else; access mode O_RDONLY; offset 0; write gives EBADF; uid 10002; groups `[]`; cwd `/` |
| Sibling worker, uid switch, via `/proc/<B>/fd/0` | worker A opens worker B's stdin by its proc link | `readlink` works, `open` gives **EACCES** (the inode is 0600 and owned by the app uid). Good. |
| Sibling worker, uid switch, via `/proc/<B>/mem` | worker A scans B's rw mappings | **readable, and the upload text was found.** With `prctl(PR_SET_DUMPABLE, 0)` in B: EACCES. |
| Sibling, default mode (worker uid = app uid) | `setpriv --reuid=10001`, worker opens `/proc/<sibling>/fd/0` and `/proc/<app>/fd/N` | **both readable** (same uid as the file owner) |

## Critical issues

**C1. SECURITY.md says the change closes the same-uid finding; it does not (docs do not match behaviour).**
`app/SECURITY.md:1165`: "No path to an in-flight upload exists for the worker or for another tenant's request, which also
closes the T-267 review finding about a shared temp directory."

- With `PARSE_WORKER_UID` set, a worker cannot reopen another worker's input. I confirmed the EACCES. But
  each worker is dumpable after `execve`, because ruid == euid, so the kernel resets dumpable to 1. A worker that a
  hostile file has compromised can therefore read a sibling worker's memory through `/proc/<pid>/mem`, and that memory
  holds the other tenant's upload bytes and parsed text. I reproduced this with a real `run_worker` input and two
  uid-10002 processes. It needs two parses at once: `parse_workers=2` (allowed, `config.py:43`) or more than one
  uvicorn worker. The defaults are 1 and 1, which is why this is Low/Medium and not High.
- Without the uid switch (the default), the worker runs as the app uid and owns the inode. It can open
  `/proc/<sibling>/fd/0` and the app's `/proc/<app pid>/fd/N`, both of which are paths to in-flight uploads. This is the
  known L4 posture (it can also read the app's environ), but the new sentence says no path exists.
- This matters because T-267 asked for docs that match behaviour exactly. A security doc that marks an isolation
  finding closed will lead the deploy task to drop it from the list.
- **Fix (pick one, preferably both):**
  1. In `parse_worker.py`, before reading stdin (at the top of `set_limits()` or of `main`), make the process
     non-dumpable: `import ctypes; ctypes.CDLL(None, use_errno=True).prctl(4, 0, 0, 0, 0)` (`PR_SET_DUMPABLE`=4). Check the
     return value and treat failure as best effort or as `parse_failed`; I'd fail closed when a uid switch is configured.
     ctypes is in the standard library, so the "stdlib + pypdf + python-docx" rule holds. In my probe this blocked
     `/proc/<pid>/mem` from a same-uid sibling. It also makes `/proc/<pid>/fd` root-owned, which closes the fd route for
     a sibling. Add a test that a stand-in worker reports `/proc/self/status`-derived dumpable 0, or that a second
     process of the same uid gets EACCES on `/proc/<pid>/mem` (skip it when not on Linux).
  2. Reword the sentence to say what is true: "With `PARSE_WORKER_UID` set, no worker can open another request's input
     by path (the anonymous inode is 0600 and owned by the app uid). Without it, the worker shares the app's uid and can
     open in-flight inputs through `/proc/<pid>/fd`, as it can read the app's environ (L4)." If you skip fix 1, also
     keep "same-uid workers can read each other's memory" on the deploy-task list next to `unshare -n`.

## Suggestions (not blocking)

- **S1. Stale "page N" wording.** `app/SECURITY.md:1163` still says "Evidence citations say 'page N' by stored piece", and
  `DESIGN.md:86` still says "a later frontend task may label non-PDF references 'section N'" and calls the export column
  "the export's page column". After this branch, the passages API, the draft screen and the export say "section N" for
  Word and text. Update both lines, and list `text_block` among the `page_mode` values, because txt stores it.
- **S2. `DESIGN.md:85`** still says "The input is a temporary file". Make it "an anonymous temporary file passed as stdin
  (see the bullet below)" so the sandbox bullet does not suggest a path.
- **S3. Inconsistent `None` handling.** `export.location_label(None, ...)` gives a bare number, the "page" style, while the
  passages route gives `"section"` for anything that is not `pdf_page`, including None. `page_mode` is NOT NULL
  (`tender_models.py:54`), so this cannot happen today. Still, pick one rule (treat as "not pdf_page") so the two
  surfaces cannot disagree if a `Rows` is ever built without `page_modes`.
- **S4. Test strength.** `test_worker_process_sees_no_upload_path` collects the fd table but only checks entries that
  contain "tender-parse". Assert that the fd set is exactly `{0, 1, 2}` (plus the listdir fd), so a future
  `close_fds=False` or `pass_fds` change is caught. `test_worker_uid_needs_no_chown` removes `user/group/extra_groups`
  before calling the real Popen, so it never runs the switch. That is fine for CI, but say in the build note that the
  real-uid probe is the evidence, as here.
- **S5. Fallback path.** When `/proc` is missing, `_open_input` passes the read-write descriptor. The worker can then write
  its own upload, which is harmless but contradicts "read-only" in SECURITY.md. Add "(read-write in that fallback)".
- **S6. Left out by the builder, agreed:** the requirement source quote "(page N)" and `/evidence/search` results do
  not carry a label yet. Track these as a small follow-up so every surface uses one vocabulary.

## Correctness notes (checked, fine)

- Offset: `_open_input` reopens through `/proc/self/fd/N`, which creates a new open file description at offset 0. The
  fallback does `seek(0)`. The parent never reads the shared description afterwards.
- No fd leak: `Popen` keeps `close_fds=True` (the default). I verified only 0, 1 and 2 reach the worker.
- Seekability: the worker's stdin is always a regular file, so `sys.stdin.buffer` is seekable. `parse_docx` does
  `seek(0)` between `check_zip` and `docx.Document`, which is needed because ZipFile leaves the position at the end.
- Errors: a failure to create the file, `Popen` OSError/ValueError and TimeoutExpired all give `parse_failed`, never a
  500. `with _open_input(...)` closes the file on every path, and the inode is freed when the worker exits.
- Label: `page_label` is a new key, so existing consumers are unaffected. The renamed export header ("Page or section")
  and the "section 1" cell text are intended visible changes, and the test is updated.

## Re-review (93f807b7)

Verdict: PASS

Scope: `git diff 5996fab8..93f807b7`. This adds `make_undumpable()` in `parse_worker.py`, called first inside `main`'s
try block, so a refusal becomes `parse_failed`. It also updates the SECURITY.md and DESIGN.md wording and adds two tests.

**C1 is closed.**
- **Two concurrent parses, with the uid switch.** I ran the probe as root. The victim imports the real
  `parse_worker.make_undumpable`, reads its stdin and holds it. The attacker runs as the same uid 10002. Both
  `/proc/<B>/mem` and `/proc/<B>/fd/0` gave **EACCES**. Before the fix, the attacker read the memory and found the upload.
- **Two concurrent parses, default mode.** I repeated the probe with the app running as uid 10001 under
  `setpriv --reuid=10001` and no uid switch. Both `/proc/<B>/mem` and `/proc/<B>/fd/0` gave **EACCES**.
- **Real parses still work.** Under `setpriv --bounding-set=-all,+setuid,+setgid --inh-caps=-all` with
  `PARSE_WORKER_UID=10002`, txt, pdf and docx all parse ok through `run_worker`, so prctl works under the reduced caps.
- **The docs now match the behaviour.** The new SECURITY.md:1165 text says what is and is not closed, and it keeps
  the app's own `/proc` as the known L4 exposure in default mode. The SECURITY.md:1163 and DESIGN.md:85-86 wording is
  fixed, and the `page_mode` list now includes `text_block`.

**Full backend suite** on head `93f807b78485756d5c849bd52b42b6f7429b755d`, using the same command as above with the
model keys unset: **3522 passed, 1 skipped (`test_spa.py:166`), 8 xfailed, 0 failed** in 524 s. That matches the builder.

**Do the new tests fail without the fix?** I checked in a worktree of 93f807b7:
- With the `make_undumpable()` call removed from `main`, `test_worker_main_calls_make_undumpable_first_and_fails_closed`
  **fails**, as it should.
- With `make_undumpable()` turned into a no-op, `test_worker_is_not_dumpable_while_it_reads_the_upload` **still
  passes** here. The suite runs as root, and `/proc/self` is root-owned for a root process whether or not it is
  dumpable, so the `maps_owner == 0` assertion means nothing when the tests run as root. It does mean something as a
  non-root user, as in CI. Not blocking, because the call-order test and my real-process probe cover the fix.

Suggestions (not blocking):
- In the probe test, assert `ctypes.CDLL(None).prctl(3, 0, 0, 0, 0) == 0` (`PR_GET_DUMPABLE`), which holds for any uid.
- Remove the unused `dump`, `ppid_mem` and `self_mem` lines from the probe script.
