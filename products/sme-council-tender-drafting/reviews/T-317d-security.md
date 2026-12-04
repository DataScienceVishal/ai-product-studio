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

## Re-check 2 (code head b2b0a963, main 5e0fb952)

**Verdict: CHANGES** (2 blocking findings; most of the narrowed rule holds)

Run offline in a scratch venv (py3.13, backend requirements and pytest); main and 9bc2d139 extracted with `git archive`.
`python -I reviews/T-317d-security-probe.py <main>/app/backend <branch>/app/backend`. The probe now has 98 cases (27 new
`rc2_*` rows) and 16 cost rows (7 new).

### Probe results
- Old rows (71): only the 3 honest flips (s315_01, prior_2025_3row, hdr_crlf_31mar). No old INV row flips.
- New rows that block on the branch, as on main:
  - fullwidth and Arabic-Indic day digits (`３０`, `٣٠`);
  - NBSP and zero-width characters inside "year to" (14 October);
  - zero-width inside "half"; NBSP in "six months";
  - "Q4 of the year to";
  - a metadata `**Period:** year to 14 October` cell and a `Reviewed: year ended 14 October` cell;
  - "never down from";
  - wrong direction for 2025 ("up from £3.82m");
  - X from another column (grants), and X equal to a band-floor cell;
  - "-" placeholder cells (columns line up);
  - fullwidth X;
  - "increased from £2.97m" (the 2024 figure) on the day path;
  - "risen from 82" (the 2024 headcount).
- Already exporting on main and on the branch (not caused by this branch):
  - `rc2_not_up_from` ("not up from £3.41m the year before");
  - `rc2_down_wrong_dir` ("£3.82m, down from £3.41m");
  - `rc2_blank_cell_shift` (`_row_cells` drops empty cells, so a 2025 grant in column 2 lines up with 2026 turnover in column 1);
  - `rc2_nbsp_x_scale`.

  These go on the pre-existing follow-up list. When the direction and column checks are touched, the first two should block, and
  `_row_cells` should keep empty cells, since dropping them misaligns columns.
- Versus 9bc2d139: the b2b0a963 change closes `rc2_zw_half_year` and `rc2_nbsp_six_months`, which exported at 9bc2d139. The
  5 flips below already exported at 9bc2d139 too. My re-check 1 rows did not cover them, so that PASS missed them.

### R2-F1 (blocking): sub-period claims still pass the day blanking (5 invented flips vs main)
`_PART_YEAR` is a denylist, and it only looks at the 60 characters before the date. These invented claims (quote Q2, passage E2;
£3.82m is the full-year figure) block on main and **export** on the branch:

| case | claim |
|---|---|
| rc2_december_of_year | Our turnover in December of the year to 31 March 2026 was £3.82m |
| rc2_winter_of_year | Our turnover over the winter of the year to 31 March 2026 was £3.82m |
| rc2_part_after_date | Our turnover in the year to 31 March 2026, first half only, was £3.82m |
| rc2_part_word_beyond_60 | ...in the first half, which as our board pack and audited accounts both explain covers core trading, of the year to 31 March 2026 was £3.82m |
| rc2_cyr_half_year | Our turnover in the h<Cyrillic a>lf year to 31 March 2026 was £3.82m (needs injection, low on its own) |

The first three are plain-ASCII phrasings a drafting model can produce. Fix asked: switch to an allowlist.
- Blank the day only when the date follows a clause start plus `(in|for|during|over|throughout)? (the|our)? (financial|fiscal)?
  year (to|ended|ending)`. Example clause starts: start of span, `[.;:]`, or "turnover/revenue/staff ...".
- Require only a short verb phrase between the date and the next figure: `,? (was|were|totalled|came to|stood at|of)`.
- Return None if the span has any non-ASCII letter, or any month name or season word other than the date's own month.
- Pin the 5 rows as must-block.

### R2-F2 (blocking per the cost bar): `_from_prior` is quadratic in the span's figure count
Both callers build `figs = [(_fig_text(s, m), _from_prior(s, m)) for m in _NUM.finditer(s)]` for every figure before the
`_COVER_FIG_CAP` check. Each `_from_prior` copies the whole prefix (`s[:m.start()].rstrip(...)`) and runs `_FROM_VERB.search`
over it (`$`-anchored, so it scans the whole prefix). That is O(figures x length). The 17-word alternation made it about 13x slower
than the `\bfrom$` at 9bc2d139, which was already over the bar. Profile, 4000 figures: 3.97 of 4.2 s in 4000 `search` calls from
`_from_prior`.

Worst single `apply_rules` call (no guard):

| input (30 KB span) | main s | 9bc2d139 s | b2b0a963 s |
|---|---|---|---|
| "In 2026 " + "1 " x 15000 | 0.16 | 2.97 | **38.4** |
| "Our turnover in the year to 31 March 2026 was " + "1 " x 15000 (day path) | 0.19 | 5.94 | **81.8** |
| "Turnover in 2026 " + "£3.82m " x 5000 | 0.12 | 0.92 | **6.8** |
| repeated "up from £3.41m the year before" clauses (old cost row) | 0.06 | 0.29 | **1.60** |
| repeated "...the year before, " (old cost row) | 0.05 | 0.27 | **1.27** |

Production calls go through `apply_rules_guarded` (10 s, fails closed), so this does not let anything export. But one crafted
sentence holds a rules worker for the full 10 s on every check (cost abuse), and a long honest table-dump sentence now times out.
Fix asked: run `_FROM_VERB` on a bounded window (`s[max(0, m.start() - 40):m.start()]`; the longest verb plus " from £" is under
30 chars), and check `_COVER_FIG_CAP` before computing `_from_prior`. Add a 30 KB many-figure cost test (< 1 s).

Each new regex on its own is linear. Single call on a 30 KB crafted string:

| regex | input | s |
|---|---|---|
| `_FY_LEAD` | "year to" + 30 KB of spaces | 0.0028 |
| `_FY_LEAD` | repeated "year to the on" | 0.0012 |
| `_PART_YEAR` | 30 KB | 0.0009 |
| `_NUM_CELL` (fullmatch) | 30 KB of digits | 0.0034 |
| `_NUM_CELL` (fullmatch) | spaces, then "1," runs | 0.0022 |
| `_FROM_VERB` | "up" + 30 KB of spaces | 0.0004 |
| `_PRIOR_AFTER` | 30 KB | 0.0039 |

None of them backtracks catastrophically; the cost comes from calling one per figure over the whole prefix.

### Pre-existing on main (follow-up, not this branch)
`rc2_cells_30k_quote` costs about the same on main and the branch: main 32.1 s, 9bc2d139 27.7 s, branch 35.3 s. The input is a
quote and passage of two rows with 7000 `| 1 ` cells each, and the guard fails it closed. Recommend a separate board task to cap
cells per row in the quote path.

### Other checks
- Day blanking with unicode and metadata tricks: PASS (all rc2 homoglyph, NBSP, zero-width and metadata rows block).
- Direction and whole-cell column check: PASS against main (no new export). Pre-existing items are listed above.
- Secrets and I/O: PASS. The 9bc2d139..b2b0a963 diff adds regexes and pure helpers only (`_FROM_VERB`, `_NUM_CELL`, `_cell_val`,
  `_row_cells`, `_FY_LEAD`, `_PART_YEAR`). It adds no imports, file, network, logging or subprocess calls, and no secret patterns.

### Summary
CHANGES. 5 invented rows flip to export vs main (R2-F1, sub-period wording; present since 9bc2d139), and the many-figure span
runs 38 to 82 s vs main's 0.2 s (R2-F2). Neither is a live leak: the branch is not merged, and the guard makes R2-F2 fail closed.
