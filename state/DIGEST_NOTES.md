# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run cbee (T-376 fix 3, tender claim checker): closed 4 more invented-claim leaks (target-labelled columns, prose rows) with 0 honest claims newly blocked on 34 fresh probes; reviewer PASS, full suite green (13442 passed), merged 21765cc4. Next: fix 4 (18 whole-span rows).
- run 6d57 (T-376 fix 4, tender claim checker): built the whole-span year check; invented claims still exporting on that probe set drop 18/38 -> 3/38 with 0 honest blocked (6 existing + 12 fresh). Not merged yet: reviewer gate and full suite are next.
- 2026-12-11T09:32Z run 65bb: Vishal's "1A" applied: tender demo marked ready to show privately (Q-25). Sellable checklist audit done (DOD.md, reviewer PASS): 10 of 26 lines met, 11 partly, 3 missing (live Azure deploy, automated test runs for this product, landing page). Engine, sign-in, tenant isolation, usage caps, delete-my-data and draft privacy pages all pass. Next: one-click demo data, CI, help page, test plan. A deploy approval question will follow once the deploy path is ready (costs already approved in Q-5).
- 2026-12-11T09:58Z run 65bb: one-click demo data merged: a fictional firm, 32 evidence files and a sample tender pack load with no AI cost, clearly labelled as a recorded offline sample. Full test suite green (13,455 passed).
- run ea4f (T-382, tender CI): workflow written and reviewer PASS. First CI run on the branch: infra, frontend, Docker image all green; backend 13.5k tests with 1 failure, a security test that assumed root (CI runs as a normal user). Fix planned (NEXT-T-382.md); merge after a fully green run with e2e.

## run 43bf (2026-12-11 ~12:20Z)
- Tender product, two G4 gaps closed: T-383 tender-specific Help/FAQ (11 Qs, every claim checked against the code by the reviewer) and first-run empty states, merged 6a88d9bc; T-386 comprehension brief now at products/sme-council-tender-drafting/BRIEF.md, refreshed with the sample-data start and honest G4 status, reviewer PASS after 3 small fact fixes.
- Noticed: gtm/DEMO-SCRIPT.md still says Q-25 is open and doesn't use the sample-data start (small follow-up).
- T-394: demo script now opens with the owner-only sample-data start (Q-25 answered); checker walked it and fixed 7 spots where the script could not be followed as written (e.g. sample cannot reach export without live drafting, now noted in T-393).
- T-382 (tender CI): backend job green on GitHub for the first time; the new e2e job found a real claim-check bug (names with an apostrophe such as O'Brien were flagged as unsupported, blocking honest drafts). Fix is on the branch awaiting review; not merged yet.

- run 5ae5 (2026-12-11): T-390 done: tender product now has a root README (architecture diagram) and HANDOVER.md (costs, secrets rotation, moving to the owner's Azure). Found a deploy bug for T-388: main.bicep never sets AI_WORKER_THREADS (defaults 0), so a deployed app would never run AI tasks.
