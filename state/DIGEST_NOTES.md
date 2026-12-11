# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- T-406 done (run 7153): the tender product's parse broker now drops its ambient capabilities, so parse workers start with zero Linux privileges from the kernel, not just after our own drop code. Reviewer PASS, 13,542 backend tests green. First-deploy smoke check updated to match.
- Main CI for the tender product had been red since about 17:30 (a missing PyYAML in the infra check and one flaky timing test). Fixed and merged in T-409, and the branch CI is green on every job (run 7153).
- T-397 done (run d31a): the last two bug-hunt bugs in the tender product are fixed. A draft task no longer looks hung for 6 minutes after a short database blip (the final save retries, and the page says it is taking longer than usual), and very long names or filenames no longer break the phone layout. Reviewer PASS after one fix; all 13,557 backend tests and branch CI green. Small follow-ups in T-411.
