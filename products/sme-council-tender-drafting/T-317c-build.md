# T-317c build note (T-317 step 2a, closes T-299 M1 part 2)

## Finding on main
Re-probing showed `_fy_row_conflict` (T-299 M1) already blocks the FY-spelling rows (2024/25, 2024-25, 2024–25, FY2024/25, 2024 / 25, and the 2025/2026 ... 2024/2025 form). The open holes were: claim year written "2024 to 2025", and bare calendar-year table rows or sentences (`| 2025 | £3.41m |` / `| 2026 | £3.82m |`, claim "turnover in 2025 was £3.82m"), plus "In 2026 we employed 91 people".

## Change (app/backend/app/tender/claimcheck.py)
- `_figures_supported` (~l.971): after `_fy_row_conflict`, `if _year_row_conflict(span, quote): return False`.
- New `_YR_UNIT`, `_ytoy`, `_year_keys`, `_year_row_conflict` (~l.2745-2790), placed after `_fy_row_conflict`. Reuses `_FY_UNIT` row/sentence split idea, `_fy_end_canon`, `_fy_canon`, `_years` (strict year reading), `_strip_years`, `_NUM`, `_fig_text`, `figures_in`, `_DATE`, `_COVER_FIG_CAP`.
- Rule: claim has year keys and the quote holds >= 2 distinct year keys (FY as "2025/26", bare as "2025"; "2024 to 2025" maps to "2024/25" locally). For each non-year claim figure: if the quote holds it only in year-bearing units whose keys miss every claim key, `figures_supported` is False. A figure also found in a yearless unit, or in a unit of a claim year, passes. A quote with fewer than two years is untouched. Day digits of dates are blanked first (so S315-01 is not made worse or better).
- Linear: one split, one `figures_in` per figure per unit, figures capped at `_COVER_FIG_CAP` (20). 30 KB crafted input: 0.03 s (test asserts < 1 s).

## Tests
`app/backend/tests/test_tender_claimcheck_t317c.py`, all through `apply_rules` (plus helper checks): FY spellings x two quote spellings, prose FY, bare-year table rows (4 wrong pairs + headline 3.82m case), bare-year prose, honest pairs (`£3.82m in 2026, up from £3.41m in 2025`, `£0.412m in 2025/26`, single-row quote, no-year claim), header-only-year case pinned, `_ytoy`, 30 KB timing.
Full suite on exact tree 991ef2c8 (code head; this note is docs only), `python -m pytest -q -n 4 -o addopts=""` in app/backend, py3.13, local Postgres 16: **9321 passed, 2 skipped, 46 xfailed, 0 failed** (398 s). No strict xfail removed: none of the 46 is fixed by this change (count equals the T-318 baseline).

## Differential (main origin vs branch, same grid, outputs compared byte for byte)
- reviews/T-293e-attack.py, T-293d-attack.py, T-293d-attack-r1..r10, T-302-probe.py, T-309-probe.py: identical output on main and branch (0 flips).
- T-317 security probe (from branch T-317, run against this tree, 47 cases): 0 flips.
- eval.replay_t318 --stage t318: honest hard 0, BAR1 15/15, BAR2 median 0 (unchanged).
- Own grid (24 rows): 5 block-on-branch flips from export (all invented: `2024 to 2025`, `2025 turnover £3.82m`, `Our turnover in 2025 £3.82m`, `2026 turnover £3.41m`, `In 2025 we employed 100`); 0 export-to-block flips on honest rows; 0 block-to-export flips.
- Not run: T-316/T-318/T-320-attack.py (they lack a sys.path argument, fail with "No module named app" on both trees).

## Known limits
- A single unit (sentence or one table row) holding two years counts for both: `Turnover was £0.412m in 2025/26, up from £0.380m in 2024/25` backs a swapped claim. Proximity attribution inside a sentence is not done.
- Header-only year (rows without a year, header names the years) is outside the rule (quote has < 2 years); older rules decide.
- "2025 to 2026" (claim) against a `2025/26` quote still over-blocks, as on main (fail closed).
- Day-blanking S315-01 / F1 header-date work stays for the later T-317 step.

## Review round 1 (reviews/T-317c-review.md, B1)
- B1 fixed: `_year_row_conflict` now `lstrip()`s each unit after a ";" split, so a unit-initial year ("2025 £3.41m; 2026 £3.82m", "2025: ...; 2026: ...", swapped order) is read. Attack rows W23, W24, W26 now block; tests added (`test_semicolon_units_*`).
- Attack grid reviews/T-317c-attack.py main vs branch: 0 block-to-export flips, 0 honest export-to-block flips; remaining B rows that export: W04, W05, W06, W17, W21, W25 (limits).
- W05/W25 (quote-side "2025 turnover:" / "Staff: 2025 91" noun-after-year): tried the loose year reading on quote units; it did not change the result, so reverted. Limit.
- W04, W21, W06, W17: not attempted, per coordinator; limits.

## Security round 1 (reviews/T-317c-security.md, B1 cost)
- `_year_row_conflict` now splits the quote once, skips digitless units, computes each unit's year keys and `fact_tokens` once, and indexes units by figure digits; each claim figure looks up only candidate units (same match test as `figures_in`). Worst case (30 KB of ~15,000 one-character units, 24-figure claim): about 0.1 s alone (was 1.7-1.9 s; test asserts under 1 s because 0.3 s flaked under -n 4 load; test `test_30kb_many_tiny_units_is_fast`); the probe's worst rule time is listed in the review reply. `_fy_row_conflict` (N3) not touched: follow-up.
- Attack grid and security probe: output unchanged versus the B1-fixed version (0 block-to-export, 0 honest export-to-block versus main).
