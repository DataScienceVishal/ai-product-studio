# T-317d security gate (claim checker: header-verified day blanking, prior-year cue)

**Verdict: CHANGES** (1 blocking finding, the day-blanking half is clean)

Branch `p/sme-council-tender-drafting/T-317d` at c539ecc6 vs `main` at 267f5181. Offline, no model, no db. Run in
separate worktrees, py3.13, backend requirements in a scratch venv.

## Bar 1: T-317 security probe (reviews/T-317-security-probe.py from branch T-317), main vs branch
47 cases, **0 flips**. All F1 rows (`day_14oct_employees`, `_main_ref`, `_turnover_q2`, `day_invent_14`, no-header-date
variant, `day_invent_14_net`, `day_31oct_e8`, `day_14nov_reopen`) block on both. Splitter cost identical (8000 ws: 0.0005 s).

## Bar 2: fresh probe reviews/T-317d-security-probe.py (50 cases + 8 cost rows)
`python -I reviews/T-317d-security-probe.py <main>/app/backend <branch>/app/backend`

Crafted headers, all still block on the branch (same as main): FY header in another table right before the quoted table's
separator; second table with its separator lost (rows fall into the first table's body); "Year ended 14 October" inside a row
cell; header repeated with two days (each day tried on the other table); FY-shaped metadata cell glued with pipes; CRLF table;
Cyrillic "Mаrch" in header and in claim; fullwidth digits in header; zero-width / NBSP in the claim day; bold and backtick
headers; header text injected into a quoted cell; quote that includes the header; md link / emphasis around the day; header day
with another month; header day with a year that has no row; invented headcount / sites beside a verified date; cross-passage
header borrowing. Honest controls S315-01, CRLF S315-01 and "2025 ... up from £2.97m the year before" flip to export (intended).

### F1 (blocking): prior-year cue is not tied to its figure
`_PRIOR_YEAR` is searched anywhere in the span, and any figure preceded by "from" is then allowed to sit in the previous
year's row. "from" need not be a comparison and need not be next to "the year before". Two invented claims flip
block -> export (quote = the three E-2 rows, 2024/2025/2026):

| case | claim | main | branch |
|---|---|---|---|
| prior_from_not_prior | In 2026 we won work from 91 councils; the year before was quieter [E-2]. | block | **export** |
| prior_from_sites_100 | In 2026 we employed 100 people from 91 sites, more than the year before [E-2]. | block | **export** |

(91 is the 2025 average-employees cell; "91 councils" / "91 sites" are invented.) Both come from the `_year_row_conflict`
change (`from_prior`), which every claim with a year passes through, not only the day-blanking path.

Fix asked: allow a prior-year row only for the shape "(up|down|rose|fell|increased|decreased)? from £X (in|for)? (the year
before|the previous/prior/last year)" with the cue adjacent to X (or "from £X to £Y" with the cue in the same clause), and
require X to sit in the SAME column of the previous-year row as a claimed figure in the claim-year row (turnover vs turnover,
not employees). Pin both rows above as leak tests.

### Pre-existing on main (not caused by this branch, not blocking here)
These invented claims already export on main and on the branch: "In 2026 turnover was £3.82m, from £2.97m in the previous
year" (2.97 is 2024), "Turnover in 2026 rose from £3.41m to £3.41m compared with the year before", "...of which £3.41m came
from council work, the year before less". Separate board task recommended.

### Cost (worst single apply_rules call, bar < 1 s)
| input | main s | branch s |
|---|---|---|
| 300 FY headers + separators, 30 KB, 10 cited passages | 0.13 | 0.36 (worst) |
| 30 KB claim of repeated prior-year clauses | 0.04 | 0.28 |
| 30 KB quote of rows | 0.10 | 0.19 |
| 30 KB header-shaped cells / separators / whitespace | <=0.011 | <=0.041 |

PASS on cost: separator cap (24), 400-char header window and `_COVER_FIG_CAP` hold; growth is about 3x main, linear.

## Bar 3: secrets and I/O
`git grep` for key/token/password/private-key patterns over the 3 changed files: no hits. Diff adds only `import itertools`;
no open/subprocess/network/os/logging/print added. PASS.

## Summary
Day blanking: PASS (0 invented flips over 47 + 30 header cases). Prior-year exception: CHANGES (F1, 2 invented flips).
Cost: PASS. Secrets/I/O: PASS.

## Re-check 1 (code head 9bc2d139, branch head bedad625, main 16923799)

**Verdict: PASS** (F1 closed, 0 invented flips)

Run in fresh worktrees, same venv, offline.
- T-317 security probe (47 cases), main vs branch: **0 flips**.
- T-317d probe, now 71 cases (21 new `rc_*` rows against the narrowed rule): **0 invented rows flip to export**. The only flips
  are the 3 honest controls (S315-01, "2025 ... up from £2.97m the year before", CRLF S315-01).
- The F1 rows `prior_from_not_prior` and `prior_from_sites_100` (repeated as `rc_old_f1_*`) block again on the branch.
- These new abuse rows all block on the branch, as on main:
  - same-column X from the wrong year: a 2024 cell for a 2026 claim, the same with a verified day, and FY 2023/24 for 2025/26;
  - X with no £ in the turnover column (`3.41`);
  - 91 (employees column) used as turnover's prior while 100 staff is also claimed (`rc_x_employees_for_turnover`, which tests
    the "another claimed figure" column check), and the same written as `£91m`;
  - "from X the year before" twice, with the second X from 2024 or invented;
  - two money columns crossed (turnover "up from" the 2025 profit while 2026 profit is claimed) and swapped;
  - X with no current figure, an invented X, and "last year" with a 2024 cell;
  - rows cut without a leading pipe, and rows whose column order differs.
- Already exporting on main and on the branch (not caused by this branch), added to the list above: "up from £3.41m the year
  before" written twice (`rc_same_x_twice`), and "up from £3m the year before" (`rc_band_col_x`; £3m is in both years' band column).
- Still over-blocked (fails closed, not a security issue): `rc_repeat_twice_ok` (turnover and staff both "up from ... the year
  before", honest) and `rc_two_cols_ok` (turnover and profit, honest).
- Cost: PASS (< 1 s). Worst branch call 0.29 s (300 FY headers x 10 passages; main 0.11 s). A 30 KB claim of repeated
  "from X the year before" clauses took 0.22 s.
- Secrets/I/O: PASS. The 9bc2d139 diff adds only regexes and pure helpers (`_from_prior`, `_cell_idx`, `_same_column`): no
  imports, and no file, network, logging or subprocess calls.
