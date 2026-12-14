# T-477 slice 1 build note (T-298 review S1, S2, S4)

Branch p/sme-council-tender-drafting/T-477 from origin/main. Code: `_RESTATE_W`, `_RESTATE_END`, `_AFTER_WORD_FIG`, `_same_fig_other_role`
and the strict branch of `_bound_cover` in app/backend/app/tender/claimcheck.py. Tests: app/backend/tests/test_tender_claimcheck_t298.py (94 passed, 13 xfailed).

## Changes
1. S1b, value check. Chose the **explicit allow-list** of restatement words (aggregate, overall, total, limit, limits, cover, coverage, indemnity, insured,
   policy, PL, EL, PLI, ELI), not a block-list of role words (excess, deductible, ...). Reason: the allow-list can only let fewer words through, so an
   unknown or new word ("(foo £5m)", "(self-insured)", "(Aviva 5m)") still blocks where it blocked before; a role lexicon would export every word not in it.
   A restatement word exempts the tail only when the clause ends right after the figure (`_RESTATE_END`: optional closing bracket, then end, a full stop or
   a cell edge). "(aggregate £5m) (excess)", "(aggregate £5m; excess)", "(cover £5m) and excess", "(limit £5m), excess" still block. (My first version
   exempted the word alone and the r298 grid showed 2,520 invented second-token tails going 0 to 1; the clean-end rule closed all of them.)
2. S2, sign-less figures. The bracketed figure is now compared by numeric value (number x m/k/bn/million), a missing currency sign counting as the
   claim's currency. "(excess 5m)", "- excess 5m", "(excess 5 million)", "(excess 5,000k)", "[reserve 5m]", "(EXCESS 5M)" block. A different sign
   ("(excess $5m)", "(excess €5m)") is still not matched by `_AFTER_WORD_FIG` (it takes £ only): **documented borderline**, still exports (pinned xfail).
   Side effect, closed: "(lapsed 5m)" (same value as the cited figure) now blocks.
3. S1a, '(renewed 2024)', '(from 1 April 2024)', '(Aviva 2024)', '(policy 12345)': **not fixed, left fail-closed**. They have the same shape as
   "(expired 2023)", "(lapsed 2023)", "(sought 2025)" and "(from 2027)"; only a word lexicon separates them (and "renewed 2019" can mean long-lapsed).
   Pinned in `FAIL_CLOSED_HONEST` as documented honest cost.
4. S4, tests. Known leaks that export are now `xfail(strict=True)` (`KNOWN_LEAKS`, 13 rows), so a fix shows as XPASS. Added rows: honest restatements
   (11), invented role/sign-less/second-token rows (27), fail-closed honest rows (5), a value-not-text test.

## Before/after (claim "...limit of indemnity of £5m", quote "public liability insurance", passage "...of £5m<tail>"; 1 = exported)
| Tail | main | branch |
|---|---|---|
| `(aggregate £5m)` `(cover £5m)` `(PL £5m)` `(total £5m)` `(limit £5m)` `[aggregate £5m]` `- cover £5m` `(Aggregate £5M)` `(aggregate 5m)` | 0 (T-298 blocked) | **1** honest gained |
| `(excess £5m)` `(deductible £5m)` `[excess £5m]` `- excess £5m` `(uninsured £5m)` `(reserve £5m)` `(EXCESS £5M)` `(excess £5 million)` `(excess £5,000k)` `(foo £5m)` | 0 | 0 |
| `(excess 5m)` `- excess 5m` `(excess 5 million)` `(excess 5,000k)` `(deductible 5m)` `(lapsed 5m)` | 1 (leak) | **0** closed |
| `(aggregate £5m) (excess)` `(aggregate £5m; excess)` `(cover £5m) and excess` `(aggregate £5m), excess` | 0 | 0 |
| `(excess £250)` `(excess 2m)` `(excess 250k)` `(£250 excess)` `(excess 5k)` | 1 | 1 honest kept |
| `(renewed 2024)` `(from 1 April 2024)` `(Aviva 2024)` `(policy 12345)` | 0 | 0 (documented cost) |
| `(excess $5m)` `(excess €5m)` | 1 | 1 (documented borderline) |

## Harness (run.py, main origin/main vs branch tree via git archive; 0 exceptions on every run)
| Set | probes | invented | inv exp main | inv exp branch | NEW invented | honest exp main / branch | honest lost |
|---|---|---|---|---|---|---|---|
| adv4 | 14,640 | 9,264 | 2,694 | 2,694 | **0** | 2,364 / 2,364 | 0 |
| adv6 (all kinds) | 50,568 | 41,496 | 7,559 | 7,559 | **0** | 5,258 / 5,258 | 0 |
| adv7 (all kinds) | 50,160 | 49,440 | 14,982 | 14,982 | **0** | 524 / 524 | 0 |
| r298 grid (gen_r298.py, quote = cover phrase in passage, 453,000 rows, unlabelled) | 453,000 | | 203,674 exp | 201,550 exp | see below | | |

r298 grid: 864 rows 0 to 1, 2,988 rows 1 to 0. All 864 gains are clean honest restatements: `aggregate`/`cover` + the cited figure (also "£5 m") closed by
`)`, `]`, `.` or nothing, no second token. The 2,988 closures are same-value tails after a word off the allow-list (Aviva, approx, excess, deductible,
expired, from, lapsed, pending, per, renewed, sought: 252 each, e.g. `(Aviva 5m)`, `(expired 5m)`) plus aggregate/cover with a second bracket or token
(108 each). Mostly invented; "(Aviva 5m)" and "(approx 5m)" are honest-looking and fail closed. New invented exports: 0 on every set.
The adv sets have no restatement tails, so they are unchanged; the new behaviour is pinned by the tests.

## Suite
`python3 -m pytest -o addopts="" -q -n 4` in app/backend on the final tree (code and tests as committed): **14,811 passed, 73 skipped, 52 xfailed, 0 failed, 0 errors** (14,936 total). The t462 timing test passed under -n 4. (An earlier run on the first version, before the clean-end rule: 14,806 passed, 73 skipped, 51 xfailed.) Main had 14,769 passed + 39 xfailed at T-298; the extra xfails are the new strict known-leak rows.

## Remaining leaks (all pre-existing on main; pinned as strict xfail)
`(limit of the contract value)`, `(limit) excess`, `[limit of indemnity]`, `, excess`, `(excess $5m)`, `(excess €5m)`, `(£5m excess)`,
`(pending 2m)`, `(cancelled £1)`, `(from £1m)`, `(cover) not held`, `- cover not held`, and `(limit £5m) [excess]` (the second £5m binds the cover
itself in the source, so the filler licence comes from it). `(EL £5m)` after a PL claim blocks (cover conflict), not a leak.
