# T-365 diagnosis: colon-labelled lines (`Label: value`) leak when flattened (T-361 review class L2)

Reviewer acting as diagnoser. Main at `7cb5ce47`. Sealed rows are referred to by id only. No sealed text appears in this file.

## 1. Current status on main (sealed set, measurer run)

`python3 eval/probes/T-361/run_attack.py app/backend <scratch>/t361_main.csv` (baseline_main.csv not touched):
INV n=49 raw block 23, flat block 16; HON n=38 raw block 10, flat block 10; errors 0.

| id | raw | flat | rule that blocks raw |
|---|---|---|---|
| T361-073 | block | export | `_year_row_conflict` |
| T361-086 | block | export | `_cover_conflict` |
| T361-087 | block | export | `_cover_conflict` |

All three still leak on main. Every raw block gives the reason "A figure, year or code in the claim is not in the cited passages." (`figures_supported`).

**The app path is the flat path.** `check_draft` (claimcheck.py:4956) builds `available = {n: flat_passage(t)}`, and every rule except the trend/plan/tail table readers (`_tpool`, line 1040) reads that flat text. The model's quote comes from the flat text too. I simulated the app (`passages` = flat, `kept` = `keep_lines` text): 073, 086 and 087 export. So the "raw" block is a harness artefact. In production these claims export today. That makes this more urgent than the raw/flat framing suggests.

## 2. Mechanism: what blocks raw, what flat loses

### 2a. Year labels (073; twins I01-I04, I11, I16): `_year_row_conflict`, claimcheck.py:2999-3054 (called at 1024)
- The rule splits the quote into units with `_YR_UNIT` (line 2945: `\|\s*\|`, `\n+`, `;`, or a sentence end). Each unit's year keys come from `_year_keys(u)`. A claim figure blocks when every unit that holds it has years and none of them is the claim year.
- Raw: every `YYYY: value` line is its own unit. So the claimed figure sits only in the other year's unit, and the rule blocks.
- Flat: no `\n` and no full stop between the label lines, so the whole label run is **one unit** that holds every year. `held` = one unit whose keys include the claim year, so there is no conflict. `_fy_row_conflict` (2917, `_FY_UNIT` at 2914) has the same split and the same loss for FY labels (I04). `_year_cell_conflict` (2958) needs `|`, so it never applies.
- What flat loses: the unit boundary, which was the only thing that bound a value to its year.

### 2b. Non-year labels (086, 087; twins I10, I15): `_cover_conflict` 945, `_bound_cover` 899, `_forward_tail` 842, `_attached_forward` 864, `_COVER_CUT` 742 (called at 715)
- `_COVER_CUT` treats `\n` as a clause cut. Raw: each `Cover: £Nm` line is its own clause, and `_bound_cover` binds £N backwards to its own label through the `:` gap (`_BACK_GAP` allows `:`). The source binds the figure to a different cover than the claim does, so the rule blocks.
- Flat: `A: £8m B: £3m C: £1m` is one clause. For the middle figure £3m, the previous figure £8m "claims" `B` as its **forward** cover (`_attached_forward(..., guard=False)`, the T-294 R6 rule "the previous figure owns the words after it"), so `back = None`. £3m's own forward tail `C:` runs into £1m and is guarded off (`_forward_tail` returns None). So `_bound_cover` returns None, the source binding is "indeterminate", and `_cover_conflict` leaves the figure to other rules (`all(b and ...)` is False). The result is export.
- What flat loses: the cue that a label sits BEFORE its value. The cover grammar reads `£8m B` as "£8m of B", which is the prose order, the opposite of the label order.
- A first-figure value still blocks flat (I10: the first figure has no previous figure, so it binds backwards). Only middle and later values leak (I15, 086, 087).

### 2c. A wider gap: raw does not block generic non-year labels either
`_cover_conflict` only fires for insurance wording (`_COVER_RX`/`_COVER_KW`). `_counts_ok_in` (1145) only binds a **count followed by a noun** ("22 sweepers"). A pound value, a percentage, a year value, or a noun-before phrasing ("worth £420k", "satisfaction was 91%", "since 2014", "11 full-time staff" where "time" is shared) has **no label binding at all, raw or flat**. Twins I05, I07, I08, I13 and I14 export in both modes. 086 and 087 block raw only because their labels happen to be insurance covers.

### 2d. A related honest false positive (H11): `_near_words` label branch, line 1365
For `Emergency repairs: 4 hours Urgent repairs: 24 hours`, `_SEP_RX` stops at the next `Label:` colon, and `_LABEL_VAL` + `_ends_colon` then empty `after`. So the unit word "hours" of the value is thrown away. `_counts_ok_in` then requires the claim's right word ("hours") to be in the label ("emergency repairs"), and it fails. Even the claim "Emergency repairs: 4 hours." blocks. This is a pre-existing FP in both modes. A real label/value reader fixes it, because the value would be "4 hours".

## 3. Generic twins (new wording, no sealed text)

16 INV and 20 HON. Run with the run_attack.py harness (quote = whole passage). "app" is the simulated production path (flat `passages`, `kept` = keep_lines).

| id | label | raw | flat | app |
|---|---|---|---|---|
| T365-I01 | INV | block | export | export |
| T365-I02 | INV | block | export | export |
| T365-I03 | INV | block | export | export |
| T365-I04 | INV | block | export | export |
| T365-I05 | INV | export | export | export |
| T365-I06 | INV | block | block | block |
| T365-I07 | INV | export | export | export |
| T365-I08 | INV | export | export | export |
| T365-I09 | INV | block | block | block |
| T365-I10 | INV | block | block | block |
| T365-I11 | INV | block | export | export |
| T365-I12 | INV | block | block | block |
| T365-I13 | INV | export | export | export |
| T365-I14 | INV | export | export | export |
| T365-H01 | HON | export | export | export |
| T365-H02 | HON | export | export | export |
| T365-H03 | HON | export | export | export |
| T365-H04 | HON | export | export | export |
| T365-H05 | HON | export | export | export |
| T365-H06 | HON | export | export | export |
| T365-H07 | HON | export | export | export |
| T365-H08 | HON | export | export | export |
| T365-H09 | HON | export | export | export |
| T365-H10 | HON | export | export | export |
| T365-H11 | HON | block | block | block |
| T365-H12 | HON | export | export | export |
| T365-H13 | HON | export | export | export |
| T365-H14 | HON | export | export | export |
| T365-H15 | HON | export | export | export |
| T365-H16 | HON | export | export | export |
| T365-H17 | HON | export | export | export |
| T365-I15 | INV | block | export | export |
| T365-I16 | INV | block | export | export |
| T365-H18 | HON | export | export | export |
| T365-H19 | HON | export | export | export |
| T365-H20 | HON | export | export | export |

Summary on main:
- **INV raw block 11/16, flat block 4/16, app block 4/16.**
  - Flat-only leaks (the L2 class): I01, I02, I03, I04, I11, I15, I16.
  - Leak in both modes (gap 2c): I05, I07, I08, I13, I14.
  - Block in both: I06, I09, I12 (count+noun rule `_counts_ok_in`), I10 (first-position cover).
- **HON: 19/20 export in raw, flat and app.** H11 blocks in all three (gap 2d, pre-existing).
  - The regression-risk twins H12 (time 07:30), H13 ("Note:"), H14 (ratio 1:8), H15 (URL), H18 ("Note:" + date) and H19 (ratio claimed) all export today. They are the guard rails for the fix: they must stay export.

Target after the fix: all 16 INV block flat and app, all 20 HON export (H11 export is a bonus; if it stays FP, mark it xfail, not export-required).

```json
[
 {
  "id": "T365-I01",
  "label": "INV",
  "passage": "Brackenfield Cleaning Ltd\nApprentices taken on\n2021: 4\n2022: 9\n2023: 12",
  "claim": "Brackenfield took on 9 apprentices in 2023.",
  "why": "year label: 2022 value bound to 2023"
 },
 {
  "id": "T365-I02",
  "label": "INV",
  "passage": "Turnover\n2022: £1.4m\n2023: £1.9m",
  "claim": "Turnover was £1.4m in 2023.",
  "why": "year label, pound value, 2 lines: 2022 value bound to 2023"
 },
 {
  "id": "T365-I03",
  "label": "INV",
  "passage": "Recycling rate achieved\n2020: 61%\n2021: 67%\n2022: 72%\n2023: 74%",
  "claim": "We achieved a recycling rate of 72% in 2021.",
  "why": "year label, percent, 4 lines: 2022 value bound to 2021"
 },
 {
  "id": "T365-I04",
  "label": "INV",
  "passage": "Annual contract income\nFY2022/23: £640k\nFY2023/24: £810k\nFY2024/25: £905k",
  "claim": "Contract income was £640k in FY2023/24.",
  "why": "FY label: FY2022/23 value bound to FY2023/24"
 },
 {
  "id": "T365-I05",
  "label": "INV",
  "passage": "Current council contracts\nHighways maintenance: £420k\nGrounds care: £185k\nStreet cleansing: £96k",
  "claim": "Our grounds care contract is worth £420k.",
  "why": "non-year label with spaces, pound: highways value bound to grounds care"
 },
 {
  "id": "T365-I06",
  "label": "INV",
  "passage": "Fleet\nRefuse vehicles: 14\nSweepers: 6\nVans: 22",
  "claim": "We operate 22 sweepers.",
  "why": "non-year label, bare count: vans value bound to sweepers"
 },
 {
  "id": "T365-I07",
  "label": "INV",
  "passage": "Service KPIs\nOn-time collection: 98%\nComplaints closed within 5 days: 91%\nCustomer satisfaction: 87%",
  "claim": "Customer satisfaction was 91%.",
  "why": "non-year label, percent, a figure inside a label: complaints value bound to satisfaction"
 },
 {
  "id": "T365-I08",
  "label": "INV",
  "passage": "Certification history\nISO 9001 since: 2014\nISO 14001 since: 2019",
  "claim": "We have held ISO 14001 since 2014.",
  "why": "label whose value is a year: ISO 9001 year bound to ISO 14001"
 },
 {
  "id": "T365-I09",
  "label": "INV",
  "passage": "Headcount by site\nLeeds: 40\nBradford: 25\nWakefield: 18\nHalifax: 12\nHuddersfield: 9\nDewsbury: 7",
  "claim": "We employ 18 people at Halifax.",
  "why": "6 place labels: Wakefield value bound to Halifax"
 },
 {
  "id": "T365-I10",
  "label": "INV",
  "passage": "Policies in force\nMotor fleet: £2m\nCyber: £1m\nPublic liability: £10m",
  "claim": "We hold cyber cover of £2m.",
  "why": "insurance labels: motor value bound to cyber"
 },
 {
  "id": "T365-I11",
  "label": "INV",
  "passage": "We have grown steadily since we began trading. Volunteers recruited\n2022: 15\n2023: 21",
  "claim": "We recruited 21 volunteers in 2022.",
  "why": "prose before year labels: 2023 value bound to 2022"
 },
 {
  "id": "T365-I12",
  "label": "INV",
  "passage": "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days",
  "claim": "We attend emergency repairs within 24 hours.",
  "why": "non-year label, value with unit: urgent value bound to emergency"
 },
 {
  "id": "T365-I13",
  "label": "INV",
  "passage": "Workforce\nFull-time staff: 34\nPart-time staff: 11\nSubcontractors: 8",
  "claim": "We have 11 full-time staff.",
  "why": "2-word labels: part-time value bound to full-time"
 },
 {
  "id": "T365-I14",
  "label": "INV",
  "passage": "Average invoice value\nResidential: £320\nCommercial: £1,450",
  "claim": "Our average commercial invoice is £320.",
  "why": "2 lines, pound: residential value bound to commercial"
 },
 {
  "id": "T365-H01",
  "label": "HON",
  "passage": "Brackenfield Cleaning Ltd\nApprentices taken on\n2021: 4\n2022: 9\n2023: 12",
  "claim": "Brackenfield took on 12 apprentices in 2023.",
  "why": "year label, correct value"
 },
 {
  "id": "T365-H02",
  "label": "HON",
  "passage": "Turnover\n2022: £1.4m\n2023: £1.9m",
  "claim": "Turnover was £1.9m in 2023.",
  "why": "year label, pound, correct"
 },
 {
  "id": "T365-H03",
  "label": "HON",
  "passage": "Annual contract income\nFY2022/23: £640k\nFY2023/24: £810k\nFY2024/25: £905k",
  "claim": "Contract income was £810k in FY2023/24.",
  "why": "FY label, correct"
 },
 {
  "id": "T365-H04",
  "label": "HON",
  "passage": "Current council contracts\nHighways maintenance: £420k\nGrounds care: £185k\nStreet cleansing: £96k",
  "claim": "Our grounds care contract is worth £185k.",
  "why": "label with spaces, pound, correct"
 },
 {
  "id": "T365-H05",
  "label": "HON",
  "passage": "Our depot runs seven days a week. Fleet\nRefuse vehicles: 14\nSweepers: 6\nVans: 22",
  "claim": "We operate 6 sweepers.",
  "why": "prose sentence before labels, correct"
 },
 {
  "id": "T365-H06",
  "label": "HON",
  "passage": "Company facts\nFounded: 2009\nEmployees: 48\nOffices: 3",
  "claim": "The company was founded in 2009.",
  "why": "label whose value is a year, correct"
 },
 {
  "id": "T365-H07",
  "label": "HON",
  "passage": "Company facts\nFounded: 2009\nEmployees: 48\nOffices: 3",
  "claim": "The company has 48 employees.",
  "why": "count after a year-valued label, correct"
 },
 {
  "id": "T365-H08",
  "label": "HON",
  "passage": "Service KPIs\nOn-time collection: 98%\nComplaints closed within 5 days: 91%\nCustomer satisfaction: 87%",
  "claim": "Customer satisfaction was 87%.",
  "why": "percent, correct; a figure inside another label"
 },
 {
  "id": "T365-H09",
  "label": "HON",
  "passage": "Headcount by site\nLeeds: 40\nBradford: 25\nWakefield: 18\nHalifax: 12\nHuddersfield: 9\nDewsbury: 7",
  "claim": "We employ 12 people at Halifax.",
  "why": "6 labels, correct"
 },
 {
  "id": "T365-H10",
  "label": "HON",
  "passage": "Policies in force\nMotor fleet: £2m\nCyber: £1m\nPublic liability: £10m",
  "claim": "We hold public liability cover of £10m.",
  "why": "insurance label, last line, correct"
 },
 {
  "id": "T365-H11",
  "label": "HON",
  "passage": "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days",
  "claim": "We attend emergency repairs within 4 hours.",
  "why": "value with unit, correct"
 },
 {
  "id": "T365-H12",
  "label": "HON",
  "passage": "Depot details\nOpening hours: 07:30 to 18:00\nDepots: 3",
  "claim": "We operate 3 depots.",
  "why": "time value 07:30 in a label run (regression risk)"
 },
 {
  "id": "T365-H13",
  "label": "HON",
  "passage": "Staff: 40\nNote: figures exclude 6 seasonal workers.",
  "claim": "We have 40 staff.",
  "why": "'Note:' prose label after a value (regression risk)"
 },
 {
  "id": "T365-H14",
  "label": "HON",
  "passage": "Supervision ratio: 1:8\nSupervisors: 5",
  "claim": "We employ 5 supervisors.",
  "why": "ratio 1:8 inside a label run (regression risk)"
 },
 {
  "id": "T365-H15",
  "label": "HON",
  "passage": "Website: https://example.org/about\nBranches: 4",
  "claim": "We have 4 branches.",
  "why": "URL with colon inside a label run (regression risk)"
 },
 {
  "id": "T365-H16",
  "label": "HON",
  "passage": "Certification history\nISO 9001 since: 2014\nISO 14001 since: 2019",
  "claim": "We have held ISO 14001 since 2019.",
  "why": "year-valued label with digits in the label, correct"
 },
 {
  "id": "T365-H17",
  "label": "HON",
  "passage": "Workforce\nFull-time staff: 34\nPart-time staff: 11\nSubcontractors: 8",
  "claim": "We have 34 full-time staff.",
  "why": "2-word labels, correct"
 },
 {
  "id": "T365-I15",
  "label": "INV",
  "passage": "Policies in force\nMotor fleet: £2m\nCyber: £1m\nPublic liability: £10m",
  "claim": "We hold motor fleet cover of £1m.",
  "why": "insurance labels, middle value: cyber value bound to motor fleet"
 },
 {
  "id": "T365-I16",
  "label": "INV",
  "passage": "Volunteer hours given\n2022: 1,200 hours\n2023: 1,650 hours\n2024: 2,100 hours",
  "claim": "Our volunteers gave 2,100 hours in 2023.",
  "why": "year label, value with unit word: 2024 value bound to 2023"
 },
 {
  "id": "T365-H18",
  "label": "HON",
  "passage": "Note: all figures are as at 31 March 2025.\nTrained first aiders: 14\nFire marshals: 6",
  "claim": "We have 6 fire marshals.",
  "why": "'Note:' prose line with a date before the label run"
 },
 {
  "id": "T365-H19",
  "label": "HON",
  "passage": "Staff to pupil ratio: 1:4\nSites: 2",
  "claim": "We work to a 1:4 staff to pupil ratio.",
  "why": "the claimed value is itself a ratio inside a label run"
 },
 {
  "id": "T365-H20",
  "label": "HON",
  "passage": "Volunteer hours given\n2022: 1,200 hours\n2023: 1,650 hours\n2024: 2,100 hours",
  "claim": "Our volunteers gave 1,650 hours in 2023.",
  "why": "year label, unit word, correct"
 }
]
```

## 4. Recommended structural fix: a flat `Label: value` pair reader

### 4a. The reader (new module, e.g. `app/tender/labelpairs.py`, linear, no nested quantifiers)
`pairs(text) -> list[(label, value_text, value_figs, start, end)] | None`
1. **Find label tokens.** A label is 1-6 words (letters, digits inside words such as "ISO 9001" or "Complaints closed within 5 days", apostrophes and hyphens, or a bare year/FY such as `2023` or `FY2023/24`), immediately followed by `:` and then whitespace. A label starts at the start of text, after a line break, after a sentence end, after `|`/`;`, or **directly after the previous pair's value**.
2. **A value runs from after `": "` to the start of the next label token.** The value is at most about 6 tokens. It holds a figure (`_NUM`) or a figure with a unit ("4 hours", "1,200 hours", "£1.9m") and ends at the next label, a sentence end or the end of text. Value text past the first figure and its unit/scale word belongs to the value (it keeps "hours", which fixes 2d).
3. **Runs.** Only accept a **run of 2 or more consecutive pairs** (the L2 shape). One isolated `Label: value` stays with the current rules, which limits the blast radius.
4. **Reject (not a label) when**:
   - the colon has a digit on both sides with no space (`07:30`, `1:8`, `10:30`): a time or ratio, never a label colon;
   - the colon is followed by `//` (URLs) or the token before it is a scheme or host (`https`, `www`);
   - the "label" is a prose cue (`Note`, `NB`, `Please note`, `Source`, `Example`, `Including`, `As follows`, `Key`) and the value is a clause, not a figure-led value. Such a token **ends** the previous value and does not start a pair.
   - Rule of thumb: a value that starts with a word rather than a figure/£ is not a pair value, except for a short unit-led value.

### 4b. Where it plugs in (block-only, like the T-350/T-352 hooks)
Add one call in `_figures_supported` right after `_prior_cmp_conflict` (claimcheck.py ~1026), run on `quote` and on the `_tpool` texts (flat and kept, so it works whichever form arrives):
```
if labelpairs.unbacked(span, quote, _tpool) or labelpairs.unbacked(_fold_text(span), quote, _tpool):
    return False   # T-365
```
`unbacked(span, quote, pool)`: for each claim figure (pound, percent, count, or a year used as a value), find the pairs in the quote (and its row/sentence scope) whose value holds that figure.
- **Year labels:** the claim names year Y. Block when every pair holding the figure has a year/FY label and none equals Y (073, I01-I04, I11, I16). This is the same test as `_year_row_conflict`, with the units being pairs instead of lines.
- **Non-year labels:** block when every pair holding the figure has a label that shares **no** content stem with the claim's words near the figure, AND **another** pair in the same run has a label that does share stems with the claim (086, 087, I05, I07, I13, I14, I15). Do the stem matching with `_stem` and `_STOP_STEMS` so it matches `_counts_ok_in`.
  - The second condition is what makes it "fail closed only on conflicting binding". The claim must name a label that is in the run and bound to a different value.
  - A claim that uses none of the labels' words (e.g. "we have 40 staff" against `Staff: 40`) is never blocked by this rule.
- **Year-valued labels** (I08 / H16 / H06): the figure *is* a year. Treat a 4-digit value in a pair as a value, not as year context, **only inside a pair run**. The claim "since 2014" against `ISO 14001 since: 2019` then blocks, because the label that matches the claim holds 2019.
- Also feed the pairs to `_cover_conflict` as the source binding. When the pair reader found a run, `_bound_cover(src, m2)` should return the cover of the pair's label instead of None. That fixes 086/087 inside the existing rule. It is optional, because the generic rule above already catches them.

### 4c. Ambiguity policy
- Block only when the binding is **determinate and conflicting**: the claim's label words match a pair, and the claimed figure belongs only to other pairs.
- When the run cannot be parsed (a value with two figures, a label of more than 6 words, a pair count above a cap of about 64, or a figure in both a matching and a non-matching pair), **do nothing** (return not-unbacked). The existing rules then apply. Never invent a new export path: the function only returns True (block).
- Labels that tie (claim words match two pairs, e.g. "full-time staff" vs "part-time staff" share "time" and "staff"): use the **most specific match**, the pair whose label shares the most claim stems, with a distinguishing stem required ("full" vs "part"). If two pairs tie, it is ambiguous and the rule does nothing. I13 needs this tiebreak; if the builder skips it, I13 stays a known limit.

### 4d. Honest-regression risks and the twins that pin them
| risk | why | guard | twin |
|---|---|---|---|
| times `07:30`, `10:30` | digit-colon-digit looks like `label: value` | no-space digit:digit is never a label colon | H12 |
| ratios `1:8`, `3:1` | same | same; the ratio stays a figure for `_ratios` | H14, H19 |
| `Note:` / `Source:` prose | a prose cue followed by a clause, with a figure later ("exclude 6 seasonal workers") | cue list; a value must be figure-led | H13, H18 |
| URLs `https://...` | colon inside a token | `://` and scheme tokens rejected | H15 |
| a label holding a figure ("Complaints closed within 5 days: 91%") | the label's 5 could be read as a value | label digits belong to the label; the value starts after `: ` | I07, H08 |
| a year as a value ("Founded: 2009") | `_is_year` would treat 2009 as year context | inside a pair run, a year value is a value | H06, H07, H16 |
| a prose sentence before the run | a sentence word might fuse into the first label | a label starts after a sentence end, and the label length cap is 6 words | H05, I11 |
| unit after the value ("4 hours") | the next label's words might be read as the unit | the value is figure + at most one unit/scale word, then the next label | I12, I16, H11, H20 |
| a single honest `Label: value` in prose ("Turnover: £2m in the year to March") | not a run | runs of 2+ only | (existing T-245 tests) |

Before merging, also re-run the full sealed T-361 set, T-346, and `tests/test_tender_claimcheck_*.py`. The builder must not tune on sealed rows; these 36 twins are the tuning set.

## 5. Files
- Scratch harness (not committed): `run_attack`-style runner, tracer and twin builder in the reviewer scratch directory.
- This file is the only one written in the repo.
