# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
**Priority update (run 080c, 2026-12-14T16:17Z; reversible):** T-477 slice 1 (honest '(aggregate £5m)'-style restatements unblocked, sign-less '(excess 5m)' leak closed) built, suite green, but reviewer CHANGES: one bracket-end leak lets 6 invented tail shapes export. Not merged; one-step fix in NEXT-T-477.md. Next: finish T-477, or Always-On scouting; T-448 waits on Q-26; T-385 waits on the Vishal stopwatch.
- **Scout round 23 (run 5ddd, T-478):** UK accountancy/payroll/tax back-office jobs checked, 15 candidates, 0 survivors; each already has a cheap AI tool or a free bundled fix. That angle looks exhausted. Report: state/ideas/T-478-scout.md.
- **T-477 merged (run 483d):** honest '(aggregate £5m)'-style restatements in tender answers no longer block, and the bracket leak the reviewer found is closed (0 new invented exports on 37k fresh probes; suite 14,817 passed, 0 failed). Small leftovers in T-480.
- **Bug hunt (run 5ddd, T-479):** full end-to-end suite 26/26 passing on main; no serious bugs, two small UI items queued (T-481).
- **Small UI fix merged (run 5ddd, T-481):** a signed-off pack no longer briefly shows Edit/Redraft/Check while loading; if loading fails the page says so and offers Retry.
- run 7657 (19:00Z): T-481 finished. Tender editor now shows a live word count and warns when an answer is over its limit (still saves; export stays blocked until trimmed). QA confirmed two flows the bug hunt could not: a new confirmed question with no draft blocks Check with a plain hint, and export after reopen+edit+re-sign carries the edited text. One low (misleading "Drafting is still running" export reason) filed as T-482.
