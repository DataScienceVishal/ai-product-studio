# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 40ff: T-396 part 1 MERGED: sign-off blockers name the question instead of a raw ID; mobile coverage table scrolls with a hint (reviewer PASS, full CI green). B-4 (DB outage looks like logout) left.

- run 3a4d (2026-12-11T15:58Z): T-396 finished. B-4 fixed and merged (293e3ead): if the database goes down, the tender app now says "We can't reach the service right now, your work is safe" and retries, instead of showing the Sign in page. The first attempt turned every database error into "unavailable" and broke an existing test; the full suite caught it, the reviewer agreed, and the fix narrows the rule to real connection failures. Reviewer PASS, full backend suite green, 307 frontend tests.

- run 21a9: T-391 done. Tender product now has a sourced competitor table (gtm/COMPETITORS.md, 8 rows; BidWriter and Thornton & Lowe prices unverified) and fuller DRAFT Terms, a support-address placeholder and the AI deployment type in the privacy notice (merged 1bf13f82, reviewer PASS).

- run 21a9: T-389 full security gate on the tender product: CHANGES (0 High, 1 Medium, 4 Low; 7 of 8 sections PASS, pip/npm audit clean, 992 backend tests green, no cross-tenant read). Medium: draft saves have no rate limit/version cap (T-400). Nothing urgent, nothing deployed.
- run 21a9: T-387 done. Tender product has a private landing page at /welcome (noindex, not linked, no price; real screenshots of the fictional Harrowmere demo), merged 75e2f840 after reviewer PASS and full backend suite green (15,529 pass).
- 2026-12-11 run 20bb: T-399 merged. COMPETITORS.md now carries the recall caveat and attestation limits, and marks BidWriter and Thornton & Lowe prices as unverified (no public price available).
- run 21a9: T-388 done. The tender deploy path is built and reviewed (merged 5ce4dc08): manual-trigger deploy workflow, tender settings, parse worker in its own low-privilege user. Nothing created in Azure. Q-26 asks Vishal to approve a sample-data deploy (needs STUDIO_AZURE_APPROVED=yes).
- run 21a9: T-400 done. The security gate's one medium finding is fixed: draft saves are rate-limited and versions capped (merged 295f339a, full suite 13,492 pass, 0 fail). Tender G4 gaps left: stopwatch run (T-385), live deploy (Q-26), parse broker before real data (T-403), email and pricing (locked).
- run 21a9: T-400 done. The security gate's one medium finding is fixed: draft saves are rate-limited and versions capped (merged 295f339a, full suite 13,492 pass, 0 fail). Tender G4 gaps left: stopwatch run (T-385), live deploy (Q-26), parse broker before real data (T-403), email and pricing (locked).
- 2026-12-11 run 20bb: T-397 slice 1 merged. Seven low bugs from the bug hunt are fixed: failed-step banners show plain wording, too-long fields are named, packs from another tenant show no actions, Confirm can't send twice, an expired session explains itself, and upload messages are accurate.
- run 8bdd: T-403 parse broker (blocks go-live) built; app now runs with zero capabilities (full suite 13533 passed). Both gates caught a High in the first design (worker could reach other tenants' uploads via the shared-uid broker); fix round in progress on branch p/sme-council-tender-drafting/T-403. Not merged.
