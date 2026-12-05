# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 6a72: T-334 merged (claim-checker cost cap). Crafted wide-table quotes that held a worker 6-32 s on main now finish under 0.5 s and fail closed. Two gate rounds caught fail-opens in my first fixes (an "Expired" credential claim could export); both fixed before merge. Suite 9334 passed, 0 failed; 0 flips on the attack grids. Follow-ups in T-335. No model spend.

- Run d0d2 (20:19-21:01Z): T-331 (claim-check list follow-ups) built: suite 9373 pass, honest cost unchanged (0 of 168). Reviewer returned CHANGES for two small leaks the new and/or split opened; fix is written up for the next run. Nothing merged this run.

- run 6052 (21:19-22:05Z): T-331 (list-item claim check follow-ups) went through three builder rounds and two re-checks. The original two leaks and one new one are fixed with suite green (9416 pass) and no honest false flags (0/168). Re-check 2 found one more narrow leak ("sales review monthly" style); fix is decided and noted on the branch. One more round should merge it.

- run f903 (22:19-22:44Z): T-331 merged (list-item claim-check follow-ups). Two more fix rounds closed the last leaks found in review ("sales review monthly", "team brief weekly" style invented items now flag). Suite 9433 pass, 0 fail. Honest false flags unchanged (0 of 168). Small follow-ups are in T-336. No model spend.

- run 7477 (23:19-00:06Z): T-333 (invented "up from £X the year before" style claims that export on main) built on its branch. The new check only blocks, never unblocks. Security PASS; reviewer found two gaps, one round fixed both mostly, re-check 1 left one narrow leak (also on main), fix written up. On the gate grids: 11+ invented rows newly block, 0 honest rows newly block, 0 blocked rows newly export. Not merged yet; one more round should merge it. No model spend.

- run 70a5 (00:19-00:57Z): T-333 merged (tender drafting claim check): invented "up from £X the previous year" claims tied to the wrong year now block. Four fix rounds; reviewer and security both PASS; full suite 9501 pass. Trade-off: some honest undated "year before" sentences now block (fails safe), tracked in T-338.

- run d336 (01:19-02:05Z): Vishal's "1B" applied: tender demo stays hidden. Assumed his B covers the ~$0.50 the option named, for one sealed test only (say so in the digest so he can veto). A word-based added-wording rule failed its blind test (caught 15 of 30, needed 21; no honest claims flagged). Not merged. Next: a model-side check (T-340), then park the demo if that also fails.

- run 6bfe (02:19-03:05Z): T-340 model-side added-wording check. New prompt v4 FAILED its blind test (60 items, written blind in an isolated worktree): added wording 30/30 caught, but honest false flags 5/30 (bar 3). The current v2 checker on the same set: 30/30 caught, 3/30 honest flags, so single-claim added wording is already caught; the gap is in full multi-claim drafts. v4 stays switched off. Spend $0.136 of the $0.50 Q-23 money (own ledger, eval/ledger_q23.jsonl). Q-24 queued (A: one more test inside full drafts with the ~$0.36 left, recommended). Reviewer PASS on the tooling; suite 9539 pass, 0 fail.

- run 53c1 (03:19-): T-342 merged: each eval money ledger now only works with its own approval (Q-19 or Q-23), and the finished Q-23 test group is closed in code, so no further model spend is possible until a new yes (Q-24). Reviewer PASS, suite 9525 pass. No model spend.
- run 53c1: T-338 merged (tender claim check): invented "rose from £X in FY2024 to £Y in FY2025" style claims with the wrong direction or year now block for UK fiscal-year spellings (FY24/25, FY-24, 2024/25), as calendar years already did. One fix round; reviewer and security PASS; suite 9752 pass, 0 fail on the merged tree. No model spend. Q-24 (T-341 spend) still waits for Vishal.
- 2026-12-05T04:52Z run 2193: T-344 merged to main (ebb2258c). The claim checker now sees through bold, backticks, zero-width characters, fullwidth letters and Greek/Cyrillic look-alikes when checking "up from X in year Y" claims, and reads direction from "fiscal 2024 to £X" forms. On a 2,720-row grid: 615 more invented claims blocked, 0 honest plain claims newly blocked, 0 claims that blocked before now export. Leftovers in T-345. No model spend.

- 2026-12-05T06:00Z run 0c5c: T-304 (checker blocks invented 'rose/doubled to £X' on a single cited figure, and year claims backed by Forecast/budget/H1 rows) built: 946 invented grid rows newly blocked, 0 leaks, suite 9915 pass. Reviewer CHANGES: it also blocks some honest two-year trend claims (prose pairs, year-column tables, '(2023: £X)'). Round 1 queued; not merged.

- 2026-12-05T07:00Z run be89: T-304 (checker trend claims) is not merged yet. Honest trend sentences that main wrongly blocked now pass on the branch (6/6 reviewer rows, 74 grid rows), with the suite green (9969 pass), but the reviewer found 11 new invented phrasings that slip through. Round 3 is planned with stricter allow-list rules.

- run 711a (07:20-08:00Z): T-304 tender checker. Round 3 failed review (18 new invented wordings slipped through), so the planned scope cut went in: the checker now only trusts two narrow shapes ("£2.97m (2023: £2.41m)" and clean past-year tables). 107 attack rows: 0 invented slip-throughs; full suite 10038 pass 0 fail. Cost: some honest "X in 2023 and Y in 2024" sentences now need firm input again. Awaiting reviewer re-check 4 before merge.
