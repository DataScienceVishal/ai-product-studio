# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 4fb5 (20:30Z): T-480 merged. The claim checker now blocks mismatched brackets in a restated figure ("(cover £5m]. excess).") and continental-style figures like "£5.000.000" or "5,0m" that used to slip through. 0 new invented exports on 125k grid rows; honest UK figures unaffected. Small leftovers in T-483.
- run d5e3: T-483 (claim checker: '£5 000 000' / "£5'000'000"-style figures after 'excess' now block) built, full suite 15,016 passed 0 failed; reviewer found two stray-comma bypasses, first fixed, second ('£5, m') left with a one-line fix for the next run. Not merged yet.
- run 52c8: T-483 merged. The claim checker now catches the cited figure re-used under another label when written with space/apostrophe groups or a stray comma ('£5 000 000', "£5'000'000", '£5, m'). Reviewer probes: 0 invented leaks; full suite 15,112 passed, 0 failed. Small leftovers in T-484 (low).
- run 52c8: security pass T-485 on code merged today: PASS (no high/medium; no regex slowdowns, claim gate fails closed, server-side locks intact). One low filed as T-486.
- run 52c8: T-486 merged (eebc74f1): fixed the security pass's low finding, where an odd spelling of 'million' ('mıllıon') could lock a whole draft as unchecked. Suite 15,128 passed, 0 failed.
- T-487 scout round 24 (R&D tax narratives from Jira/git): no survivor. Novel already sells traced narratives to advisers; it is an annual job, so no subscription. UK finance/tax desk scouting is now fully exhausted (state/ideas/T-487-scout.md).
- T-488 bug hunt on today's merges: e2e 26/26, no high or medium bugs. T-489 merged (8fa8d6e0): the editor's word count now matches the server exactly, and if a pack is signed off in another tab, an unsaved edit is kept in a copyable box instead of failing again and again.
- run c94e: T-490 slice 1 built (export errors now plain English with no internal codes; accurate "no claim check has run yet" text; 3 new e2e checks for word limit, two-tab sign-off, signed-pack lockout). On branch, awaiting full tests + review.

- run fa06: T-490 slice 1 merged (88e1222c): export-blocked message now plain English (codes moved to a separate field), never-checked packs no longer say 'answers changed', 4 new e2e checks (limits, two-tab sign-off, lockout). All suites green (15170 backend, 549 vitest, 27/27 e2e).
- run 7222: T-490 slice 2 merged (bf5c6755): the three small review findings from slice 1 are fixed (error extras can no longer overwrite standard error fields; tests now match the plain-English export message). Backend 15,170 passed, 0 failed.

- run ab61 (T-490c): claim checker now reads '£5 mn/mln/Mio' as £5m and catches more spellings of a second figure. Not merged yet: the reviewer found a leak in the '£12 500' (space-grouped) reading twice, so that part is being dropped. Next run finishes and merges it. Also found: the full backend suite needs `RL_invariant=1` under xdist, or worker collection differs (reportlab PDF timestamps).

- run 9117 (04:05Z): T-490 finished. Slice 3 merged (aa7897f8): the tender claim checker now reads '£5 mn / mln / Mio' as £5m and catches more second figures in other roles (mn, MM, thousand, e6, odd separators). The '£12 500' space-grouped join was dropped after two review rounds found leaks; that spelling stays fail-closed as before. Reviewer PASS, full backend suite green.

- run 4c06 (04:40Z): T-443 slice 3 merged (c4296a78): when signing off, the attest box now offers up to 3 source notes already used in the pack as one-click fills, so repeated sources need no retyping (est. 1.5-2.5 min off a 9-question pack; not measured). Reviewer PASS, 554 frontend tests green.

- run 6791 (05:35Z): scout round 25 tried non-finance jobs that businesses pay for per unit (inventory reports, take-offs, EICRs, CV formatting, inspection reports, catalogue copy and others, in any market). No survivor: every job with a public price already has an AI tool undercutting it, and the jobs with no AI tool had no public price. That makes five empty desk-scout rounds in a row, so hourly runs have paused desk scouting (decision logged, reversible) and are putting the time into the tender product. Two weak leads (~50-55) are noted in state/ideas/T-491-scout.md.

- run 6791 (06:30Z): bug hunt on the tender product (T-492). End-to-end tests passed 27 of 27. It found one medium safety bug, now fixed and merged (07e95665): a claim of "£250 thousand" was accepted when the source said "£250 million", so a figure 1,000 times too big could reach an export. The bug predates this week's changes. The new sign-off note buttons and the export messages tested clean. Low leftovers are queued as T-493.

- run e4aa (T-292 slice 2): found and patched on a branch a real gate leak, where "We hold ISO 9001 [E-1] and we are insured." exported with the insurance claim unchecked (also "accredited", "certified"). The fix plus an opinion-cap over-count fix pass the full suite (15265 tests), but the reviewer found more credential words that still leak, so it is not merged yet. The next run finishes it (NEXT-T-292b.md).
