# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 40ff: T-396 part 1 MERGED: sign-off blockers name the question instead of a raw ID; mobile coverage table scrolls with a hint (reviewer PASS, full CI green). B-4 (DB outage looks like logout) left.

- run 3a4d (2026-12-11T15:58Z): T-396 finished. B-4 fixed and merged (293e3ead): if the database goes down, the tender app now says "We can't reach the service right now, your work is safe" and retries, instead of showing the Sign in page. The first attempt turned every database error into "unavailable" and broke an existing test; the full suite caught it, the reviewer agreed, and the fix narrows the rule to real connection failures. Reviewer PASS, full backend suite green, 307 frontend tests.
