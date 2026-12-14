# T-371b build: labelpairs F3 (honest false block) and F2 (year blocks), nits S1 S2 S4

Branch `p/sme-council-tender-drafting/T-371b`, from `origin/main` (f6170c08). Files: `app/backend/app/tender/labelpairs.py`, `tests/test_tender_labelpairs_t371b.py` (new), `tests/test_tender_labelpairs_t371.py` (S2 comment).

## F3: a sentence after a colon is not a label value (R-H04)
`Note: 6 staff left. Staff: 52 Offices: 3` was read as the run Note=6, Staff=52, Offices=3, so the honest claim "We lost 6 staff." looked like the figure 6 bound to the wrong label (Staff names it better).
- `Pair.tail` (new): the 2 to 4 alphabetic words after the value that end in a full stop followed by a space or the end. A unit ("24 hours"), a next label or a table cell never ends that way. Bounded scan of at most 5 words, so reading stays linear.
- `_figure_blocked` step 3a (round 2, after review C1): the rescue runs AFTER the year checks (steps 2 and 2b) and only for the H04 shape: the sentence's first word (the unit right after the value, "staff" in "6 staff left") is in the claim words next to the figure AND is the label of another pair in the same run (`Staff: 52`). Round 1 rescued on any shared stem, before the year and label checks, which let T1, T2, T3, T5, T7 export ("last year", "across sites", "people employed", "hours of report"); none of those tails is another pair's label.
- Block-removing only for claims that repeat the sentence. Invented guards that must still block (all pass): `We have 52 offices.` and `We have 3 staff.` against the same note, and the X05 hours case (one-word tail, no full stop).
- R-H05 ("Founded in 2009, we employ N people"): I could not reproduce a block with `labelpairs.unbacked` or the full rules on 40+ variants (flat, raw, heading, Founded: pairs, year-led claims). Every variant that holds the figure in prose exports on main already, because a figure that also stands in prose is "free". Without the original passage I did not guess a rule. Not fixed, please attach the exact R-H05 text if it is still blocking. Variants are in the scratch notes only; the closest block I found (`Founded: 2009 People: 12 Employees: 52`, claim "we employ 52 people") is an ambiguous label tie, not an honest case.

## F2: year-block layouts (R-I15)
- `Pair.hyear` (new): the year heading a pair sits under. Raw text: the line before the label is only a year token (`2021`, `FY2021/22`); flat text: a year word in front of the label words. It stays in effect for the following pairs until the next heading and resets when a run closes (`_year_heading`).
- `_figure_blocked` step 2b (`_year_block_blocked`): block only when all of these hold: the claim has one year in the figure's clause and the figure is not itself a year; every holder of the figure has a `hyear` and none matches the claim's year; the claim words name the holder's label; and the run has a pair of the same label (year tokens ignored) under the claim's year that holds another value. Anything missing returns "not blocked".
- Only adds blocks. Year headed with a colon (`2021:`) splits runs and is not bound (fail closed).

## Nits
- S1: comment in `_figure_index` on why `id(t)` is safe.
- S2: comment of `test_evidence_growth_near_linear` now says the floor makes it an absolute 0.12 s bound when small is under 10 ms.
- S4: `_figure_blocked`'s `index` is typed, and the holders dict key is `str | None`.

## Verdict comparison vs main (f6170c08), raw and flat
Probe set: 104 probes x 2 forms = 208 verdicts: the 36 T-365 twins, EXTRA_INV/EXTRA_HON, R2_HON/R2_INV, the 23 T-361 plan-claim twins, and the 20 new T-371b probes (reviews/T-365-review.md R-H04 and R-I15 families).
- honest block->export: 6 (H04-a, H04-b, H04-d, raw and flat).
- invented export->block: 14 (I15-a to I15-g, raw and flat).
- invented block->export: **0**. Honest export->block: **0**. Other changes: 0.
- Grid 1 (T-371 random generator, seeds 371, 1, 2, 30,000 each = 90,000 cases): 0 verdict differences (4,306 blocked on both). It has no year headings or notes, so it checks that nothing else moved.
- Grid 2 (20,000 seeded year-block layouts, raw and flat, truth known by construction; 18,602 usable): honest claims 6,902: 64 blocked on both main and branch (the identical 64: flat first-label "Net profit" cases, pre-existing, not touched), 0 new. Invented claims 11,700: blocked 92 on main, 4,010 on branch. 0 invented block->export, 0 honest export->block.
- T-346 run_attack was not rerun (labelpairs verdicts there are covered by the twin and grid sets above).

## Tests
- `tests/test_tender_labelpairs_t371b.py`: 42 passed (honest exports, invented blocks, reader unit checks, "claim must name the label"). On main the F3 honest probes and all F2 invented probes fail, so they are real flips.
- labelpairs files together (t365, t371, t371b): 292 passed, 1 xfailed (the strict H11, pre-existing).
- Full backend suite on head 1ccae102 (code identical to the final head; the later commit only adds this note): `python -m pytest -n 3 -o addopts="" -q` in app/backend, venv `/home/user/venv-t371b`, local Postgres 16: **13932 passed, 73 skipped, 31 xfailed, 0 failed** in 497 s.

## Risky, for the reviewer
- F2 step 2b: a sticky year heading in flat text can come from prose ("... as at 2022 Staff: 22"). It needs a second heading year holding the same label with another value and a claim naming that label with the other year, so honest exposure is a claim that mixes years, e.g. "Since 2021 staff have grown to 22".
- F3 step 1b: a sentence tail that shares a stem with the claim unblocks that figure; the other figures of the claim are still checked.

## Round 2 (review C1)
- Probe script of the reviewer, main vs branch (27 probes x raw/flat): identical except T4 and T12 (invented, export->block, correct F2 flips). T1, T2, T3, T5, T7 block raw and flat again. Added to `F3_INV` (raw and flat).
- Prose-tail grid (40,000 seeded cases, 2 forms, evidence values with tails such as "last year", "across sites", "hours of report", "people employed", "staff left", optional `Note:` sentence): export->block 0. block->export 250 of 8,584 main blocks; every one is a claim that repeats the evidence sentence ("N depots" against "N% depots closed" under another label, with `Depots:` in the run), i.e. the H04 shape this rule is meant to rescue (checked by script: the claim figure is followed in the evidence by a word of the claim). None is a T1 to T7 type leak (no tail rescue when the first tail word is not a label of the run).
- Known gaps (review S1, not covered, exports on main too): colon year headings (`2021: Staff: 18 ...`) and year columns (`2021 2022` tables).

## Round 3 (review re-check 1, C2): F3 rescue dropped
The sentence-tail rescue (step 3a, `Pair.tail`, `_prose_tail`) failed review twice (C1, then C2: invented A1 to A8 export). It is removed. F2 and nits S1/S2/S4 stay.
- R-H04 honest probes (H04-a, b, d, raw and flat) are now a strict xfail (`test_h04_honest_false_block_known`): they block on main and still block. F3 stays open as a low follow-up (R-H05 not reproducible).
- Invented set now has T1 to T3, T5 to T7 and A1 to A9, raw and flat; all block. T4 raw is not in it: it exports on main too (known F2 raw gap with a "staff in post." tail); T4 flat and A9 block.
- Full suite on this head: 13954 passed, 73 skipped, 37 xfailed (31 + 6 H04 strict), 0 failed. Reviewer probes, main vs branch: probe.py differs only in T4 flat and T12 flat (invented, export->block); probe2.py differs only in A9 (invented, export->block, F2). 0 invented block->export.
