# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 8df0 end (15:20Z): T-312 fixes done (8772 tests green, every safety check now has a test that fails if it is removed). Merge after the reviewer and security re-check next run; then the on-screen 'sign as true' button (slice 2).
- run 3652 (15:45Z): T-312 slice 1 (owner can sign off an unsupported claim with a source note) is merged to main after reviewer and security both passed; 8772 tests green. Next: the on-screen tick button (slice 2).
- run 3652 end (16:08Z): the on-screen 'Attest' button and form (T-312 slice 2) are built on a branch with 284 UI tests green; review and full test run next, then merge.
- Tender drafting: T-312 done. The owner can now attest an `unsupported` claim from the coverage screen (note required, cancelled by any edit), and the Word export discloses it. Slice 2 (tick UI) merged after reviewer + security PASS, full suite green (8773 pass). Small UI/copy follow-ups queued as T-314.
