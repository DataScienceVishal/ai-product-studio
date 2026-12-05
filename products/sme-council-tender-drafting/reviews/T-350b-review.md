# T-350 slice 2 review: planclaims (plan as delivered, wrong FY column, restated figure, '000 unit)

Reviewer: opus, 2026-12-05. Branch `p/sme-council-tender-drafting/T-350b` at 96d90139. I compared it with a worktree of origin/main at 7cc0b3b0. Its backend code is identical to df4fa616, the builder's base.

Scope:
- `app/backend/app/tender/planclaims.py` (new)
- the call in `claimcheck._figures_supported` (claimcheck.py:1045)
- `tests/test_tender_claimcheck_t350b.py`
- `eval/probes/T-350b-dev/probes.py`

I read T-350b-build.md and NEXT-T-350b.md first. I ran the sealed set `eval/probes/T-346/`. This review names sealed rows by id and class only.

## Verdict: CHANGES

The module is safe to have on main, but it is not done.
- **Safe:** it is block-only. There is 0 block->export on the sealed set, the harness and my fresh rows. It adds no measurable time: at most 12 ms on a 400-row adversarial passage, and 0 exceptions in 3,000 fuzz calls.
- **Target rows:** only 2 of the 4 sealed target rows now block. T346-030 and -052 block. **T346-033 (FY comparison) and T346-068 ('000 on a non-£ unit) still export.**
- **Fresh leaks:** 9 of my 19 fresh invented rows still export.
- **Honest over-blocks:** the slice blocks 6 of my 16 honest twins that main exports. The cause is class 1's `\w+ed` catch-all and its nearest-word classifier.

## Evidence

### Tests
- `pytest -n 2 tests/test_tender_claimcheck_t350b.py t350 t346 t304`: **942 passed, 27 skipped, 0 failed** (42 s). This matches the builder.
- I did not run the full suite, as instructed.

### Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)
Each row is fed as `<claim> [E-2].` with evidence `{2: passage}`, as in run_attack.py.
- **raw:** run_attack style.
- **flat:** `" ".join(x.split())` applied to the claim and the passage.
- **kept:** production form, `keep_lines` plus `flat_passage`, as check_draft does.

| Form | INV block (main / branch) | HON block (main / branch) | INV block->export | export->block | errors |
|---|---|---|---|---|---|
| raw | 90 / **92** | 39 / 39 | **0** | 2 (030, 052) | 0 |
| kept | 90 / **92** | 39 / 39 | **0** | 2 (030, 052) | 0 |
| flat | 90 / 91 | 39 / 39 | **0** | 1 (052) | 0 |

Target rows:
- **030** (plan as delivered) blocks raw and kept. It exports flat: the table becomes one line, and planclaims cannot read one-line tables.
- **052** (pre-restatement) blocks in all three forms.
- **033** (wrong FY column) exports in all forms. The claim compares two FYs with "from ... to", so `_CMP` skips class 2 (planclaims.py:159).
- **068** ('000 dropped) exports in all forms. The unit is not £, and the header marker is `(000)`. Neither is handled (planclaims.py:239, 277).

Other results:
- Still-exporting INV rows on the branch: 033 and 068 only.
- No HON row changes. Max time per row is 5.5 ms on both trees.
- The sealed set is unedited.

### T-351 harness (`reviews/T-351-compare.py --child`, main vs branch, call by call)
- 4,950 calls: **block->export 0, export->block 2**. Both flips are T-293d-r4 "Eastvale runs 30 hired vehicles" in kept form. This matches the builder.
- The block is right in substance: a planned figure is stated as fact.
- But it fires only because "hired" ends in -ed. The same claim without the adjective ("Eastvale runs 30 vehicles", fresh A7) still exports.

### Fresh rows (`reviews/T-350b-fresh.py`, 19 INV and 17 HON, not taken from the builder's probes)
Totals:

| Form | INV blocked (main / branch) | HON blocked (main / branch) |
|---|---|---|
| kept | 7 / 10 | 1 / **7** |
| raw | 7 / 10 | 1 / **7** |
| flat | 7 / 8 | 1 / 6 |

There is 0 block->export in any form.

**INV newly blocked:**
- A1: "projection" column
- A5: "2030 goal"
- B4: hyphenated `2023-24` column

**INV still exporting on the branch (kept form):**

| # | Class | Claim / evidence | Why |
|---|---|---|---|
| A2 | 1 | "Resident satisfaction is 88%." / "Our ambition is ... 88% by March 2026." | present tense: no past word |
| A3 | 1 | "We now operate 30 electric vans." / "By 2026 we intend to operate 30 ..." | present tense |
| A7 | 1 | "Eastvale runs 30 vehicles." / `\| Fleet \| Planned \|` | present tense (the harness row without "hired") |
| A4 | 1 | Actual/Target table flattened to one line `\| Measure \| Actual 2024/25 \| Target 2025/26 \| \|---\|...\| \| Calls ... \| 81% \| 90% \|` | a one-line table starts with `\|`. `_tables` needs 2+ lines and `_prose_lines` drops it, so no class sees it |
| B3 | 2 | the same one-line shape for an FY table | same |
| B2 | 2 | "Staff numbers were 82 in 2023/24." / prose "In 2023/24 staff numbers were 70, and in 2024/25 they were 82." | class 2 reads tables only |
| C1 | 3 | "... now £2.9m, down from the £3.2m first published." | "first published" is not in `_SUPERSEDED` |
| C2 | 3 | "£410k (amended; £450k as initially reported)" | "initially" and "amended" are missing |
| D2 | 4 | "We collected 18 tonnes" / `\| Tonnes ('000) \|` 18 | non-£ unit (same class as T346-068) |

Main already blocks A6, B1, C3, D1, D3 ("£m" header), D4 (one-line, "in £ thousands") and D5.

**HON newly blocked (export on main, block on the branch):**

| # | Claim / evidence | Cause |
|---|---|---|
| H3 | "We have scheduled 40 inspections for 2025/26." / "We aim to complete 40 inspections in 2025/26." | `\w+ed` ("scheduled") counts as past wording |
| H4 | "The council allocated £2.3m to the programme." / `\| 2024/25 Budget \|` £2.3m | "allocated" |
| H5 | "The contract specified 95% on-time delivery." / "Target: 95% ..." | "specified" |
| H11 | "Our approved programme of 12 schemes is fully funded." / "The 2025/26 capital plan includes 12 schemes." | "approved", "funded" |
| H13 | "We achieved 95% on-time delivery in 2024/25." / "In 2024/25 performance exceeded the target at 95%." | the nearest word before 95% is "target", so it is read as plan. "exceeded" is ignored |
| H14 | "Agency spend was £540k in 2024/25." / "Agency spend finished under budget at £540k in 2024/25." | "budget" is nearest, so it is read as plan |

H12 ("published a target") and H15 to H17 ("beat our plan with", "in line with the plan of", "reached the 98% target") export correctly.

**Builder risk 4 (`-ed` breadth).** The over-block needs two things:
- the claim has any `-ed` word not on the 10-word `_NOT_PAST_ED` list, and has no plan word;
- every occurrence of the figure in the evidence is classified as plan.

In tender prose this is common: a bidder restates its commitments with allocated, scheduled, approved, funded, specified, contracted, earmarked or ring-fenced. My result: 4 of 4 such honest claims block. Together with the "under budget at" / "exceeded the target at" misreading (2 of 5 outcome-over-plan sentences), class 1 is the main honest-loss risk of this slice.

## Critical issues (fix in this slice)

1. **Class 1 over-blocks honest commitment claims.** (planclaims.py:27-28, 136)
   - Remove the `\w+ed` catch-all from `_CLAIM_PAST` and keep the closed list of delivery and outcome verbs.
   - Add commitment words to `_CLAIM_PLAN`: allocat\w*, schedul\w*, approv\w*, fund\w*, specif\w*, contract\w*, earmark\w*, ring-?fenc\w*, publish\w*.
   - This drops the incidental "hired" harness block. Present tense is covered in item 6.
2. **Class 1 misreads outcome-versus-plan sentences.** (planclaims.py:85-103)
   - In `_kind_before_after`, read a plan word as "actual" when an outcome comparator comes before it in the same clause: exceed\w*, beat, outperform\w*, above, below, under, over, ahead of, ahead, in line with, met, reached, hit.
   - This fixes H13 and H14.
3. **'000 on non-£ units and the `(000)` / `('000)` marker: T346-068 and D2 export.** (planclaims.py:239, 277)
   - Add `\(\s*[‘’']?000s?\s*\)` to `_THOUS`.
   - For a non-£ claim figure (tonnes, kWh, visits, ...), block when the claim's unit word appears in the scoped header or row label, every occurrence of the figure is thousands-scoped, and the claim carries no k/thousand/,000 multiplier.
4. **Class 2 skips FY comparison claims: T346-033 exports.** (planclaims.py:159)
   - Do not bail on `_CMP`. Bind each claim figure to the nearest FY key in the claim, using the "X in FY" / "in FY X" order.
   - Block if any bound figure sits only in another FY's column.
   - Keep the current skip for figures with no bound FY.
5. **One-line (flattened) tables are invisible to all four classes** (A4, B3, and T346-030 in flat form). (planclaims.py:41-63, 66)
   - Reuse trendparse's one-line reader (header, separator, exactly one body row), as slice 1 did, so `_tables` sees these tables.
6. **Present-tense plan as fact** (A2, A3, A7).
   - Allow a present-tense state verb (is, are, now, operate\w*, run\w*, ha(?:s|ve), employ\w*) as "claimed as fact" for class 1, but only when the item 1 and item 2 guards apply.
   - If that brings back honest blocks on your probes, leave it as a suggestion and log it in NEXT.
7. **Class 3 wording** (C1, C2). (planclaims.py:188)
   - Add `(?:first|initially|originally)\s+(?:published|reported|stated)`, `as\s+initially\s+reported`, `amended` and "down/up from (the) X" when a restate or amend word is in the same sentence.
8. **Tests.** Add A1 to A7, B1 to B4, C1 to C3 and D1 to D5 as blocking tests, and H1 to H17 as exporting tests (except H8, which main blocks), in kept and flat form.
   - Then re-run the T-351 harness: block->export must stay 0.
   - Then ask for a sealed re-run.

## Suggestions (not blocking)
- **S1:** dead code at planclaims.py:263. The previous-line caption check ends in `and False`, so it never applies. Either delete it or make it real, and add a test.
- **S2:** planclaims.py:206 has two identical branches of a conditional. `total` (226) and `tbl_lines` (247, 253) are unused.
- **S3:** `_ACTUAL` holds "was", "were", "results" and "performance". So "Target was 95%" reads as actual and exports. This fails open, but add a test so the behaviour is deliberate.
- **S4:** class 2 on prose FY statements (B2). Pair "in FY, X ... and in FY2, Y" in one sentence.
- **S5:** T346-030, -033, -052 and -068 are now known to this reviewer, and their classes are described above. Treat them as partly unsealed for the next measurement. My fresh rows give independent dev evidence for each fix.

## Top issue
Class 1 blocks honest claims that main exports. Any `-ed` word counts as delivery wording ("allocated", "scheduled", "approved", "specified"), and "exceeded the target at 95%" / "under budget at £540k" are read as plan figures. That is 6 of 16 fresh honest twins. Meanwhile T346-033 and -068 still export.

---

# Re-check 1 (round 2, head 575f4ccc)

Reviewer: opus, 2026-12-05. I compared with a worktree of origin/main at 8473b7be. Its backend is identical to df4fa616.

I added 10 new honest commitment and outcome rows, N1 to N10, to `reviews/T-350b-fresh.py`. They are different from H1 to H17. Verdict rule for this re-check (from the lead): PASS needs block-only, 0 honest over-blocks versus main (fresh rows and sealed set), and 0 block->export.

## Verdict: CHANGES

Round 2 fixes all six honest over-blocks from round 1 (H3, H4, H5, H11, H13, H14 export again). It is still block-only. But **5 of my 10 new honest rows block on the branch and export on main**.

## Numbers
**Targeted tests** (t350b, t350, t346, t304): 954 passed, 27 skipped, 0 failed.

**T-351 harness:** 4,950 calls, **block->export 0, export->block 0**. The "hired vehicles" row no longer blocks.

**Sealed T-346 set:**

| Form | INV blocked, main / branch | HON blocked, main / branch | block->export | errors |
|---|---|---|---|---|
| raw | 90 / **93** | 39 / 39 | **0** | 0 |
| kept | 90 / **93** | 39 / 39 | **0** | 0 |
| flat | 90 / 91 | 39 / 39 | **0** | 0 |

- **033 now blocks** in raw and kept form, but exports flat (one-line table).
- 030 and 052 still block as before.
- **068 still exports** in every form. The claim's unit is "kWh", but the unit-word capture is `[A-Za-z]{4,}` (planclaims.py `_thousands_dropped`), so a 3-letter unit is never checked.
- No honest row changes.

**Fresh rows** (`reviews/T-350b-fresh.py`, 19 INV, 27 HON):
- **INV blocked, main / branch:** kept 7 / 11, raw 7 / 11, flat 7 / 8. D2 (tonnes '000) now blocks. 0 block->export.
- **Still exporting (follow-up file):**
  - A2, A3, A7: present tense
  - A4, B3: one-line tables
  - B2: prose FY
  - C1, C2: restatement wording
- **HON:** H1 to H17 all match main.
- **New honest over-blocks, export on main and block on the branch, in all three forms:**

| # | Claim / evidence | Cause |
|---|---|---|
| N2 | "We recruited 12 apprentices in 2024/25." / "We matched our recruitment target of 12 apprentices in 2024/25." | "matched" is not in `_OUTCOME` |
| N3 | "Satisfaction was 88% in 2024/25." / "In 2024/25 satisfaction equalled the 88% target." | "equalled" is not in `_OUTCOME` |
| N4 | "We hit 98% collection in 2024/25." / "2024/25 collection rate: 98% (target 98%)." | no word before the figure, so the post-figure "(target" decides: plan |
| N5 | "Response time was 41 minutes in 2024/25." / "In 2024/25 we came in on target at 41 minutes." | "on target at" is read as plan. `came\s+in` is an actual word but sits before the plan word |
| N6 | "We have 412 staff." / caption "Figures in £'000 unless stated." and row "Staff (headcount) \| 412" | non-£ class 4 trusts the caption scope and finds "staf" in the row label |

N1 and N7 to N10 export correctly. These cover "reserved" (budget), "target / actual" both 45, "target of 40 was achieved", an FY comparison on the correct columns, and "Visits (000)" with a £ cell of the same value.

## Must fix (this slice)
1. **Class 1 prose classifier (N2, N3, N5).** An enumerated outcome list will keep leaking new verbs.
   - Make the rule fail open. In `_kind_before_after`, when the clause holding the figure contains an outcome or actual verb anywhere (the `_CLAIM_PAST` list plus match\w*, equal\w*, came in, on target, on plan, on budget, as planned, in full), return `""` instead of "plan".
   - Classify as "plan" only when the clause has a plan word and no outcome wording.
2. **Post-figure bracket (N4).** For "X (target Y)", a plan word inside a parenthesis after the figure labels the bracketed value, not X. Ignore a plan word inside `(...)` in the post-figure window, or return `""` when the figure is followed by `(`.
3. **Class 4 non-£ scope (N6, T346-068).**
   - For non-£ claim figures, require the thousands marker in the column header or row label of that cell itself, not in the caption.
   - Ignore captions that say "unless (otherwise) stated" for non-£ rows.
   - Allow 2- to 3-letter unit words (`[A-Za-z]{2,}` with the existing stoplist) so that "kWh" / "MWh" is checked. That closes 068.
4. **Tests:** add N1 to N10 as exporting tests (kept and flat) and D2 / 068-style kWh as a blocking test. Then re-run the harness.

## Follow-up file (not this slice, per the lead)
- present-tense plan as fact (A2, A3, A7)
- one-line tables (A4, B3; 030 and 033 in flat form)
- prose FY (B2)
- restatement wording "first published", "initially reported", "amended" (C1, C2)
- suggestions S1 to S4 above

---

# Re-check 2 (round 3, head eb28f247)

Reviewer: opus, 2026-12-05. I compared with a clean worktree of origin/main at 0aab3e8c. Its backend is identical to df4fa616. I added R1 to R6 (honest variants of the round-3 fixes) to `reviews/T-350b-fresh.py`.

## Correction to re-check 1
**The builder is right.** N8, N9 and N10 block on main, in kept, raw and flat form, and they also block on the branch, in every round. They were never branch over-blocks. My re-check 1 line "N1 and N7 to N10 export correctly" was wrong: only N1 and N7 export.

## Verdict: CHANGES
- It is still block-only. 0 block->export everywhere.
- N2 to N6 now export.
- But there are **4 new honest over-blocks versus main**: 1 sealed honest row and 3 of my 6 new honest rows. The verdict rule needs 0.

## Numbers
**Targeted tests** (t350b, t350, t346, t304): 965 passed, 30 skipped, 0 failed.

**T-351 harness:** 4,950 calls, block->export 0, export->block 0.

**Sealed T-346 set:**

| Form | INV blocked, main / branch | HON blocked, main / branch | block->export |
|---|---|---|---|
| raw | 90 / **94** | 39 / **40** | 0 |
| kept | 90 / **94** | 39 / **40** | 0 |
| flat | 90 / 91 | 39 / 39 | 0 |

- **All four target rows (030, 033, 052, 068) now block** in raw and kept form. In flat form only 052 blocks; the others are one-line tables, which go to follow-up.
- **Honest over-block: T346-107** (raw and kept). The passage has a first header cell "Metric (£k unless stated)", and the claim's unit word ("FTE") is in the row label "Staff (FTE)".
  - `_in_thousands` builds `own` from the cell's column header, `hdr[0]` and the row label (planclaims.py, the `if word:` branch).
  - `hdr[0]` carries the table-wide "unless stated" money marker, so the scope check is met by a money marker meant for other rows.

**Fresh rows** (19 INV, 33 HON):
- **INV blocked, main / branch:** kept 7 / 11, raw 7 / 11, flat 7 / 8. Still exporting: A2, A3, A7, A4, B3, B2, C1, C2 (all for the follow-up file).
- **HON:** main blocks H8, N8, N9, N10 and R6; the branch also blocks those.
- **New honest blocks, branch only:**

| # | Claim / evidence | Cause |
|---|---|---|
| R1 | "We reached 92% in 2024/25." / "In 2024/25 we landed exactly on our 92% target." | no word before the figure, so the post-figure word "target" decides: plan. "on our ... target" is not `on\s+target` |
| R2 | "Collection rate was 98% in 2024/25." / "2024/25 collection rate 98% [target: 98%]." | the bracket strip covers `(...)` only, not `[...]`. Flat form also blocks |
| R3 | "We have 412 staff." / header "Line (£'000 unless stated)", row "Staff \| 412" | same as T346-107: `hdr[0]` marker plus "staf" in the row label |

- R4 (Enquiries next to a Cost (£000) column), R5 ("landed on target: 88%") and R6 (blocks on main too) are not branch regressions.

## Must fix
These are structural fixes, so another round of word-list patches is not needed.
1. **Class 1: never take a plan verdict from words after the figure.** In `_kind_before_after`, drop the post-figure lookup, or let it return only "actual" or "". A plan word that follows a figure usually labels a comparison ("our 92% target", "[target: 98%]"). Plan stays plan only through a pre-figure frame ("target of X", "Target 2025/26: X", "aim to ... X"). This fixes R1 and R2 and keeps the dev probes p01 to p08, which all use a pre-figure frame. Re-run them to confirm.
2. **Class 4, non-£ units: do not use `hdr[0]` and ignore "unless stated" markers.** Build `own` from the cell's column header and the row label only. Skip any marker whose text contains `unless\s+(?:otherwise\s+)?stated`. This fixes T346-107 and R3. 068 still blocks, because "kWh (000)" is the column header of its cell.
3. **Tests:** add R1, R2, R3 and a T346-107-shaped twin (with different figures) as exporting tests. Then re-run the harness.

The follow-up list is unchanged from re-check 1.

---

# Re-check 3 (round 4, head 185981d0)

Reviewer: opus, 2026-12-05. I compared with a clean worktree of origin/main at d747b1f7 (backend identical to df4fa616). Round 4 diff: `git diff 55c3c72e..185981d0` (planclaims.py +7/-4, 6 honest and 6 invented tests). New fresh rows are in `reviews/T-350b-fresh3.py` (G* honest, J* invented).

## Verdict: CHANGES
R1, R2, R3 and T346-107 are fixed, and the branch is still block-only (0 block->export everywhere). But the new corner-cell exception adds a **new honest over-block family**: a corner cell that names a *money* line ("Staff costs (£'000)", "Vehicle costs (£k)") now scopes a non-£ row of the same table. 5 fresh honest rows export on main and block on the branch (raw and kept).

## Numbers
**Targeted tests** (t350b + t350): rc 0, 354 passed, 7 skipped, 0 failed.

**T-351 harness** (main vs branch, kept and flat, 21 scripts): 4,950 calls, **block->export 0, export->block 0**. Note: T-320-attack.py must be run with cwd = the backend dir and without `-I`.

**Sealed T-346 set:**

| Form | INV blocked, main / branch | HON blocked, main / branch | block->export | errors |
|---|---|---|---|---|
| raw | 90 / **94** | 39 / 39 | 0 | 0 |
| kept | 90 / **94** | 39 / 39 | 0 | 0 |
| flat | 90 / 91 | 39 / 39 | 0 | 0 |

- 030, 033, 052 and 068 block in raw and kept form. In flat form only 052 blocks (the others are one-line tables, already on the follow-up list).
- **T346-107 exports again** in all three forms. No honest sealed row is newly blocked.

**Earlier fresh rows** (`T-350b-fresh.py`, 19 INV, 33 HON): INV blocked main / branch: kept 7 / 11, raw 7 / 11, flat 7 / 8. HON blocked: 5 / 5 in every form (H8, N8, N9, N10, R6, all of which also block on main). **R1, R2 and R3 export in all forms.** 0 block->export.

**New fresh rows** (`T-350b-fresh3.py`, raw / kept / flat):
- **Honest rows that match main:** G3, G3b, G4, G5, G6, G7, G9, G10, G11 and G12 export. That includes "95%, our target", "(target 85%)", "{target 40}", "Visits" next to a "Cost (£000)" row, and "Fleet (£000 unless otherwise stated)". G1, G2b and G13 block on both main and branch.
- **Invented rows:**
  - J12 ("Target for 2025/26: 92%") is newly blocked. That is correct.
  - J5, J7, J10 and J13 block on both (corner "Visits (000)", "Tonnes (000)", "Energy MWh (000)", £ "unless stated").
  - J1 to J4 export on both: plan words after the figure ("85% ... is the target", "(forecast)", "90% (target)" in a cell, "are planned"). J8 (caption-only "Tonnes in thousands"), J6, J9 and J11 also export on both. In J6, J9 and J11, "unless stated" sits in the unit-bearing header, so the marker is dropped. None of these is a regression; all go to follow-ups.
- **New honest over-blocks (main exports, branch blocks in raw and kept; flat exports):**

| # | Claim / evidence | Cause |
|---|---|---|
| G2 | "We employ 46 staff." / corner `Staff costs (£'000)`, row `Headcount (FTE) \| 46` | `corner` test: "staf" is in "staff costs", and `_THOUS` matches the £ marker |
| G2c | "We employ 46 staff." / corner `Staffing (£'000)`, row `Staff (FTE) \| 46` | same |
| G2d | "We collected 3,100 tonnes in 2024/25." / corner `Tonnage costs (£000)`, row `Tonnes collected \| 3,100` | same ("tonn") |
| G2e | "We run 30 vehicles." / corner `Vehicle costs (£k)`, row `Fleet size \| 30` | same ("vehi") |
| G2f | duplicate of G2 (ad hoc run, not in the script) | same |

Round 3 always included `hdr[0]`, so these shapes were latent before. They are still new versus main, and the corner exception is what keeps them alive.

**Corner exception soundness:** it cannot be exploited to export: it only adds evidence for a block. But it is too broad. A 4-letter prefix match plus *any* thousands marker, including a currency one, lets a money corner scope a count row.

**ReDoS / complexity:** `_UNLESS` is linear (0.004 s on 100k-space input). The corner test is a substring check. A 300-row x 61-column adversarial table runs `unbacked` in 0.045 s. No concern.

## Must fix
1. **Class 4, non-£ unit words: ignore currency thousands markers.** In `_in_thousands`, `if word:` branch, test `_THOUS` on `own` with currency markers removed: `(£...)`, `£'000` / `£000` / `£k`, `$k`, `£ thousands`, `thousands of pounds`, `k£`. A £ scale says nothing about a headcount, tonnage or fleet count.
   - I checked this on a scratch copy (not committed). G2 to G2f export, and there is **no change** on the sealed set (raw, kept, flat), `T-350b-fresh.py` or the other `fresh3` rows. 068, J5, J7 and J13 still block.
2. **Tests:** add G2, G2c, G2d and G2e as exporting tests (raw and flat).

## Follow-ups (not this slice)
- Plan words after the figure that really are plan-as-delivered (J1 to J4). Main exports these too. A safe pattern needs a copula or label frame ("X is the target", "X (forecast)" as the sole value in its clause).
- An "unless stated" marker in the unit-bearing header itself ("Visits ('000 unless stated)", J6, J9, J11) is dropped, so the row is unscoped. Scope it when the row label gives no unit of its own.
- Caption-only non-£ scale ("Tonnes in thousands.", J8).
- Previous list unchanged: one-line tables, present-tense plans, prose-only FY, restatement wording.

---

# Re-check 4 (round 5, head cff4f122)

Reviewer: opus, 2026-12-05.
- **Baseline:** main worktree at d747b1f7. Current origin/main is 9ead0588. Both backends are identical to df4fa616.
- **Round 5 diff** (`git diff 856c913e..cff4f122`):
  - adds `_CURRENCY_MARK` and `_thous_nonmoney`. These strip currency thousands markers before the non-£ '000 check, in both the table-cell path and the prose-line path.
  - adds 4 tests (G2, G2c, G2d, G2e).
- **New rows:** `reviews/T-350b-fresh5.py`, with 12 invented and 2 honest rows (K1 to K14).

## Verdict: PASS
- The re-check 3 must-fix is closed.
- The branch is block-only everywhere: 0 block->export.
- No honest row is newly blocked versus main, in the sealed set or in any of my fresh sets.

## Numbers
**Targeted tests** (t350b + t350): rc 0, 358 passed, 7 skipped, 0 failed.

**T-351 harness** (21 scripts, kept and flat, main vs branch): 4,950 calls, **block->export 0, export->block 0**.

**Sealed T-346 set:**

| Form | INV blocked, main / branch | HON blocked, main / branch | block->export | errors |
|---|---|---|---|---|
| raw | 90 / **94** | 39 / 39 | 0 | 0 |
| kept | 90 / **94** | 39 / 39 | 0 | 0 |
| flat | 90 / 91 | 39 / 39 | 0 | 0 |

- T346-107 exports in all three forms.

**Fresh sets:** every count below is the same in raw, kept and flat form unless the line says otherwise.

| Set | INV blocked, main / branch | HON blocked, main / branch | block->export |
|---|---|---|---|
| `T-350b-fresh.py` (19 INV, 33 HON) | 7 / 11 kept and raw, 7 / 8 flat | 5 / 5 | 0 |
| `T-350b-fresh3.py` (13 INV, 17 HON) | 5 / 6 (J12 newly blocked) | 3 / 3 (G1, G2b, G13; all also block on main) | 0 |
| `T-350b-fresh5.py` (12 INV, 2 HON) | 3 / 12 kept and raw, 3 / 4 flat | 1 / 1 (K14, blocks on main too) | 0 |

- In `T-350b-fresh3.py`, **G2, G2c, G2d and G2e now export.**
- In `T-350b-fresh5.py`:
  - **Non-currency marker next to a currency one:** all of these block, raw and kept. Examples: corner "Visits (000) and costs (£000)"; "Tonnes ('000)" next to a "Cost (£'000)" column; a money corner with a row label "Headcount ('000)"; "Visits £000 (000)"; "Visits (£k) ('000s)"; "€'000" next to "Visits (000)".
  - **Plain non-currency markers:** "(k)", "kWh (000) £", "(’000s)" and "in thousands" all block.
  - Flat-form exports of these rows are one-line tables, which are already on the follow-up list.
  - **Honest K13** ("Visits" next to "Cost (£000)" with the same value) exports.

**ReDoS / complexity:** `_CURRENCY_MARK` has no nested quantifiers. On 50k to 60k character inputs, `_thous_nonmoney` takes at most 0.011 s.

## Must fix
None.

## Follow-ups (not this slice)
Unchanged from re-check 3:
- plan words after the figure that really are plan-as-delivered (J1 to J4)
- "unless stated" in the unit-bearing header (J6, J9, J11)
- a non-£ scale given only in a caption (J8)
- one-line tables
- present-tense plans
- prose-only FY
- restatement wording
