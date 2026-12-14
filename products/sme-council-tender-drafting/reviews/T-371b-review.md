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

## Re-check 1 (head 53ff230f): CHANGES

The fix moves the tail rescue to step 3a, after the year checks, and limits it to one shape: the first tail word is a claim word next to the figure and also a word in another pair's label in the run. This closes T1, T2, T3, T5 and T7, which now block in raw and flat form and are in `F3_INV`. Test run in a separate worktree: the three labelpairs files give **302 passed, 1 xfailed**. I did not rerun the full suite; the builder reports 13942 passed.

### C2 (blocking). Step 3a still lets invented claims export when the tail's first word is a unit that a qualified label shares
`labelpairs.py` step 3a, the `u <= cwt and any(... u <= _lstems(q.p_words) ...)` test. Step 3a only checks that the **first** tail word matches some other label. It never checks the qualifiers that tell the two figures apart: owned or leased, trained or employed, London or Leeds, permanent or agency. It also ignores the holder's own label. New probes, main -> branch, raw/flat:

| id | invented claim | evidence | main | branch |
|---|---|---|---|---|
| A1 | We trained 52 people. | `Staff: 52 people employed. People trained: 40 Offices: 3` | BB | **EE** |
| A2 | We own 31 vehicles. | `Vehicles: 31 vehicles leased. Vehicles owned: 12 Depots: 4` | BB | **EE** |
| A3 | We have 52 staff. | `Contractors: 52 staff hours weekly. Staff: 18 Offices: 3` | BB | **EE** |
| A4 | We employ 40 permanent staff. | `Agency: 40 staff on call. Permanent staff: 18 Offices: 3` | BB | **EE** |
| A5 | Our profit was £1.2m. | `Turnover: £1.2m profit forecast. Profit: £0.3m Staff: 9` | BB | **EE** |
| A6 | We run 12 vans in London. | `Fleet: 12 vans in Leeds. Vans in London: 3 Depots: 2` | BB | **EE** |
| A8 | We have 9 complaints a month. | `Compliments: 9 complaints withdrawn. Complaints: 30 Staff: 4` | BB | **EE** |

Every one of these is a claim that the evidence contradicts. In each, the claim's own words name the competing label (`Vehicles owned`, `People trained`, `Vans in London`, `Permanent staff`) more fully than the tail does. These are ordinary tender phrasings, so this is the same class of leak as C1, only narrower.

### The builder's 250-case grid result ("We lost 31m depots." vs `Offices: 31m depots closed.` with `Depots: 8`)
This is probe A7: main blocks it, the branch exports it. I count it as **ambiguous at best, not a clean honest rescue**. The value sits under a real quantity label (`Offices`), not a note-like label (`Note`, `Remark`). The run has its own `Depots` value (8). The only thing tying 31m to depots is a tail word. Structurally, A2, A3 and A6 are the same case, and those are clearly invented. So "every one of the 250 is the H04 shape" does not show they are honest. The grid's check, "the claim figure is followed in the evidence by a word of the claim", is exactly the condition A1 to A8 also meet. Main blocking these 250 is the fail-closed outcome. Keeping that block costs a rare honest false block. Removing it brings back invented leaks.

### Fix direction
1. Rescue only when the claim words that hit the competing label `q` are **all** inside the tail stems, so the claim names `q` no more than the sentence does. That blocks A1, A2, A4 and A6 ("owned", "trained", "London" and "permanent" are not in the tail) and keeps H04-a to H04-d.
2. Also require that the holder's own label is not itself a quantity label that the run or the claim could mean. One generic test: the holder's label shares no stem with any other label of the run and has no word that also appears as a tail or unit word anywhere in the evidence. If that cannot be made generic, drop the rescue for holders whose label is a plural noun or a noun phrase. That closes A3, A5, A7 and A8. If no safe rule exists, mark H04 as a strict xfail like H11: a rare honest false block is the acceptable side.
3. Add A1 to A8 to `F3_INV`. Re-label the 250 grid cases as "ambiguous, must stay blocked" unless the holder's label is note-like.

F2 is unchanged and still has no fail-open. A9 (`2021` heading with a `staff in post.` tail, wrong year claimed) now blocks correctly, where main lets it through.

Evidence: probe script `scratchpad/probe2.py`, 17 probes x 2 forms. Branch vs main: 8 invented probes go from block to export (16 verdicts), 1 invented probe newly blocks (A9), and 1 honest probe goes from block to export (H1, the intended fix).

## Re-check 2 (head eb458681): PASS

The builder dropped the F3 sentence-tail rescue. The branch is now the F2 year-heading binding plus nits S1, S2 and S4. H04 is a strict xfail, and T1 to T7 and A1 to A9 are in the invented set.

- **No tail rescue left:** in `git diff origin/main...eb458681 -- '*.py'`, the only line mentioning "tail" is the H04 xfail reason. `Pair.tail`, `_prose_tail`, `_TAILWORD` and step 1b/3a are all gone.
- **Tests:** the three labelpairs files (t365, t371, t371b) give **314 passed, 7 xfailed** (H11 plus the strict H04 xfails). Run in a fresh detached worktree with `/home/user/venv-t371b`. I did not rerun the full suite; the builder reports 13954 passed / 0 failed.
- **Probes vs main** (probe.py 27, probe2.py 17, and a new probe3.py with 14 extra F2 cases; 58 probes x raw/flat): **0 invented block->export, 0 honest changes.** 7 invented probes go from export to block (T4 and T12 flat; A9; F1, F4, F6, F7).
- **New F2 probes:**
  - Now blocked: a text line between the year heading and the pairs (F1), a year-first claim "In 2021 staff numbered 22" (F6), reverse year order (F7), and a claim naming two years (F4).
  - Honest cases still export: year-first (F10), `2021/22` (F11), a heading in prose (F12), "Founded 2009." in front of the blocks (F13), and no year in the claim (F14).
  - Not bound, the same as main, so no leak is introduced: the same year twice (F3), a bare `2021/22` heading without `FY` (F5), and a mixed heading with an inline year label (F8).
- **Non-blocking follow-ups:**
  1. Bind a bare `2021/22` heading line (F5). Today only `FY2021/22` is bound in this layout.
  2. Colon headings and year columns (T10, T14) are still not covered; see S1 above.
