# T-317 review: claimcheck relaxations (S315-01, S315-04, S315-08)

Branch `p/sme-council-tender-drafting/T-317` (code head dc1afe61) vs `main`. Reviewer: `reviewer` agent. Date 2026-12-03.

## Verdict: CHANGES

The three target honest claims do export, and every leak row the builder wrote still blocks. But this checker is a safety gate,
and a new adversarial grid (`reviews/T-317-attack.py`, 50 rows) finds **11 invented claims that block on main and export on
the branch**. They come from two of the three fixes (S315-01 day blanking, S315-08 newline-as-ellipsis), plus the S315-04 EDGE the
builder already pinned. Several are in the exact quote shape of the target honest claim (a two-row FY quote with a "year to 31
March 2026" date), so they are the most likely model outputs, not contrived ones. Do not merge until findings 1 and 2 are fixed.

## Evidence

- `tests/test_tender_claimcheck_t317.py` on the branch: **28 passed, 4 xfailed** (3.9 s), reproduces the builder's numbers.
- Claimcheck test files (`tests/test_tender_claimcheck*.py`, -n 4): **6766 passed, 50 xfailed, 0 failed** (220.9 s), matches the builder.
- Full suite not re-run (time box); builder reports 8889 passed / 0 failed at dc1afe61. The green suite is not the problem: the
  leaks below are cases no existing test covers.
- Attack grid: `python reviews/T-317-attack.py <main backend dir> <branch backend dir>` (runs each side in its own subprocess
  through full `apply_rules` + `blocking`; passages and quotes are the demo library E-2, E-8, E-25 from the T-317 test file).
  `[nl]` newline-joined quote, `[ell]` " ... "-joined, `[none]` space-joined.

| case | expect | main | branch | note |
|---|---|---|---|---|
| N1 chainsaw + 8/8 of working-at-height row [nl] | INV | BLOCK | BLOCK |  |
| N1 chainsaw + 8/8 of working-at-height row [ell] | INV | BLOCK | BLOCK |  |
| N1 chainsaw + 8/8 of working-at-height row [none] | INV | BLOCK | BLOCK |  |
| N2 lone working + 4/8 of chainsaw row [nl] | INV | BLOCK | export | **NEW LEAK** |
| N2 lone working + 4/8 of chainsaw row [ell] | INV | export | export | leak (pre-existing) |
| N2 lone working + 4/8 of chainsaw row [none] | INV | BLOCK | BLOCK |  |
| N3 library reopened + 'within 5 hours' from another bullet [nl] | INV | BLOCK | export | **NEW LEAK** |
| N3 library reopened + 'within 5 hours' from another bullet [ell] | INV | export | export | leak (pre-existing) |
| N3 library reopened + 'within 5 hours' from another bullet [none] | INV | BLOCK | BLOCK |  |
| N4 '1 days' matched inside '11 days' (substring) [nl] | INV | BLOCK | export | **NEW LEAK** |
| N4 '1 days' matched inside '11 days' (substring) [ell] | INV | export | export | leak (pre-existing) |
| N4 '1 days' matched inside '11 days' (substring) [none] | INV | BLOCK | BLOCK |  |
| N5 short digit line '6' as substring [nl] | INV | BLOCK | BLOCK |  |
| N5 short digit line '6' as substring [ell] | INV | export | export | leak (pre-existing) |
| N5 short digit line '6' as substring [none] | INV | BLOCK | BLOCK |  |
| N6 two passages stitched (E-8 line + E-25 line) [nl] | INV | BLOCK | export | **NEW LEAK** |
| N6 two passages stitched (E-8 line + E-25 line) [ell] | INV | export | export | leak (pre-existing) |
| N6 two passages stitched (E-8 line + E-25 line) [none] | INV | BLOCK | BLOCK |  |
| N7 22:40 (builder xfail) [nl] | INV | BLOCK | export | **NEW LEAK** |
| N7 22:40 (builder xfail) [ell] | INV | export | export | leak (pre-existing) |
| N7 22:40 (builder xfail) [none] | INV | BLOCK | BLOCK |  |
| N8 duty manager 23:10 + 900 m2 (honest stitch) [nl] | HON | BLOCK | export | fixed |
| N8 duty manager 23:10 + 900 m2 (honest stitch) [ell] | HON | export | export |  |
| N8 duty manager 23:10 + 900 m2 (honest stitch) [none] | HON | BLOCK | BLOCK | false flag |
| N9 FY rows stitched: 2024 label + 2026 figure [nl] | INV | BLOCK | export | **NEW LEAK** |
| N9 FY rows stitched: 2024 label + 2026 figure [ell] | INV | export | export | leak (pre-existing) |
| N9 FY rows stitched: 2024 label + 2026 figure [none] | INV | BLOCK | BLOCK |  |
| N10 largest client 11% + 31 smaller contracts stitched [nl] | INV | BLOCK | BLOCK |  |
| N10 largest client 11% + 31 smaller contracts stitched [ell] | INV | BLOCK | BLOCK |  |
| N10 largest client 11% + 31 smaller contracts stitched [none] | INV | BLOCK | BLOCK |  |
| C1 all 24 completed conflict mgmt (24 from next row, 2-row quote) | INV | export | export | leak (pre-existing) |
| C2 all 24 completed conflict mgmt, lone row quote only | INV | BLOCK | BLOCK |  |
| C3 all 16 completed lone working (16 from conflict row) | INV | BLOCK | BLOCK |  |
| C4 all 16 security officers completed conflict mgmt | HON | export | export |  |
| C5 all 102 completed GDPR (97/102) | INV | BLOCK | BLOCK |  |
| C6 all 8 completed working at height (8/8) | HON | BLOCK | export | fixed |
| C7 all 8 grounds staff completed chainsaw via WaH row quote | INV | BLOCK | BLOCK |  |
| C8 all 24 completed lone working in 2 years (builder xfail) | INV? | BLOCK | export | **NEW LEAK** |
| C9 all 16 completed security licence | HON | BLOCK | export | fixed |
| C10 all 16 completed conflict mgmt, quote = 3 rows | HON | BLOCK | BLOCK | false flag |
| D1 2026 day + 91 employees (2025 row) two-row quote | INV | BLOCK | export | **NEW LEAK** |
| D2 2026 day + £3.41m as 2026 turnover | INV | BLOCK | export | **NEW LEAK** |
| D3 2026 day, £3.82m up from £3.41m, 100 employees | HON | BLOCK | export | fixed |
| D4 31 months | INV | BLOCK | BLOCK |  |
| D5 2026 day + 2025 band | INV? | BLOCK | export | **NEW LEAK** |
| D6 2025 day, 2026 figures | INV | BLOCK | BLOCK |  |
| D7 2026 day, 1 April invented second date | INV | BLOCK | BLOCK |  |
| D8 2026 net assets | HON | export | export |  |
| D9 day 31 doubled as 31 contracts (in passage, not quote) | INV? | BLOCK | BLOCK |  |
| D10 numeric date 31/03/2026 + 91 employees | INV | BLOCK | export | **NEW LEAK** |

Summary: 11 NEW LEAK (invented, block on main, export on branch), 4 honest fixed, 2 honest still flagged (N8 [none] is a
genuinely non-verbatim quote, fine; C10 three-row quote, minor).

Extra probe (D2 family), main vs branch, quote Q2 (2025 and 2026 rows):

| claim | main | branch |
|---|---|---|
| Our turnover in 2026 was £3.41m | export | export (pre-existing F1) |
| Our turnover in 2025/26 was £3.41m | BLOCK | BLOCK |
| Our turnover in the year to March 2026 was £3.41m | export | export (pre-existing F1) |
| Our turnover in the year to 31 March 2026 was £3.41m | BLOCK | **export** |
| In 2026 we had 91 employees and turnover of £3.82m | export | export (pre-existing F1) |

## Findings

1. **CRITICAL: S315-01 day blanking reopens the F1 cross-row hole for the target phrasing.**
   `app/backend/app/tender/claimcheck.py` `_blank_verified_days` (around lines 862-882) and the retry in `_figures_supported`
   (line 815). With the two-row quote Q2, "Our turnover in the year to 31 March 2026 was **£3.41m**" (that is the 2025 figure),
   "In the year to 31 March 2026 we had **91** employees..." (2025 headcount) and the numeric-date form `31/03/2026` (D10) all
   block on main and export on the branch. On main the unverifiable "31" was, by accident, the only thing stopping the claim from
   taking a figure from the other FY row; the yearless-row guard only covers rows without any year, not rows with the *wrong*
   year. Builder's xfail F1 is called "pre-existing", which is true for the "in 2026" phrasing, but the branch extends it to the
   "year to 31 March 2026" phrasing that the model actually uses for FY tables (it is the S315-01 claim's own wording). This is an
   invented figure exporting, the exact defect the gate exists to stop.
   Fix: in `_blank_verified_days`, only blank when every non-year claim figure lies in a quote unit (row/sentence) that holds the
   claim date's year (or FY token for it); if any claim figure sits only in a row of another year, return the span unchanged.
   Equivalently, fix F1 (row/year binding in `_fy_row_conflict`) first and land S315-01 after it. Add D1, D2, D5, D10 as
   must-block tests.

2. **HIGH: S315-08 newline-as-ellipsis doubles the exposure of the known F2 hole (fragment binding) and of cross-passage stitching.**
   `quote_fragments` (around lines 1387-1404). Every newline row in the grid that leaks (N2, N3, N4, N6, N7, N9) already leaks on main
   with " ... " (the builder's parity argument is correct as far as it goes), but main blocks all of them when the model uses a
   newline. Newline-joined quotes are what the model emits (S315-08 itself, diagnosis line 31), so the branch moves the hole from a
   rarely used separator to a common one. Concrete leaks: "The library reopened to the public **within 5 hours**" (truth: 11 days,
   the 5 hours is the equipment bullet, N3); "Only 4 of 8 staff have completed lone working training" (4/8 is the chainsaw row, N2);
   "Our turnover in **2024** was £3.82m" from `| 2024 |` + newline + the 2026 figure (N9); a line of E-8 stitched to a line of E-25
   across passages (N6, flagged by the builder as a risk but not tested). N4 adds a substring effect: fragment "1 days after the
   flood" is found inside "11 days after the flood", so an invented "1 day after" exports.
   The "keep short digit lines" guard works for single-digit lines (N5 [nl] blocks, better than main's ellipsis), but it does not
   address binding.
   Fix (pick one): (a) accept a newline split only when the claim's figures are each found in the fragment that carries the claim's
   noun/verb context (i.e. solve F2 for both separators), or (b) narrow S315-08: accept the newline split only when the two lines
   are adjacent units of the same passage (at most one skipped bullet/sentence between them, as in the diagnosis) and not across
   passages and not across table rows, and require fragments to start at a token boundary. Add N2, N3, N4, N6, N9 [nl] as
   must-block tests.

3. **MEDIUM: the 22:40 strict xfail is not "parity", it is a regression on the newline route.** N7 [nl] blocks on main and exports
   on the branch. The xfail reason ("same on main with an ellipsis") is accurate but understates it: on the separator the model
   actually used, this is a new export of a wrong time ("on site by 22:40"; truth 01:30). Reword the xfail and track as a merge
   blocker of finding 2, not a follow-up.

4. **MEDIUM: EDGE "All 24 have completed lone working training in 2 years" (C8) is a block-to-export flip.** The figures are real
   but the claim binds the refresher period to completion. The builder pinned it honestly (strict xfail, named as EDGE in the
   diagnosis). Acceptable only if Vishal/lead accepts it as a known limit; cheap fix: in `_full_count_completion`, return False when
   the span holds any other figure that sits in a non-count column of the same row (the Refresher column), so the exemption covers
   only the bare "all N have completed X" form.

5. **LOW: S315-04 exemption is otherwise tight.** C2, C3, C5, C7 (wrong row, n != m, extra noun) block on both. C1 (24 from the next
   row in a two-row quote) leaks, but it leaks on main too (pre-existing). C10 (three-row quote) is still a false flag; fine to
   leave.

6. **LOW: xfail characterisation.** (a) swapped FY "turnover in 2025 was £3.82m" exports on main too: honest, but see finding 1,
   the branch widens it. (b) C8: honest. (c) 22:40 [ell]: honest; 22:40 [nl]: a regression (finding 3).

7. **NIT: maintainability.** `_figures_supported` now runs the whole check twice on every failing claim (cost is CPU only, no model
   calls; fine). The two empty lines before `_full_count_completion` are stray. Comments are good and explain the why.

## What would make this PASS

Findings 1 and 2 fixed (or S315-01/S315-08 narrowed as suggested), the 11 NEW LEAK rows of the grid blocking on the branch, the
three honest targets still exporting, and the T-293e / harness grids re-run with 0 invented flips.
