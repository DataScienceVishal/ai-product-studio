# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 3cd2: T-430 merged (broker restart loop now logs exit status and flags seccomp kills; core dumps off). Security found a pre-existing medium: the parse broker cannot kill its sandboxed workers, so the 45 s timeout is not enforced; a worker hijacked by a hostile document could hold upload slots. Not exposed (no live deploy). Queued as T-431.

- run 3cf2 (T-431, security MEDIUM fixed): the tender demo's parse broker now really enforces the 45 s wall clock under uid separation (before, every kill failed with EPERM, so a hostile document could hold an upload slot forever). Reviewer and security PASS after one fix round (the first fix could itself be frozen by a hostile worker). Full suite 13,750 tests green. Follow-up T-433 (low).
- run 3cd2: T-410 merged (claim-check speed tests now catch slowdowns reliably and no longer flake under load; test run leaves no stray process).

- run 4432: T-398 done. A database outage is now tested end to end (F3 running task, F4 reload shows 'try again' not Sign in); full e2e 21/21 green on main 603644cf. Found: a DB blip during drafting fails the task with a generic message instead of retrying (T-434, next priority) and the worker logs too loudly during outages (T-435).

- run 32cf (2026-12-12T19:08Z): T-434 (a database blip while a draft runs now self-heals instead of failing with "something went wrong") is built and its tests pass, but review returned CHANGES. Two real bugs were found before merge: a requeued extract could undo a confirmed checklist, and a requeued claim check could leave a pack stuck. The fix plan is written; next run finishes it. Nothing has been merged.
