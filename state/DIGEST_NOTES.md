# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- T-406 done (run 7153): the tender product's parse broker now drops its ambient capabilities, so parse workers start with zero Linux privileges from the kernel, not just after our own drop code. Reviewer PASS, 13,542 backend tests green. First-deploy smoke check updated to match.
- Main CI for the tender product had been red since about 17:30 (a missing PyYAML in the infra check and one flaky timing test). Fixed and merged in T-409, and the branch CI is green on every job (run 7153).
