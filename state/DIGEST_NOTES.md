# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run 670f (T-294): fix for invented insurance-cover and staff-count claims that pass the checker on main. Built and tested (full suite green), cuts those exports on the test grid from 35/72 to 0/72, but the reviewer found 22 other invented claims it would newly let through, so it is not merged. Fixes are written up for the next run. Main is unchanged.

- run 34fa (20:20-21:00Z) T-294 tender fail-closed holes: builder fixed the 12 named review rows (grid 0/72 invented exports, 24/24 honest, suite 5143 green), but the independent re-review found 1,454 invented claims that main blocks and the branch exports. Not merged; main is unchanged and still has the original holes. Next run continues from NEXT-T-294.md on the branch. No paid calls used.
- [studio] Old Azure key fully removed (your cleanup is complete). Your spot-check agreed with all 20 checked claims; the results now say owner spot-checked.
