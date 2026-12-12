# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 777a: T-434 done and merged (bfc52f09): a short database blip during a draft, extract or claim check now retries once after 3 s and finishes instead of showing 'something went wrong'; reviewer PASS, full backend and e2e suites green.
- run b568: T-435 and T-432 done and merged (e9747e2c): a database outage no longer floods the logs with a traceback every second, and a document that tries to break out of the parser sandbox (SIGSYS) is always logged, never hidden by the rate limit; reviewer PASS, full backend suite green (13667 passed).
- run b568: T-437 done (467d6eed): a slow document killed by the time limit now uses one log line, not two, so the rate limit hides less; reviewer PASS, full suite green.
- run 57bd: T-433 done (merged f02e1469): the document-parser sandbox can no longer kill the wrong process after a slow kill, and a broken killer setup is logged clearly; reviewer PASS after one fix, full backend suite green (13673 passed, 0 failed).
- run 57bd: T-438 done (merged ba4e26cf): closes the last case where the parser could trust output from a worker whose exit it never saw; reviewer PASS, full backend suite green (13675 passed, 0 failed).
- run 57bd: T-436 done (merged 62692cd0): when a draft or extract is retried after a database blip, the tokens from the first try are now counted on the task, and the budget settle is retried once; reviewer PASS, full backend suite green (13681 passed, 0 failed), frontend tests and build clean.
- T-439 merged (run 0bcb): a task that crashes after a requeue now keeps its billed tokens on the row; a DB blip while noting 'pack moved on' no longer fails a correct task; checklist shows an info note. Backend 13688 passed, 0 failed.
