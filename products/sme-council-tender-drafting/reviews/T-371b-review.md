# T-371b review: labelpairs F3 (sentence tail) and F2 (year blocks)

Branch `p/sme-council-tender-drafting/T-371b`, code head 794a9f64 (local head 51cd368d only adds a board line). Compared against `origin/main` in a detached worktree.

**Verdict: CHANGES.** The F3 sentence-tail rule (step 1b) is fail-open. It lets invented claims that main blocks export.

## Summary
- F2 (year headings, `Pair.hyear` and `_year_block_blocked`) only adds blocks. All my year probes blocked or exported the same way as main, except one extra correct block ("Year 2021" heading, flat). I found no F2 fail-open.
- F3 (`Pair.tail` and `_figure_blocked` step 1b) unblocks a figure whenever **any** holder pair's tail shares **one** stem with the claim words next to the figure. Step 1b runs **before** the year checks (step 2) and before the label check (step 3). Common tails such as "last year", "hours of report", "people employed" and "across sites" therefore switch off main's label and year protections.
- The builder says "invented block->export: 0". That holds for the builder's probe sets and grids, but none of them have values with prose tails, so the risk was never tested.

## Critical issues

### C1. Step 1b lets invented claims export when the evidence value has a short prose tail
`app/backend/app/tender/labelpairs.py`, `_figure_blocked` step 1b (the `tails = [p.tail ...]` block, about lines 284-289), together with `_prose_tail` (about line 176).

Probes run through the full rules (`tests.test_tender_planclaims_t361._run`, then `cc.blocking`). Each probe used the raw passage and its flattened form. Results are main -> branch:

| id | invented claim | evidence | main | branch |
|---|---|---|---|---|
| T1 | Our profit was £1.2m last year. | `Turnover: £1.2m last year. Profit: £0.3m last year.` | block/block | **export/export** |
| T5 | Our turnover was £0.3m last year. | same | block/block | **export/export** |
| T2 | We have 52 sites. | `Staff: 52 across sites. Sites: 3 Vans: 9` | block/block | **export/export** |
| T7 | Graffiti is removed within 24 hours. | `Fly-tipping removal: 24 hours of report.` / `Graffiti removal: 72 hours of report.` / `Dead animal removal: 48 hours` | block/block | **export/export** |
| T3 | We employed 22 people in 2021. | `Staff 2021: 18 people employed. Staff 2022: 22 people employed.` | block/block | **export/export** |

Why it matters: these are exactly the invented-claim leaks the checker exists to stop, and the evidence wording is ordinary for tenders ("£1.2m last year", "24 hours of report"). T3 also bypasses main's existing wrong-year check (`p.year`, step 2), not only the new F2 rule. T7 is the X05 hours family again, with a full-stopped tail. Main blocks every one of them, so merging this would weaken the gate.

Fix (direction, the builder owns the design):
1. Move step 1b after step 2, so a tail never overrides a year mismatch. That fixes T3.
2. Narrow step 1b to the H04 shape it was built for. Rescue only when the first tail word, the unit right after the value, is the word the claim attaches to the figure **and** names another pair's label in the run ("6 **staff** left" next to `Staff: 52`). That is the only case where the false block happens. Every leaking probe above fails that test: "last", "hours", "across" and "people" are not other labels. A stricter alternative is to rescue only when the holder's own label shares no stem with any label in the run and the claim does not name the holder's label.
3. Add T1, T2, T3, T5 and T7 (raw and flat) to `F3_INV` in `tests/test_tender_labelpairs_t371b.py`. Add a grid that gives values prose tails, so that "0 invented block->export" is actually measured for this rule.

## Suggestions (non-blocking)
- S1. F2 does not bind colon headings (`2021: Staff: 18 ...`, probe T10) or year columns (`2021 2022` table, T14). Both export on main and on the branch. This is documented as fail-closed, but it is really "not covered", so record it as a known gap in the build note or in HURDLES.
- S2. `_year_heading`'s flat-text branch takes any year word in front of the label words, prose included ("as at 2022 Staff: 22"). The builder flags this. My honest probes H3 to H9 (mixed years, FY spelling, reversed block order, "by 2023") returned the same verdicts as main, so I found no regression. Keep an honest mixed-year probe in the test file anyway.
- S3. `_year_block_blocked` checks each holder against the whole run, which costs holders x run (run is capped by CAP_PAIRS, so it is bounded). That is fine. The `_lstems(_no_years(h.p_words))` result could be computed once per pair, but that is optional.
- S4. The nits (S1 `id(t)` comment, S2 timing comment, S4 typing) are done as asked.

## Evidence
- `/home/user/venv-t371b/bin/python -m pytest -o addopts="" -q tests/test_tender_labelpairs_t371b.py tests/test_tender_labelpairs_t371.py tests/test_tender_labelpairs_t365.py`: **292 passed, 1 xfailed** in 13.5 s. This includes `test_evidence_growth_near_linear`.
- `pytest -n 3` over every `tests/test_tender_*claim*`, `test_tender_labelpairs*` and `test_tender_planclaims*` file: **11301 passed, 59 skipped, 31 xfailed, 0 failed** in 271 s.
- I did not rerun the full Postgres suite. The builder reports 13932 passed / 0 failed. The blocking issue is a gap in test coverage, not a failing test.
- Adversarial probe set: 27 probes x 2 forms (18 invented, 9 honest). Branch vs main: **5 invented block->export (10 verdicts)**, 1 invented export->block (T12, `Year 2021` heading, flat, correct), 0 honest changes.
