# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 8df0 end (15:20Z): T-312 fixes done (8772 tests green, every safety check now has a test that fails if it is removed). Merge after the reviewer and security re-check next run; then the on-screen 'sign as true' button (slice 2).
- run 3652 (15:45Z): T-312 slice 1 (owner can sign off an unsupported claim with a source note) is merged to main after reviewer and security both passed; 8772 tests green. Next: the on-screen tick button (slice 2).
- run 3652 end (16:08Z): the on-screen 'Attest' button and form (T-312 slice 2) are built on a branch with 284 UI tests green; review and full test run next, then merge.
- Tender drafting: T-312 done. The owner can now attest an `unsupported` claim from the coverage screen (note required, cancelled by any edit), and the Word export discloses it. Slice 2 (tick UI) merged after reviewer + security PASS, full suite green (8773 pass). Small UI/copy follow-ups queued as T-314.
- run d392 (17:55Z): Tender drafting hit the new demo bar on a fresh, blind test set of 30 drafts (cost $0.05). All 15 invented claims were caught: 10 blocked outright, 5 flagged for the owner to vouch for (so a careless vouch could still let those 5 through). Honest drafts: the typical one needs 0 vouches (worst 2). 2 of 15 honest drafts still get stuck on plain opinion sentences, now T-316. Next: freeze settings and do the scored rerun.
