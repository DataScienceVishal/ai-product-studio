# T-362 review: duration-unit counts in the wrong-FY-column check

Reviewer: code review gate. Branch `p/sme-council-tender-drafting/T-362` at `6fabd397`, compared with `main...HEAD`. All examples below are new and invented.

## Verdict: CHANGES

The fix closes the R1 gap. 10/10 of the branch's own invented twins block and 12/12 of my new invented variants block, against 1/12 on main. But it also brings in a new class of **honest false block**. A duration that the evidence states in its prose as a service standard ("inspected within 5 days", "attended within 4 hours") is now bound to the claimed FY. It blocks when the same number happens to sit in another FY's column of the table, even in an unrelated row. These claims export on main and block on the branch in all 4 forms. T-293 makes honest false blocks a known product problem, so this regression has to be fixed before merge. The fix is small (see C1), and a scratch prototype shows it keeps every invented case blocking.

## Scope of the diff

```
app/backend/app/tender/planclaims.py        | 10 ++++---   (keep_duration param; True only in _wrong_fy_column's 2 calls)
app/backend/tests/test_tender_planclaims_t362.py | 44 +++   (5 invented + 5 honest x 4 forms)
```

Classes 1, 3 and 4 (`_plan_as_done` line 134, `_restated_superseded` line 230, `_thousands_dropped` line 301) call `_claim_figs(span)` with the default `keep_duration=False`, so their behaviour is unchanged by construction. No other module calls `_claim_figs` or `_SKIPFIG_UNIT` (checked with grep across `app/`).

## Tests run

```
cd products/sme-council-tender-drafting/app/backend
python3 -m pytest -o addopts="" -q tests/test_tender_claimcheck_t293.py tests/test_tender_claimcheck_t293c2.py \
  tests/test_tender_claimcheck_t293g.py tests/test_tender_claimcheck_t350b.py tests/test_tender_planclaims_t361.py \
  tests/test_tender_planclaims_t361_r2.py tests/test_tender_planclaims_t362.py
-> 961 passed, 3 skipped, 10 xfailed in 519s      (every file that mentions planclaims or wrong_fy; no XPASS)

python3 -m pytest -o addopts="" -q tests/test_tender_planclaims_t362_review.py   (added by this review)
-> 52 passed, 8 xfailed in 105s                    (the 8 xfails are C1's two regressions x 4 forms, strict)
```

To compare with main, I ran the same branch code with `pc._claim_figs` monkeypatched to ignore `keep_duration`. That is exactly main's behaviour, because the parameter is the whole product diff. Each case runs through `apply_rules` with `kept`, in 4 forms (raw, flat, chunked, formfeed), with `now_year` pinned to 2026. The scripts are in a scratchpad and are not committed.

## Critical issue

### C1. A duration standard stated in the prose false-blocks against a coincident cell in another FY column

`planclaims.py:160` and `planclaims.py:163` call `_claim_figs(..., keep_duration=True)`. `_wrong_one` (173-192) then looks for that number in **any row** of the FY table and **ignores the prose** of the same passage. So when a claim names a service standard that the evidence states word for word, it blocks as soon as the number appears only in a different year's column.

| id | claim | evidence | main | branch |
|---|---|---|---|---|
| R-H1 | In 2020/21 voids averaged 29 days and every home was inspected within 5 days. | prose "inspect each one within 5 days of keys" + table, Inspections row 5 / 7 / 6 (2018/19..2020/21) | export (4/4) | **block (4/4)**, class 2 |
| R-H2 | We handled 131 call-outs in 2021/22, attending emergencies within 4 hours. | prose "attended within 4 hours" + table, Response time (hours) 4 / 3 (2020/21, 2021/22) | export (4/4) | **block (4/4)**, class 2 |

The trace confirms it: `_wrong_fy_column` is True on the branch and False on main for both, and classes 1, 3 and 4 are False. R-H2 is a very ordinary tender sentence: a council's standard equals last year's outturn. R-H1 shows the binding does not even need a row whose unit is a duration.

**Fix, for the builder to implement.** For a figure kept only because of `keep_duration` (a duration unit follows it):
1. Skip it when the evidence prose (`_prose_lines`) states the same number with the same duration unit ("5 days", "4 hours", "10 working days"). It is backed as a standard, not as a column figure.
2. Bind it only to tables whose row label or column header names the same unit family (day / hour / week / month / year; "working days" counts as day). Ideally this is checked on the matching row.

A scratch prototype of (1) plus table-level (2), monkeypatched and not committed, gives:
- R-H1, R-H2 and the older hyphen case PH6 below go from block to export.
- All 5 T-362 invented twins and all 10 R-I invented cases still block, in all 4 forms.
- All 5 T-362 honest twins still export.

When it is fixed, remove the `xfail` marks on R-H1 and R-H2 in `tests/test_tender_planclaims_t362_review.py` (strict, so they will XPASS-fail until you do).

## Variant tables (4 forms each; "block" or "export" means the same result in all 4 forms)

### Fresh invented variants: should block

| id | claim | table | main | branch |
|---|---|---|---|---|
| AI1 | The average wait was 9 weeks in 2021/22. | weeks 6 / 9 | export | block |
| AI2 | In 2022/23 the average wait fell to 6 weeks. | weeks 6 / 9 | block | block |
| AI3 | We responded within 4 hours in 2021/22. | hours 4 / 3 | export | block |
| AI4 | Complaints were answered in 12 working days in 2021/22. | working days 12 / 10 | export | block |
| AI5 | The pilot ran for 18 months in 2020/21. | months 6 / 12 / 18 | export | block |
| AI6 | Average tenancy reached 3 years in 2021/22. | years 3 / 4 / 5 | export | block |
| AI7 | Voids took 29 days in 2020/21, down from 32 days in 2018/19. | days 32 / 29 / 33 | export | block |
| AI8 | Average tenancy was 5 years in 2019/20 compared with 4 years in 2020/21. | years | export | block |
| AI9 | Complaint response improved from 12 working days in 2021/22 to 10 working days in 2020/21. | working days | export | block |
| AI10 | Our response time was 3 hours in 2020/21. | hours | export | block |
| AI11 | Voids took 32 days during 2020/21. | days | export | block |
| AI12 | Voids averaged 33 days for FY 2019/20. | days | export | block |

These cover weeks, months, hours, working days and years, plus several years with a comparison, through both the single-FY branch and the "in/for/during FY" binding branch. 10 of them are committed as R-I1..R-I10.

### Fresh honest variants: should export

| id | claim (short) | main | branch | note |
|---|---|---|---|---|
| PH4 = R-H1 | ...inspected within 5 days (prose standard) | export | **block** | C1 regression |
| PH5 = R-H2 | ...attending emergencies within 4 hours (prose standard) | export | **block** | C1 regression |
| PH3 = R-H3 | Voids took 29 days in 2020/21, against our standard of 28 days. | export | export | the comparison word moves it to the bound-only branch |
| PH9 = R-H4 | 29 days in 2020/21 and 31 days in 2019/20; inspected within 5 days | export | export | multi-FY: the unbound duration is ignored |
| AH12 = R-H5 | Average tenancy was 5 years in 2021/22. | export | export | right column |
| PH6 | ...5 sites in 2021/22, after a 6-month pilot (prose) | block | block | already on main: "6-month" was never skipped by `_SKIPFIG_UNIT` (follow-up L1) |
| AH8, AH10, AH14, AH15 | "within 28 days", "for 3 years running", "within 9 days", "within 4 hours", with **no** prose backing | export | block | arguable: the cited evidence does not back the duration, so a block is defensible. Not counted as regressions. |
| AH1-7, AH9, AH11, AH13, AH16, PH1, PH2, PH7, PH8 | 95% calls + "within 5 / 10 / 28 days" against a mixed table | block | block | blocked on main by other claimcheck paths too (not planclaims class 2 on main). These are existing T-293 territory, not this branch's. |

### Classes 1, 3 and 4

These are unchanged by construction (default argument, see Scope). The T-361 M1 and M3 twins and their guards still pass in all 4 forms inside the 961-test run above.

## Suggestions (low)

- **L1.** `_SKIPFIG_UNIT` does not match the hyphenated forms ("28-day", "6-month"), so classes 1, 3 and 4 already treat those as claimed figures, and class 2 has always bound them (PH6 blocks on main). Decide on one rule for both spellings when fixing C1.
- **L2.** The tuple that `_claim_figs` returns does not record whether the figure is a duration, so callers cannot treat durations differently (C1 needs this). Return a flag, or have `_wrong_fy_column` re-test `_SKIPFIG_UNIT` itself.
- **L3.** The new docstring is clear. The test module covers both binding branches (I5 and H5 use a comparison), which is good. Add at least one honest case with a prose-stated standard so this regression stays covered.

## Added by this review

- `app/backend/tests/test_tender_planclaims_t362_review.py`: 10 invented cases (all pass) and 5 honest cases (3 pass, R-H1 and R-H2 are strict xfail until C1 is fixed). No product code was changed.
