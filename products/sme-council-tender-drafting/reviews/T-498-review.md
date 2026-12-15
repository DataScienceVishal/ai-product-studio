# T-498 review: a line-ending pound sign does not bind to the next cell (T-497 O-1, O-2, O-4)

Branch `p/sme-council-tender-drafting/T-498` at c59f4ca4, compared with origin/main. Reviewer: reviewer agent, 2026-12-15.

**Verdict: CHANGES**

## Summary
The `_pmark` rule works when the model's evidence quote is an exact substring of the flat passage. I tested 14 invented shapes (tabs, CRLF, NBSP before the break, several blank lines, U+2028, a `£` header then a year then a scale, two rows with years, %, decimals) and 13 of them block in both prod and raw shape. Every honest wrapped form I tried still exports. U+0001 reaches only the arguments of `figures_supported`. It is not stored, and it does not affect the quote-in-passage check, names, spans or exports. `_pmark` stays linear on 100k-char inputs.

The fix fails when the quote differs from the passage. The model writes `evidence_quote`, and `quote_in_any` matches it on normalised tokens. `_pmarked` finds the quote with an exact `str.find`. If the model changes the case, spacing or end punctuation, `find` returns -1. The code then hands the unmarked flat quote (`£ 5m 6m`) to `figures_supported`, and the claim exports exactly as it does on main. This is the production path (`check_draft` passes flat passages plus `kept`).

## Tests run
- `pytest -o addopts="" -q -p no:randomly tests/test_tender_claimcheck_t496.py tests/test_tender_claimcheck_t497.py tests/test_tender_claimcheck_t498.py`: **157 passed in 14.71s** (on c59f4ca4, after `pip install -r requirements-dev.txt`).
- I did not rerun the full suite. The builder reports 16154 passed and 0 failed on 3087d1d8. c59f4ca4 adds only the build note.

## Probe results (E = exported, B = blocked; prod = flat passage plus `kept`, raw = unflattened passage)
| Case | Claim | Evidence | prod | raw |
|---|---|---|---|---|
| tab around break | £5m | `Turnover £\t\n\t5m 6m` | B | B |
| CRLF | £5m | `Turnover £\r\n5m 6m` | B | B |
| NBSP before newline | £5m | `Turnover £ \n5m 6m` | B | B |
| 3 newlines | £5m | `Turnover £\n\n\n5m 6m` | B | B |
| U+2028 | £5m | `Turnover £ 5m 6m` | B | B |
| header, year, scale | £2024m | `Turnover £\n2024 5m\n2025 6m` | B | B |
| header, year, claim £5m in 2024 | £5m in 2024 | same | B | B |
| two rows with years | £2025 | `Year £\n2024 4m\n2025 5m` | B | B |
| count noun in list | £12 | `Fee £\n12 engineers` | B | B |
| % row | £5 | `Fee £\n5% 6%` | B | B |
| decimal row | £5.5 | `Fee £\n5.5 6.5` | B | B |
| year with comma | £2,024 | `Turnover £\n2,024 5` | B | B |
| **pipe row** | £5 | `Fee £\n5 \| 6` | **E** | **E** |
| count noun not in list | £12 | `Fee £\n12 cleaners` | E | E (known gap, in the build note) |
| honest: per year | £5,000 per year | `We charge £\n5,000 per year` | E | E |
| honest: m in 2025 | £5m in 2025 | `Turnover was £\n5m in 2025` | E | E |
| honest: CRLF million | £5 million | `We hold £\r\n5 million` | E | E |
| honest: bare year | in 2024 | `Turnover £\n2024 5m` | E | E |
| honest: figure, prose, number | £5m and 6 vans | `We hold £\n5m and 6 vans` | E | E |
| honest?: figure, number, noun | £5,000 and 6 staff | `We hold £\n5,000 6 staff` | B | B (fails closed, acceptable) |

**Quote-variant bypass (prod shape, claim `Turnover was £5m`, evidence `Turnover £\n5m 6m`):**
| Model quote | branch | main |
|---|---|---|
| `Turnover £ 5m 6m` (exact) | B | E |
| `turnover £ 5m 6m` | **E** | E |
| `Turnover  £ 5m 6m` (two spaces) | **E** | E |
| `TURNOVER £ 5M 6M` | **E** | E |
| `Turnover £ 5m 6m.` (trailing full stop) | **E** | E |

Performance: `_pmark` on 10k and 100k inputs (long space runs on either side of the break, 100k digits, `1,` repeated, `£\n` repeated, 100k blank lines) all finish under 50 ms. I found no catastrophic backtracking.

Leak check: `_pmark("Turnover £\n5m 6m")` returns `'Turnover £\x015m 6m'`, and `flat_passage` gives the same length. The marked text goes only to `figures_supported` (and from there to `_signed_cells_only`, `_negated_completion_vs_full` and the direction test). Reasons are static strings, and `CheckedClaim` stores the original quote. Nothing that is persisted or exported carries U+0001.

## Critical issues
**C-1. A model quote that differs from the passage skips the mark, so the O-2 invention still exports in production.** `claimcheck.py`, `_pmarked` (the `next(... _ANY_BREAK.sub(" ", p).find(quote) ...)` branch, about line 972).
- What happens: `quote_in_any` (line 2398) accepts a quote by token match. `_pmarked` finds it with exact `str.find`. Case, double spaces or a trailing full stop make `find` miss, and the fallback returns the unmarked quote. `_figures_supported` then reads `£5m` from the quote.
- Why it matters: the model writes the quote, and it is the thing being checked. Changing case or punctuation is ordinary model output, not an attack. The table above shows four ordinary variants that export.
- Fix (any one of these):
  - (a) If any passage was marked (`mk != kept`) and the quote is not found exactly, fail closed. Mark the quote with a flat form of `_PMARK_RE` in which a single space can stand in for the break run. This unbinds `£ X` in the quote whenever the same `£ X` shape follows a marked sign.
  - (b) Locate the quote with the same token matcher as `quote_in` and map its token span back to character positions in `mp`.
  - (c) When the quote is not found exactly and a passage was marked, pass the marked passage text in place of the quote.
- Add test rows for each quote variant above, in prod shape.

## Suggestions
- **S-1 (pipe tables).** `Fee £\n5 | 6` still binds and exports. The lookahead allows only `[ \t ]+` followed by a digit, `£` or a count noun, so a `|` cell separator is not covered. Pipe rows are a common table shape in extracted text. Consider adding `\|` (and possibly `;` or `,` followed by a digit) to the "another cell follows" alternative.
- **S-2 (raw-shape offset bug, latent).** When `passages[n] == kept[n]` and the text has line breaks (raw shape, test-only today), `i` is a position in `flat(p)` but is used to slice `m`, which still has multi-char break runs. Example: passage `Intro\r\n\r\n\r\nmore\n\n\nTurnover £\n5m 6m`, quote `Turnover £ 5m 6m`. The quote passed to `figures_supported` is `'more\n\n\nTurnover '`, which is garbage. In my probe it happened to block, but it is wrong text. Production always flattens `passages`, so this is not live. Still, either slice the flattened `mp` for the raw case or locate the quote in `p` itself.
- **S-3.** `find` takes the first occurrence. If the same flat quote appears twice and only one copy is marked, the result depends on order. This is minor. Fail closed by preferring a marked occurrence.
- **S-4 (tests).** Add rows for tab, NBSP before the break, multiple blank lines, U+2028, a two-row table with years, pipe rows, and the quote variants from C-1. All current t498 rows use a quote equal to `flat_passage(ev)`, which is why C-1 was not caught.
- **S-5.** `_pmarked` has no return type annotation, and its one-line `next(...)` with a walrus is hard to read. Split it into a small helper with a comment that says the quote is matched by position.
- O-4 (comment) is done. The new T-498 comment block is long on one line (line 3 of the block). Wrap it at about 150 characters.

## Scope check
- O-1 (prod-shape tests): done.
- O-2 (header `£` binds to the next cell): done when the model quote is exact. Not done for normal quote variants (C-1) or pipe rows (S-1).
- O-4: done.

---

## Re-check 1 (head aa658e63, fixes in 2ef818a1)

**Verdict: CHANGES** (a single remaining gap, small fix)

### Tests
- `pytest -o addopts="" -q -p no:randomly tests/test_tender_claimcheck_t496.py tests/test_tender_claimcheck_t497.py tests/test_tender_claimcheck_t498.py`: **192 passed in 14.53s**.

### Items from the first review
- **C-1 (loose quote): partly fixed.** `_pmark_quote` takes the marks from an exact match, and a quote that does not match exactly goes through `_pmark_flat`. I re-ran every C-1 variant, plus new ones: a trailing `;`, `;` with lower case, an NBSP after `£`, a lower-case pipe row, and a lower-case year table. All of them **block**. Claim `Turnover was £5m`, evidence `Turnover £\n5m 6m`: the quotes `turnover £ 5m 6m`, `Turnover  £ 5m 6m`, `TURNOVER £ 5M 6M`, `Turnover £ 5m 6m.`, `Turnover £ 5m 6m;` and `turnover £ 5m 6m;` give B, B, B, B, B, B.
- **S-1 (pipe rows): fixed.** `Fee £\n5 | 6`, `5|6` and `5 | £6` block in both shapes. The probe with quote `fee £ 5 | 6` also blocks.
- **S-2 (raw-shape slicing): fixed.** For `_pmarked('Turnover £ 5m 6m', [ev2], [ev2])`, with `ev2 = 'Intro\r\n\r\n\r\nmore\n\n\nTurnover £\n5m 6m'`, the result is now `'Turnover £\x015m 6m'`. Before the fix it was `'more\n\n\nTurnover '`.
- **S-3 (duplicate quote): fixed.** A marked occurrence now wins over an unmarked one. The code and test match.
- **S-4 (missing test rows): fixed.** Rows for tab, NBSP+`\n`, three newlines, U+2028, CRLF, the year table and pipe rows are present, in both prod and raw shape.
- **S-5 (readability): fixed.** `_pmark_quote` is split out with type hints, and the comment is wrapped.
- **Performance:** `_pmark_flat` and `_pmark` both finish in under 50 ms on 10k and 100k inputs (space runs, long digit runs, `1,` repeated, `£ ` repeated, ` | ` repeated).

### Honest loose quotes against a passage with the `£` attached (must export)
Claim `Our annual turnover in 2025 was £5m`, evidence `Our annual turnover in 2025 was £5m across all contracts`:
| Quote | Result |
|---|---|
| exact | E |
| lower case + `;` | E |
| upper case + `.` | E |
| lower case + `.`, passage also holds a marked `Year £\n2024 4m` | E |
| `£ 5m` loose, same passage with a mark | E |

All honest forms still export.

### New critical issue
**C-2. A merged-cell quote (the model drops the space after `£`) bypasses the fallback.** In `claimcheck.py`, `_PMARK_FLAT_RE = re.compile(r"(£)([ \t ]+)" + _PTARGET, re.I)` needs at least one space after `£`. When the model writes `£5m` for the passage's `£ 5m`, `quote_in_any` still accepts the quote (it compares tokens). The exact `find` misses. `_pmark_flat` does not match, so `£5m` binds in the quote:

| Claim | Evidence | Model quote | quote_in_any | Result |
|---|---|---|---|---|
| Turnover was £5m | `Turnover £\n5m 6m` | `Turnover £5m 6m` | True | **E** |
| Turnover was £5m | same | `turnover £5m 6m;` | True | **E** |
| Turnover was £2024 | `Turnover £\n2024 5m\n2025 6m` | `turnover £2024 5m 2025 6m` | True | **E** |
| Our fee is £5 | `Fee £\n5 \| 6` | `fee £5 \| 6` | True | **E** |

Writing `£5m` for `£ 5m` is normal model output, more likely than a change of case. Fix: change the separator to `([ \t ]*)` (zero or more) in `_PMARK_FLAT_RE`. It runs only when the quote does not match exactly and a passage carried a mark, and `_PTARGET` still requires a following cell, a year or a count noun. So `£5m across all contracts` stays bound, and the honest rows above keep exporting. Add the four rows above to `test_c1_model_quote_variants_block`.

### Suggestions
- **S-6.** In `test_s4_odd_break_shapes_block`, the clause `or ev.startswith("Turnover £\n5m\n")` makes the `£\n5m\n6m 7m` row always pass, so it tests nothing. Split that row into its own test that asserts the intended result: it exports, because a figure alone on its line is read as bound.
- **S-7 (accepted, fails closed).** Over-unbinding, as the builder notes. Claim `We charge £5,000`, passage `We charge £ 5,000 6 staff\nYear £\n2024 4m`, loose quote `we charge £ 5,000 6 staff`: the result is B. The exact quote would export. This is rare and fails closed, so it is acceptable.

---

## Re-check 2 (head dd4b19c9, fix in ec74644e)

**Verdict: PASS**

### Tests
- `pytest -o addopts="" -q -p no:randomly tests/test_tender_claimcheck_t496.py tests/test_tender_claimcheck_t497.py tests/test_tender_claimcheck_t498.py`: **198 passed in 20.20s**.
- I did not rerun the full suite. The builder reports 0 failed on this tree.

### C-2: fixed
In `_PMARK_FLAT_RE`, the space after `£` is now optional (`[ \t ]*`). It still runs only when the quote does not match exactly and some passage was marked. Probes, production shape (B = blocked, E = exported):

| Case | Claim | Evidence | Model quote | Result |
|---|---|---|---|---|
| merged cells | Turnover was £5m | `Turnover £\n5m 6m` | `Turnover £5m 6m` | B |
| merged cells + `;` | same | same | `turnover £5m 6m;` | B |
| merged year | Turnover was £2024 | `Turnover £\n2024 5m\n2025 6m` | `turnover £2024 5m 2025 6m` | B |
| merged pipe | Our fee is £5 | `Fee £\n5 \| 6` | `fee £5 \| 6` | B |
| merged + tab (new) | Turnover was £5m | `Turnover £\n5m 6m` | `turnover £5m\t6m` | B |

### Honest no-space loose quotes (A = `Our annual turnover in 2025 was £5m across all contracts`)
| Case | Claim | Passage | Quote | Result |
|---|---|---|---|---|
| loose | ... was £5m | A | A lower case + `.` | E |
| loose, mark elsewhere | ... was £5m | A + `\nYear £\n2024 4m` | A upper case + `;` | E |
| exact, mark elsewhere | ... was £5m | same | A | E |

### Wrong values must not export after the quote is unbound (passage A + `\nYear £\n2024 4m`, loose quote)
| Claim | Result |
|---|---|
| ... was £6m | B |
| ... was £4m (the figure in the marked row) | B |
| ... was £2024 | B |
| `Turnover was £6m` against the attached row `Turnover £5m 6m in the two years` + mark elsewhere | B |

Unbinding the quote never introduces a new pound figure. It only removes one, so it cannot make a wrong value pass.

### Accepted cost (fails closed, same as S-7)
Claim `Turnover was £5m`, attached row `Turnover £5m 6m in the two years` plus a mark elsewhere in the passage:
- exact quote: E
- loose quote: **B**

An honest loose quote of a one-line attached row of cells blocks when some other line carries a header `£`. This is rare, safe, and recoverable: the writer re-quotes. It does not block the merge.

### S-6: fixed
The vacuous `or` is gone. The row `Turnover £\n5m\n6m 7m` now has its own test, `test_s6_figure_alone_on_its_line_keeps_the_t497_reading`, which asserts that it exports in both shapes.

### Remaining non-blocking notes
- The count-noun list is finite (`£\n12 cleaners` still binds), as the build note says.
- The over-unbinding described above.
