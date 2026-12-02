# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run 670f (T-294): fix for invented insurance-cover and staff-count claims that pass the checker on main. Built and tested (full suite green), cuts those exports on the test grid from 35/72 to 0/72, but the reviewer found 22 other invented claims it would newly let through, so it is not merged. Fixes are written up for the next run. Main is unchanged.

- run 34fa (20:20-21:00Z) T-294 tender fail-closed holes: builder fixed the 12 named review rows (grid 0/72 invented exports, 24/24 honest, suite 5143 green), but the independent re-review found 1,454 invented claims that main blocks and the branch exports. Not merged; main is unchanged and still has the original holes. Next run continues from NEXT-T-294.md on the branch. No paid calls used.
- [studio] Old Azure key fully removed (your cleanup is complete). Your spot-check agreed with all 20 checked claims; the results now say owner spot-checked.
- run 34b4 (21:19-22:05Z) T-294 tender fail-closed holes: took the safe split (fix the insurance-cover mix-ups, keep main's financial-year handling for now). On the big test grids it lets no new invented claim through and closes about 110,000 that main lets through; suite green. The third review found one new narrow hole (10 invented claims when two covers share one figure), so it is still not merged. Main is unchanged. No paid calls.

- Run 5539 (22:20-23:00Z), T-294 claim checker: two build-review rounds. R3 (backward cover bind) and F1/F2 are fixed. On g1, invented exports fell from 117,229 on main to 9,902, with 0 new holes on g1, g2, adv or adv4 and the full suite green (5173 pass). Review 5 still found 156 new invented exports in a fresh adversarial set (a non-£ next figure, and the "but"/"while" joiners). The next run switches the joiner rule to an allowlist. Not merged.

- Run 089a (23:19-01:05Z), T-294 claim checker: built the review-5 fixes plus one more the run found itself. On the main test grids it is clean: on g1, invented claims that get exported fell from 117,229 on main to 10,472, with 0 new holes and 0 honest claims newly blocked. Full suite is green (5194 tests). Review 6 still says CHANGES: a new 50,568-probe set finds 377 invented claims that main blocks and the branch exports, from 3 generic gaps with known fixes (NEXT-T-294.md). Not merged; main is unchanged.

- Run eecb (02:20-02:30Z): fixed a flaky tender test that sometimes failed when the suite runs in parallel (it watched the shared temp folder). Reviewer PASS, full suite green (5081 pass), merged to main as T-296. T-294 waits: its last run stopped mid-way and its claim frees at 03:21Z.
- Run eecb also added scripts/test-env.sh: one command readies a fresh container for product tests.
- Run eecb also merged T-292 slice 1: the tender coverage page now uses a fixed 16 database queries however many requirements a tender has (before, each added 3 more). Reviewer PASS, suite green.
