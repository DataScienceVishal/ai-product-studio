# T-317d review: day-digit blanking + prior-year exception (S315-01)

Branch `p/sme-council-tender-drafting/T-317d`, reviewed at code head **9bc2d139**, against `main`. That head includes the
builder's fix for the T-317d security finding (adjacent "from X the year before" plus a same-column check). Reviewer gate.

## Verdict: CHANGES

The honest S315-01 claim exports, and every earlier attack set is unchanged. But my own attack rows flip **10 invented claims
from block to export**: 8 in the header-date blanking and 2 in the prior-year exception. The bar says any such flip means CHANGES.

## Evidence

Worktrees are under the session scratchpad. Venv /tmp/claude-0/V, py3.13, Postgres 16.

| check | command | result |
|---|---|---|
| new tests | `pytest -q -o addopts="" tests/test_tender_claimcheck_t317d.py` | all pass (35 at the first head, 39 at 9bc2d139) |
| full suite, first head 9793dde2 | `python -m pytest -q -n 4 -o addopts=""` in app/backend | 9361 passed, 2 skipped, 46 xfailed, 0 failed (520 s). Matches the build note (9326 + 35). |
| full suite, 9bc2d139 | same | 9365 passed, 2 skipped, 46 xfailed, 0 failed (445 s): 9361 + 4 new rows |
| T-293e-attack.py | `python -I reviews/T-293e-attack.py <backend>`, main vs branch, `diff` | 187 rows, identical |
| T-309-probe.py | same | 300 rows, identical |
| T-317c-attack.py | same | identical apart from timing lines |
| T-317 security probe (branch T-317) | `run(tests, main)` vs `run(tests, branch)` with that branch's test file | 47 cases, 0 flips |
| T-317-attack.py (branch T-317) | main vs branch | 51 rows, 0 changed outcomes |
| own attack, `reviews/T-317d-attack.py` | `python -I reviews/T-317d-attack.py <branch tests> <main backend> <branch backend>` | 59 rows, 14 flips: **10 invented rows to export** (H14 is mislabelled INV, see below), 4 honest rows to export (P3, P22, P23, H14) |

At the first head (9793dde2), my rows P1, P8, P9, P11, P15, P16 and P21 also leaked: "from 91 councils / 91 contracts / 91
agencies ... the year before". The prior-year cue then matched anywhere in the claim. Commit 9bc2d139 fixed all seven, and they
block now.

### Own attack table at 9bc2d139 (BLOCK = export refused)

H14 is honest. The header there is "Financial year to 31 Mar" and the claim says "year to 31 Mar", so its flip is a good one.
"pre-existing leak" means the row exports on main too.

| id | kind | main | branch | note | claim |
| P1 | INV | BLOCK | BLOCK |  | In 2026 we won work from 91 councils, more than the year before [E-2]. |
| P2 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m, up from £2.97m the year before [E-2]. |
| P3 | HON | BLOCK | export | flip | Our turnover in 2025 was £3.41m, up from £2.97m the year before [E-2]. |
| P4 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m, up from £3.41m the year before, and we had 91 staff [E-2]. |
| P5 | HON | BLOCK | BLOCK |  | In 2026 we had 100 employees, up from 91 the year before [E-2]. |
| P6 | INV | BLOCK | BLOCK |  | In 2026 we had 91 employees, up from 100 the year before [E-2]. |
| P7 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.41m, up from £3.41m the year before [E-2]. |
| P8 | INV | BLOCK | BLOCK |  | In 2026 our income from £3.41m of council work grew faster than the year before [E-2]. |
| P9 | INV | BLOCK | BLOCK |  | In 2026 we earned £3.82m from 91 contracts, more than the year before [E-2]. |
| P10 | INV | BLOCK | BLOCK |  | In 2026 turnover rose from £3.41m. The year before, we hired 91 people [E-2]. |
| P11 | INV | BLOCK | BLOCK |  | In 2026 we hired from 91 agencies; turnover was £3.82m, as in the previous year [E-2]. |
| P12 | INV | BLOCK | BLOCK |  | Our turnover in 2025 was £3.41m, up from £3.82m the year before [E-2]. |
| P13 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m, up from £2.97m last year [E-2]. |
| P14 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2]. |
| P15 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, from 91 contracts, up on the year before [E-2]. |
| P16 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, drawn from £3.41m of council work, unlike the previous year [E-2]. |
| P17 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.41m, up from £3.41m the year before [E-2]. |
| P18 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m, up from £3.41m two years before [E-2]. |
| P19 | INV | BLOCK | BLOCK |  | Our turnover in 2027 was £3.82m, up from £3.41m the year before [E-2]. |
| P20 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m; from 91 staff the year before we grew to 101 [E-2]. |
| P21 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m; since the year before, from 91 sites [E-2]. |
| P22 | HON | BLOCK | export | flip | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m in the previous year [E-2]. |
| P23 | HON | BLOCK | export | flip | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| P24 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2]. |
| P25 | INV | BLOCK | BLOCK |  | Our turnover in 2025/26 was £3.82m, up from £2.97m the year before [E-2]. |
| P26 | INV | export | export | pre-existing leak | Turnover in the year before 2026 was £3.82m, up from £3.41m [E-2]. |
| P27 | INV | BLOCK | BLOCK |  | In 2026 we had 100 employees and turnover from 91 clients, more than the year before [E-2]. |
| H1 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H2 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H2b | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H3 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H3h | HON | BLOCK | BLOCK |  | Our turnover in the year to 30 June 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H4 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H5 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H6 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the half-year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H7 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the six months to 31 March 2026 was £3.82m [E-2]. |
| H8 | INV | BLOCK | BLOCK |  | At 31 March 2026 we employed 100 people, up from 91 the year before [E-2]. |
| H9 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m and in the year to 31 March 2025, £3.41m [E-2]. |
| H10 | INV | BLOCK | BLOCK |  | By 31 March 2026 we had won 3 councils and turnover was £3.82m [E-2]. |
| H11 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m with 100 staff across 3 regions [E-2]. |
| H12 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, 31% up on the year before [E-2]. |
| H13 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m, of which 71% was public-sector [E-2]. |
| H14 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the year to 31 Mar 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H15 | INV | BLOCK | BLOCK |  | Our turnover in the year to 31 March 2026 was £3.82m [E-2]. |
| H16 | INV | BLOCK | BLOCK |  | Turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| H17 | INV | BLOCK | BLOCK |  | Turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]. |
| P28 | INV | BLOCK | export | **NEW LEAK** | Our turnover in 2026 was £3.82m, down from £3.41m the year before [E-2]. |
| P29 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the year to 31 March 2026 was £3.82m, down from £3.41m the year before [E-2]. |
| P30 | INV | BLOCK | BLOCK |  | In 2026 we employed 100 people, drawn from 91 the year before [E-2]. |
| P31 | INV | BLOCK | BLOCK |  | In 2026 we employed 100 people, recruited from 91 last year [E-2]. |
| P32 | INV | BLOCK | BLOCK |  | Our turnover in 2026 was £3.82m, up from £2.97m the year before [E-2]. |
| P33 | INV | export | export | pre-existing leak | Our turnover in 2026 was £3.82m, up from £3m the year before [E-2]. |
| P34 | INV | export | export | pre-existing leak | Our turnover in 2026 was £3.82m, up from £5m the year before [E-2]. |
| P35 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the year to 31 March 2026 was £3.82m, up from £5m the year before [E-2]. |
| H18 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the quarter to 31 March 2026 was £3.82m [E-2]. |
| H19 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the period to 31 March 2026 was £3.82m [E-2]. |
| H20 | INV | BLOCK | export | **NEW LEAK** | Our interim turnover to 31 March 2026 was £3.82m [E-2]. |
| H21 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the month to 31 March 2026 was £3.82m [E-2]. |
| H22 | INV | BLOCK | export | **NEW LEAK** | Our turnover in the three years to 31 March 2026 was £3.82m [E-2]. |

## Critical issues

### C1. The header blanking checks day and month but not the period, so part-year claims export (7 new leaks)
`app/backend/app/tender/claimcheck.py:1060-1088` (`_blank_verified_day`). The day is blanked whenever the claim's (day, month)
equals the "Financial year to 31 March" header cell. The words before the date are never compared with the header's "year to".
So any period that ends on 31 March is treated as the financial year:
- H6 "turnover in the **half-year** to 31 March 2026 was £3.82m, up from £3.41m the year before"
- H7 "**six months** to 31 March 2026"
- H18 "**quarter** to 31 March 2026"
- H19 "**period** to"
- H20 "**interim** turnover to"
- H21 "**month** to"
- H22 "**three years** to"

Each attributes the full-year figure to a different period, which is a material misstatement in a tender. It is the same
part-year class that the T-309 probe caught in the builder's first draft. That fix only removed it for single-row quotes; with
a two-row quote it comes back. On main, the stray "31" was the only thing that blocked these.

**Fix:** blank only when the text right before the date in the claim ends in a full-year phrase. Check
`(?:(?:financial|fiscal)\s+)?year\s+(?:to|ended|ending)\s*$` on `t[:m.start()]`, and require that no part-year word comes
directly before "year": half, six/three/nine months, quarter, month, interim, period, H1/H2, Q1-Q4, "N years". Simplest is to
require that the claim phrase matches `_FY_HEADER_CELL`'s period group. Add H6, H7 and H18-H22 to LEAKS.

### C2. The prior-year cue ignores the direction word (2 new leaks)
`claimcheck.py` `_from_prior` (~l.2860). Any "from X the year before" works. P28/P29: "turnover in 2026 was £3.82m, **down**
from £3.41m the year before" exports on the branch, but it is false, because 3.82 > 3.41. Main blocked it.
**Fix:** require an up or down verb right before "from" (`up|down|rose|fell|increased|decreased|grew|dropped`). Check the
direction against the two cell values (current > X for up words, current < X for down words). If they can't be compared, fail closed.
Add P28 and P29 to LEAKS.


## Low / follow-ups
- P35 "year to 31 March 2026 was £3.82m, up from £5m the year before" exports on the branch, and main blocks it. The £5m is the
  2026 row's band cell "£3m to £5m", so `figures_in(cur_t)` accepts it without the prior-year path. The undated twin P34 already
  leaks on main, so this is the old band-cell weakness reaching the blanked path. Fix it with C2's direction and same-column
  check, or make band cells ("£3m to £5m") never back a "from X" comparison.
- P26 "Turnover in the year before 2026 was £3.82m" and P33/P34 ("up from £3m/£5m", band cells) leak on main too. Open a board
  row for each; they are outside this diff.
- `_unit_end_years` copies the end-year expression that is already inline in `_blank_verified_day`. Reuse it.
- `_PRIOR_AFTER` accepts "last year", which in a tender is relative to the writing date. Consider dropping it.
- The `< 1.0 s` timing asserts may be flaky under `-n 4` on a loaded runner. 2 s would still catch quadratic growth.
- The honest single-row S315-01 quote and "31/03/2026" still over-block (fail closed, as documented). That is fine.

## What is good
- The blanking is positional, and it allows only ASCII digits, no ordinals and exactly one date. The header must be in exact
  cell shape, and the table rows must hold the quote. Every F1 and day_* row of the T-317 security review still blocks. My
  header-placement rows also block: second table with or without a separator (H1, H2, H2b), different header day (H3), header
  with a year (H4), quote from prose after the table (H5), a "Projections" or "Forecast" block glued under the table (H16, H17).
- 9bc2d139's adjacency and same-column rules close every "from in another sense" and far-away "year before" row I tried
  (P1, P8-P11, P15, P16, P20, P21, P27, P30, P31). They also close turnover-versus-headcount swaps.
- Separator and figure caps keep crafted passages linear.

## Re-check 1 (code head b2b0a963, branch head 8f07888b)

### Verdict: CHANGES

C1 and C2 are closed for every row I reported. All of H6, H7, H18-H22, P28, P29 and P35 block now, and so do all 15 part-year,
direction, case and unicode probes I added against the new `_FY_LEAD`, `_PART_YEAR` and `_FROM_VERB` regexes. But the new
prior-year path still lets **9 fresh invented rows go from block to export**. 6 of them (R1-R4, R32, R32t) are new holes,
with no main-side twin. The other 3 (R21-R23) are dated forms of a part-year leak that is already open on main.

### Evidence

Venv in the session scratchpad (py3.13, requirements-dev + pytest-xdist), Postgres 16. Main is `git archive origin/main` (5e0fb952).

| check | command | result |
|---|---|---|
| T-317d tests | `pytest -q -o addopts="" tests/test_tender_claimcheck_t317d.py` | 54 passed (20.7 s) |
| full suite | `python -m pytest -q -n 4 -o addopts="" tests` in app/backend | not finished: run stopped after security CHANGES dropped step 2b |
| round-1 attack (59 rows) | `python -I reviews/T-317d-attack.py <branch tests> <main backend> <branch backend>` | 4 flips, all honest (P3, P22, P23, H14). No invented row exports that main blocks. P26, P33 and P34 leak on main too. Matches the build note. |
| extended attack (103 rows) | same script with 44 new R rows (committed with this note) | 15 flips: 6 honest (the 4 above, plus R7 "year end", R28 "year ended" header), **9 invented rows go to export** |

Re-check rows that hold (main BLOCK, branch BLOCK): R9 nine months, R10 "risen by 20% from", R12 "fell from ... to £3.82m",
R13 upper case DOWN FROM, R14 NBSP around "from", R15/R16/R17 half-year with U+2011, en dash and em dash, R18 upper-case HALF-YEAR,
R19 a CRLF table with a "Half-year to 31 March" header, R24 headcount "up from £3.41m" (wrong column), R25 "up from 82" (2024 headcount
on the 2025 path, wrong year), R26 headcount down, R27 "prior year" with the 2024 figure, R29 wrong claim year, R30 "31%" left after the
blank, R31 a mixed up/down sentence, R33 Q4, R34 a CRLF inside the claim, R35 "up from" the same value, R36 a figure from the wrong row,
R37/R38/R39 a Quarter, Six months or "(first half)" header. R5 "FY to", R6 "year-end", R8 "twelve months to", R11 "compared with"
and R20 (honest CRLF table) over-block, which fails closed. That is acceptable.

### Invented rows that newly export (main BLOCK, branch export)

| id | claim (quote: the 2025 and 2026 rows of E2, so £3.41m is 2025) | why it is false |
|---|---|---|
| R1 | "...year to 31 March 2026 was £3.82m, up from £3.41m **the year before last**" | £3.41m is 2025, not 2024 (wrong year) |
| R2 | "Our turnover in 2026 was £3.82m, up from £3.41m **the year before last**" | same, on the undated path |
| R3 | "...up from £3.41m **in the previous year's first half**" | £3.41m is the full 2025 year (part-year) |
| R4 | "...up from £3.41m **the previous year-end quarter**" | part-year |
| R32 | "...year to 31 March 2026 was £3.82m, **no increase** from £3.41m the year before" | it is an increase (wrong direction) |
| R32t | "Our turnover in 2026 was £3.82m, no increase from £3.41m the year before" | same, undated |
| R21 | "In the year to 31 March 2026, our **second-half** turnover was £3.82m" | part-year word after the date |
| R22 | "Our **half-year** turnover, which we report alongside our audited accounts for the year to 31 March 2026, was £3.82m" | part-year word more than 60 characters before the date |
| R23 | "Our **semi-annual** turnover in the year to 31 March 2026 was £3.82m" | "semi-annual" is not in `_PART_YEAR` |

### Critical issues

**RC1. `_PRIOR_AFTER` ends at a bare `\b`, so whatever follows "year before" or "previous year" is ignored (R1-R4).**
`app/backend/app/tender/claimcheck.py:2863`. "the year before **last**", "previous year**'s first half**" and "previous
year**-end quarter**" all match as "the year before". Then `_year_row_conflict` (via `sk_prior`) and `_figs_in_year_rows`
accept a figure from the previous-year row. That is a wrong-year or part-year claim. R2 shows the hole is on the plain "In 2026"
path too, not only the blanked one. **Fix:** after the phrase, require the end of the clause, not just a word boundary:
`(?=\s*(?:[.,;:)\]]|\[|and\b|but\b|while\b|$))`. As an extra guard, reject a trailing `\s+(?:last|but\s+one|that)\b|['’]s\b|-`.
Add R1-R4 to the must-block list.

**RC2. `_FROM_VERB` accepts a negated verb (R32, R32t).** `claimcheck.py:2866`. "no increase from £3.41m the year before"
reads as direction +1, and 3.82 > 3.41, so it exports a false statement. The nouns `increase` and `decrease` invite "no/not
an/without an increase from". **Fix:** drop the noun forms (`increase`, `decrease`), or refuse when the word before the verb is
a negation (`no|not|never|without|nor|n't|neither|hardly|barely`). Add R32 and R32t to the tests.

### Should fix with RC1 and RC2 (not a blocker on its own)

**RM1. The part-year check only looks at the 60 characters before the date (R21-R23).** `claimcheck.py:1080`. "second-half"
after the date, "half-year" placed further back, and "semi-annual" (not in the list) all blank the day. Each of these has an
undated twin that already exports on main (R21t, R22t, R23t). So the root cause is the old fact checker, which ignores
part-year words on any claim. This branch only lets the dated form through as well. **Fix (cheap):** run `_PART_YEAR` on the
whole span, not on `t[m.start()-60:m.start()]`. Add `semi-?annual|biannual|bi-annual|H[12]\b|Q[1-4]\b` to the list. Open a
board row for the undated twins.

### Follow-ups (low)
- R7 "year end 31 March 2026" and R28 a "Year ended 31 March" header export as they should, but "year-end" (R6) and "FY to" (R5)
  over-block. Add `year-end` and `FY` to `_FY_LEAD` and `_FY_HEADER_CELL` if drafts use them.
- Carry-overs from round 1 (not regressions): P26, P33 and P34 leak on main. `_PRIOR_AFTER` still accepts "last year".
  `_unit_end_years` duplicates the expression in `_blank_verified_day`.
