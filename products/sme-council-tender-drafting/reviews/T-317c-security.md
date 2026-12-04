# T-317c security gate: `_year_row_conflict` (wrong-year figure rule)

Branch `p/sme-council-tender-drafting/T-317c`, code head 991ef2c8, vs origin/main. Reviewer: security. Date 2026-12-04.
Probe: `reviews/T-317c-security-probe.py` (run as `python3 reviews/T-317c-security-probe.py [backend path]`; same script on main and branch).
Branch tests `tests/test_tender_claimcheck_t317c.py`: 42 passed.

## Verdict: CHANGES (one blocking finding, B1)

| Area | Result | Evidence |
|---|---|---|
| ReDoS / super-linear cost | **FAIL (B1)** | 30 KB quote of one-character units: rule 1.67 to 1.91 s, one-claim route 1.6 to 2.5 s (main: 0.07 to 0.09 s) |
| Exception turns fail-closed into export | PASS | 3000-case random fuzz (years, FY spellings, pipes, `;`, unicode dashes, fullwidth/Arabic digits, ZWSP, "31 March"): 0 raises. `int()` on `\d` groups accepts any Unicode Nd digit. Any raise in `apply_rules` reaches `_rules_child` -> `("err", ...)` -> `_fail_closed`; no `except` in the `_figures_supported` path swallows an error into a pass |
| Unicode / homoglyph year bypass | PASS (no new bypass; rule only adds flags) | see table below |
| Fail-closed direction | PASS | the new call only ever returns False from `_figures_supported`; it cannot clear a flag |

## B1 (blocking): O(figures x units) `fact_tokens` calls

`for ft in figs[:_COVER_FIG_CAP]: held = [k for k, u in units if figures_in(ft, u)]` re-tokenises every unit for every figure
(`figures_in` runs `fact_tokens` on both sides each time). A 30 KB quote split by `\n`, `;` or `| |` into ~15,000 one-digit
units with a 24-figure claim makes 299,940 `figures_in` / 599,880 `fact_tokens` calls (cProfile).

| Quote shape (30 KB, quote = passage) | rule (branch) | one-claim `apply_rules` branch | main |
|---|---|---|---|
| `2025\n2026\n` + 15,000 one-digit lines | 1.67 to 1.87 s | 1.64 to 2.54 s | 0.08 s |
| `2025; 2026; ` + 15,000 one-digit `;` units | 1.71 to 1.91 s | 2.00 to 2.32 s | 0.07 s |
| `| 2025 | | 2026 |` + 10,000 `| |` cells | 0.92 to 0.99 s | 0.91 to 1.01 s | 0.06 s |
| 6,000 newline-separated years | 0.75 s | 0.77 s | 0.05 s |

It still fails closed (the 10 s guard returns `unchecked`), so this is not a bypass. But it breaks the "each rule well under 1 s on
30 KB" bar, and `evidence_quote` has no length cap (model output, steerable by injected text in tenant documents): four or five such
claims in one draft push the draft past 10 s, so an honest pack with a long cited table is blocked as a timeout, and each check burns
10 s of worker CPU.

Fix (sketch, verified for parity on the branch's honest and wrong-year cases): tokenise each unit once, `units.append((keys,
fact_tokens(_strip_years(_ytoy(u)))))`, tokenise each figure once, and compare the token sets directly. That alone brings the worst
case to 0.41 to 0.51 s. To get well under that, also skip units that hold no digit before calling `_year_keys` / `_strip_years`
(the remaining cost is per-unit year parsing), or cap the unit count and fail closed above it (like `_COVER_FIG_CAP`). Add the
one-character-unit 30 KB shapes to `test_30kb_crafted_input_is_fast` (its current input has ~900 large units, so it misses this).

## Unicode and spelling probes (wrong-year claim; must block)

Quote: `| 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 |` (or the FY / prose equivalent); claim gives the 2026 figure for 2025.

| Claim year spelling | rule | route blocks (branch) | route blocks (main) |
|---|---|---|---|
| ASCII `2025` table row (control) | True | True | **False** (fixed by T-317c) |
| prose `in 2025`, `for 2025` after the figure, `2025's` | True | True | False (fixed) |
| `2024⁄25` (U+2044), `2024∕25` (U+2215), `2024 to 2025` with NBSP | True | True | False (fixed) |
| fullwidth `２０２５`, Arabic-Indic, `20​25`, `2O25`, superscript `²025` | False | True | True (other rules: unmatched digits, T-318 hidden fact) |
| `20２５` (half fullwidth) | True | True | True |
| `FY25`, `Calendar year 2025` | False | **False** | False (pre-existing gap, not a regression) |
| quote rows in fullwidth, `Turnover 2025: £3.41m.` label form, comma rows `2025, £3.41m, 2026, £3.82m` | False | **False** | False (pre-existing gap) |

Every flip is main=export -> branch=block; no case flipped the other way. Honest same-year claims still export on both.

## Non-blocking notes

- N1. `_year_keys` reads the quote and its units with the strict `_years` reading, which `_years`' own docstring reserves for the
  claim ("a false 'one year' on the source would lend last year's figure to this year's claim"). That is why the label form
  `Turnover 2025: £3.41m. Turnover 2026: £3.82m.` leaves the rule off. Use `loose=True` for the quote and units (check honest-pair
  tests). Follow-up, not a regression.
- N2. `FY25` / `FY 2025` single-year spellings and "calendar year 2025" are not read as a claim year. Follow-up.
- N3. `_fy_row_conflict` (main) has the same per-figure `figures_in` loop over units with no `_COVER_FIG_CAP`; fix both together.

## Re-check 1 (head 2e4bea9d): PASS

The rewrite tokenises each unit once, skips units with no digits, and narrows the candidate units by a digit index. Units with no tokens
or no digits could never hold a claim figure (every claim figure is a `_NUM` match), so skipping them does not change any result. The
probe was rerun on main and on the branch, with new shapes in its "re-check 1" section. Branch tests: 47 passed.

| Shape (30 KB, quote = passage) | rule (branch) | one-claim route branch | main |
|---|---|---|---|
| 15,000 one-digit `\n` units (B1) | 0.16 s (was 1.67 to 1.87) | 0.24 s | 0.10 s |
| 15,000 one-digit `;` units | 0.12 s (was 1.71 to 1.91) | 0.23 s | 0.08 s |
| 10,000 `| |` cells | 0.11 s | 0.14 s | 0.07 s |
| 15,000 units all holding "5", claim with 20 x "5 vans" (worst case for the index) | 0.31 s | 0.41 s | 0.09 s |
| 3,000 `;` units sharing "5 / 5% / £5" | 0.08 s | 0.54 s | 0.42 s |
| 3,000 units with 200 distinct years | 0.12 s | 0.13 s | 0.07 s |
| first-section grid of 32 shapes, worst | 0.06 s | 0.04 s | 0.03 s |

- Fuzz: 0 raises in 3,000 cases.
- The Unicode and spelling bypass grid is identical to the first review: all seven main-to-branch flips still block, nothing flipped
  toward export, and the honest claims still export.
- B1 is closed. N1 to N3 remain follow-ups (not regressions).
