# T-317b review: S315-04 full n/m completion exemption (step 1)

Branch `p/sme-council-tender-drafting/T-317b` (code 9a6119de, tip 1111959e) vs `main`. Reviewer: `reviewer` agent, 2026-12-03.
Scope: `_full_count_completion` in `app/backend/app/tender/claimcheck.py` (lines 1121, 1127-1157) and
`tests/test_tender_claimcheck_t317.py`.

## Verdict: CHANGES

Every leak row from attempt 1 (review C-rows, security F2 and F4) now blocks, and the honest S315-04 targets export. But a new
40-row grid (`reviews/T-317b-attack.py`) finds **14 invented claims that block on main and export on the branch**. The bar
("no invented claim that blocks on main may export") is not met. The guards check only the label words being present and the
2-word window beside the figure. Everything else in the claim (another course, a quantifier, a modal, "lapsed") is unchecked.
On main the wrong-column verdict was blocking all of these, by accident.

## Evidence

- `tests/test_tender_claimcheck_t317.py`: **29 passed, 5 xfailed** (2.8 s). This matches the build note.
- Claimcheck test files (`-k claimcheck`, -n 4): **6782 passed, 51 xfailed, 1 failed**. The failure is
  `test_tender_claimcheck_t287.py::test_code_scan_still_linear`, a timing-ratio test on `_blank_present_codes` (untouched code).
  It passes alone (1 passed, 0.9 s), so it is load flake, not this change. Full suite not re-run. The builder reports
  8890 passed / 0 failed.
- The attempt-1 grid `reviews/T-317-attack.py` gives 0 NEW LEAK on the C rows. C8 ("in 2 years") now blocks, and C6 and C9 are fixed.
- New grid, run as `python reviews/T-317b-attack.py <main backend (git archive of main)> <branch backend>`, venv /tmp/V317.
  It goes through the full `apply_rules` + `blocking` path. E8 is the demo training matrix; the synthetic matrices (A rows, D rows) have the same shape.

| case | claim (cited E-8 unless noted) | quote | main | branch | note |
|---|---|---|---|---|---|
| H1 honest S315-04 | All 16 have completed conflict management training | conflict row | BLOCK | export | fixed |
| H2 honest induction | All 102 have completed induction training | induction row | BLOCK | export | fixed |
| A1 | All 16 have completed conflict management training | `16 / 16` under "Staff booked", Complete `75%` | BLOCK | BLOCK | |
| **A2** | All 16 have completed conflict management training | `16 / 16` under "Staff required / staff in group", Completed `12` | BLOCK | **export** | **NEW LEAK** |
| A3 | (same) | Enrolled `16 / 16`, Completed `12 / 16` | BLOCK | BLOCK | |
| A4 | (same) | Places offered `16 / 16`, Complete `0%` | BLOCK | BLOCK | |
| B1-B3, B5 | Only one of / All but two of / Half of / Few of the 16 have completed ... | conflict row | BLOCK | BLOCK | |
| **B4** | Some of the 16 have completed conflict management training | conflict row | BLOCK | **export** | **NEW LEAK** |
| **B6** | Over 16 have completed conflict management training | conflict row | BLOCK | **export** | **NEW LEAK** |
| **B7** | Under 16 have completed conflict management training | conflict row | BLOCK | **export** | **NEW LEAK** |
| B8-B10 | More than 16 / Almost all 16 / Hardly any of the 16 ... | conflict row | BLOCK | BLOCK | |
| **B11** | 16 will complete conflict management training | conflict row | BLOCK | **export** | **NEW LEAK** |
| **B12** | 16 can complete conflict management training | conflict row | BLOCK | **export** | **NEW LEAK** |
| B13-B16, B18, B20 | cannot / havent / mustnt / still to / zero of / nobody among | conflict row | BLOCK | BLOCK | |
| B17 | 16 are awaiting completion of ... | conflict row | export | export | pre-existing |
| **B19** | All 16 had completed conflict management training, but it has lapsed | conflict row | BLOCK | **export** | **NEW LEAK** |
| **C1** | All 16 have completed conflict management **and chainsaw** training | conflict row | BLOCK | **export** | **NEW LEAK** (chainsaw 4/8) |
| **C2** | All 102 have completed induction **and GDPR** training | induction row | BLOCK | **export** | **NEW LEAK** (GDPR 97/102) |
| **C3** | All 8 have completed working at height **and chainsaw** training | WaH row | BLOCK | **export** | **NEW LEAK** |
| **C4** | All 78 have completed manual handling **and COSHH awareness** training | manual handling row | BLOCK | **export** | **NEW LEAK** (COSHH 76/78) |
| C5 | All 22 fire marshals have completed emergency first aid training | fire marshal row | export | export | pre-existing |
| **C6** | All 24 have completed lone working **and conflict management** training | lone row | BLOCK | **export** | **NEW LEAK** (conflict is 16/16) |
| D1 | All 16 have completed chainsaw training (E-1) | figure-first table, label cell `16 / 16` | BLOCK | BLOCK | |
| D2 | honest version of D1 | (same) | BLOCK | export | fixed |
| E1 | All 16 (100%) have completed ... | conflict row | export | export | |
| E2-E4, E6 | all 16 of 24 / sixteen ... within 2 years / 16 cleaners / empty quote | | BLOCK | BLOCK | |
| E5 | prose quote "...16 security" | | export | export | pre-existing |

Totals: 14 NEW LEAK, 3 honest fixed, 4 pre-existing leaks (same on main, so out of scope).

## Critical issues

1. **CRITICAL: the label guard is a subset test, so the claim can add courses. `claimcheck.py:1151-1154`.** Rule (d) checks
   that the row's label words are all in the claim, but never the reverse. "All 16 have completed conflict management and
   chainsaw training", quoted against the conflict row, exports. So do C2 to C4 and C6, where the extra course is under 100%
   in the same matrix. Rule (e) does not catch it either, because it looks only at the 2 words beside the figure (`cs` from
   `_near_words(k=2)`) and the course names sit further away. This is the shape the model is most likely to write ("X and Y
   training"), and the false part is the figure's binding to a course, which is exactly what the column rule protected.
   Fix: check every content word of the claim, not just the near window. Drop stop words, `all`, `complet*`, `train*` and
   the citation markers. Whatever is left must be a subset of the quoted row's stems (optionally plus the table header's
   stems). Must-block tests: C1, C2, C3, C4, C6, B19.

2. **HIGH: stop-word quantifiers and modals beside the figure pass rule (e). `claimcheck.py:1155-1157`.** `_STOP_STEMS`
   contains "some", "over", "under", "can", "will" and "one". So "Some of the 16 / Over 16 / Under 16 have completed" and
   "16 will / can complete" leave `rest` empty and export. These misstate the count or the tense of completion. The negation
   regex cannot catch them because they are not negations.
   Fix: accept only the bare form. Before the figure, allow only nothing, `all`, `and all`, `all of the` or `the` (after
   blanking citations). After the figure, require a past or perfect completion verb, i.e. a token `completed` with an
   optional `have` / `has` / `had` and an optional noun from the row. Must-block tests: B4, B6, B7, B11, B12.

3. **MEDIUM: rule (a) treats any n == m cell as "all completed", whatever its column is headed. `claimcheck.py:1146-1149`.**
   In A2 the 16 / 16 sits under "Staff required / staff in group" and the claimed "Completed" column holds `12`. The branch
   exports "All 16 have completed". This does not happen on the demo library (its n/m column is "Staff trained"), but the
   checker runs on every customer's own matrices. A1 and A4 block only because a `%` cell happens to differ.
   Fix: grant the exemption only when the column the claim names (the header that set `wrong`) holds `100%` (or n/n) in this
   row, or when the n/m cell's own header has a trained/complete stem. Must-block test: A2.

## Suggestions

- The `rest` check can only be as strong as `_near_words(k=2)`. Once issue 1 is fixed, rule (e) is redundant. Keep one
  clause-wide subset test instead of two partial ones.
- The new grid is not in the test file. Add these rows to `LEAKS` (A2, B4, B6, B7, B11, B12, B19, C1 to C4, C6) and the
  still-blocking ones as regression guards (A1, A3, A4, B1 to B3, B5, B8 to B10, B13 to B16, B18, B20, D1).
- Pre-existing gaps (not caused by this branch, follow-up): B17 "awaiting", C5 (a different course claimed against the fire
  marshal row), E5 (a prose quote with a bare 16), and the three strict-xfail negations.
- `test_code_scan_still_linear` is timing-sensitive under `-n 4`. Consider a looser ratio or `@pytest.mark.serial`.
- Maintainability is fine: the docstring explains each guard, and the negation unit test is a good pin.

## What would make this PASS

Issues 1 to 3 fixed, the 14 NEW LEAK rows blocking on the branch, H1/H2/D2 and the 5 honest test variants still exporting,
and the T-317 / T-293e grids re-run with 0 invented flips.
