# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run a518: tender tool, T-255 merged (security L6+L7, reviewer PASS): error logs can no longer quote document or model text; deleting a pack or tender document now also deletes its cached AI output; the evidence "Remove" dialog, privacy notice and DATA.md now say documents go to Azure OpenAI and how long removed text is kept (90 days). Full suite 2466 backend + 257 frontend green. Of the T-248 security findings only L5 (sign-off authority, T-254) is left open.
- run 8f04: tender tool, T-254 merged (security L5, the last open T-248 finding; reviewer CHANGES then PASS): only the account owner can sign off; the Word export header now names the signing account's email beside the typed reviewer name; a pack that was ever signed off or exported can be deleted only by the owner (a reviewer-found reopen-then-delete hole is closed). Full suite 2473 backend + 260 frontend green. Small follow-ups in T-264.

## run a55f (2026-11-30 16:20-17:55Z)
- Tender drafting T-264 merged (fd9f99d3, reviewer PASS, backend 2476/1/2xf, vitest 262): a pack deleted mid-request now gives 404 not 500; "Reopen for edits" is owner-only (decision logged); the sign-off screen warns the owner that their email is printed in the exported file.
- T-260 (Word files no longer over-counted against the 60-page cap/daily quota; Retry-After on busy uploads; optional separate uid for the parse worker) is nearly done: one test-quality blocker left after re-review, handed off with NEXT-T-260.md on its branch.
