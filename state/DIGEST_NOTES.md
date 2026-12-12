# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 3cd2: T-430 merged (broker restart loop now logs exit status and flags seccomp kills; core dumps off). Security found a pre-existing medium: the parse broker cannot kill its sandboxed workers, so the 45 s timeout is not enforced; a worker hijacked by a hostile document could hold upload slots. Not exposed (no live deploy). Queued as T-431.
