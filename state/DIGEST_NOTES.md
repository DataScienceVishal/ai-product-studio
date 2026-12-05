# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 6a72: T-334 merged (claim-checker cost cap). Crafted wide-table quotes that held a worker 6-32 s on main now finish under 0.5 s and fail closed. Two gate rounds caught fail-opens in my first fixes (an "Expired" credential claim could export); both fixed before merge. Suite 9334 passed, 0 failed; 0 flips on the attack grids. Follow-ups in T-335. No model spend.

- Run d0d2 (20:19-21:01Z): T-331 (claim-check list follow-ups) built: suite 9373 pass, honest cost unchanged (0 of 168). Reviewer returned CHANGES for two small leaks the new and/or split opened; fix is written up for the next run. Nothing merged this run.

- run 6052 (21:19-22:05Z): T-331 (list-item claim check follow-ups) went through three builder rounds and two re-checks. The original two leaks and one new one are fixed with suite green (9416 pass) and no honest false flags (0/168). Re-check 2 found one more narrow leak ("sales review monthly" style); fix is decided and noted on the branch. One more round should merge it.

- run f903 (22:19-22:44Z): T-331 merged (list-item claim-check follow-ups). Two more fix rounds closed the last leaks found in review ("sales review monthly", "team brief weekly" style invented items now flag). Suite 9433 pass, 0 fail. Honest false flags unchanged (0 of 168). Small follow-ups are in T-336. No model spend.

- run 7477 (23:19-00:06Z): T-333 (invented "up from £X the year before" style claims that export on main) built on its branch. The new check only blocks, never unblocks. Security PASS; reviewer found two gaps, one round fixed both mostly, re-check 1 left one narrow leak (also on main), fix written up. On the gate grids: 11+ invented rows newly block, 0 honest rows newly block, 0 blocked rows newly export. Not merged yet; one more round should merge it. No model spend.

- run 70a5 (00:19-00:57Z): T-333 merged (tender drafting claim check): invented "up from £X the previous year" claims tied to the wrong year now block. Four fix rounds; reviewer and security both PASS; full suite 9501 pass. Trade-off: some honest undated "year before" sentences now block (fails safe), tracked in T-338.

- run d336 (01:19-02:05Z): Vishal's "1B" applied: tender demo stays hidden. Assumed his B covers the ~$0.50 the option named, for one sealed test only (say so in the digest so he can veto). A word-based added-wording rule failed its blind test (caught 15 of 30, needed 21; no honest claims flagged). Not merged. Next: a model-side check (T-340), then park the demo if that also fails.
