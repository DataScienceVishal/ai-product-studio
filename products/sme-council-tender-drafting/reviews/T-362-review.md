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

## Re-check 1 (round 2, commit 0f114466): CHANGES

Round 2 adds `_duration_of`, `_prose_states_duration` and family-filtered `_wrong_one`. It fixes C1: R-H1 and R-H2 now export, and the coordinator reports 1021 passed / 3 skipped / 10 xfailed on the targeted files. I did not re-run those files or the full suite; the lead's full suite was running in this worktree. Here I ran 20 new adversarial variants, 4 forms each. "main" means branch code with `keep_duration` forced off, which matches main for class 2. All examples are invented.

### C2. The prose skip re-opens R1 when the passage's narrative restates a table figure for its own year

`_prose_states_duration` (planclaims.py, called from `_wrong_fy_column`) treats **any** prose mention of the same number and unit family as a "standard". It also counts sentences that tie the number to a **different** FY. Council reports often put a commentary line under a KPI table that restates the figure. When they do, the exact R1 shape exports again:

| id | claim | prose in the passage (+ the Voids / complaints table) | main | round 1 | round 2 |
|---|---|---|---|---|---|
| X1 | Voids took 33 days in 2019/20. | "Void turnaround rose to 33 days in 2020/21, our slowest year." | export | block | **export** |
| X3 | Voids took 32 days in 2020/21. | "In 2018/19 voids took 32 days." | export | block | **export** |
| X9 | Voids took 33 days in 2019/20, against 32 days in 2018/19. | "Void turnaround rose to 33 days in 2020/21." | export | block | **export** |
| X10 | Complaints were answered in 12 working days in 2021/22. | "Our standard is 10 working days; in 2020/21 we took 12 working days." | export | block | **export** |
| X2 | Voids took 33 days in 2019/20. | "Tenants receive 33 days' notice of any inspection." (unrelated, no year) | export | block | export (residual, low) |

The "round 1" column is the round-2 code with `_prose_states_duration` stubbed to return False. All 5 then block, so the prose skip alone causes these exports. None of them is a regression against main. But they leave R1 open in the passages most likely to carry it.

**Fix.** Pass the claimed year into `_prose_states_duration`. Count a prose sentence as a standard only when it names **no** FY or year, or names only the claimed FY. Split the line into sentences on `.!?;`, then skip any sentence where `_fy_keys(sent) - {claimed}` is non-empty or `tc._YEAR` finds a year. I tried this as a scratch monkeypatch (not committed). X1, X3, X9 and X10 then block in all 4 forms. Everything below keeps its round-2 result:
- every honest case exports: R-H1..R-H5, T-362 H1..H5, Y4, Y5, Y6, Y7, Y9, Y10;
- every invented case blocks: T-362 I1..I5, R-I1..R-I10, X4..X8.

X2 (an unrelated "33 days' notice" with no year) stays exempt. I accept that as a rare coincidence. Please add X1, X3 and X10 as regression tests.

### Other probes on round 2 (all 4 forms agree)

| id | kind | claim (passage) | main | round 2 | note |
|---|---|---|---|---|---|
| X4 | inv | within 4 hrs in 2021/22 (table "Response time (hrs)" 4 / 3) | block | block | "hrs" is not in `_SKIPFIG_UNIT`, so it is a plain figure, bound as on main |
| X5 | inv | within 4 hours in 2021/22 (same "hrs" table) | export | block | `_DUR_FAMILY` maps "hrs" to hour in the row label: good |
| X6, X7 | inv | 12 business / calendar days in 2021/22 | block | block | plain figures, as on main |
| X8 | inv | Void turnaround was 31 days in 2020/21 (header "KPI (days unless stated)") | block | block | |
| Y4 | hon | ...within 4 hours (prose "within 4 hrs") | export | export | the family match works across hrs and hours |
| Y5 | hon | ...within 12 working days (prose standard; 12 sits in 2020/21) | export | export | |
| Y6, Y7, Y9, Y10 | hon | right column; "over 12 months"; working-days comparison | export | export | |
| Y1, Y2 | hon | ...inspected within 5 days (header "KPI (days unless stated)", Inspections or Homes inspected row has 5 in 2019/20) | block | block | blocked on main already. On round 2, class 2 also fires, because a family match in **any** header (the first-column title) lets an unrelated count row bind (L4) |
| Y3 | hon | ...within 4 hrs (prose "within 4 hrs") | block | block | already on main: "hrs" is a plain figure, so the prose skip never applies (L5) |
| Y8 | hon | ...within a 4-week window | block | block | already on main, not class 2 |

**No honest regressions against main:** none of the 10 honest probes exports on main and blocks on round 2. Combined with C1's cases (R-H1..R-H5) and T-362 H1..H5, all honest twins keep their main result or improve.

### Low follow-ups

- **L4.** `_wrong_one` accepts a family match in **any** header cell (`any(_dur_family(h) == fam for h in hdr)`). A first-column title like "KPI (days unless stated)" lets every row bind, including count rows. Prefer the matched column's header or the row label, or treat "unless stated" as weak.
- **L5.** `_SKIPFIG_UNIT` and `_DUR_AFTER` disagree: "hrs", "calendar days" and "business days" are durations to `_DUR_AFTER`, but `_duration_of` gates on `_SKIPFIG_UNIT`, so they are plain figures. That gives no prose skip and no family filter (Y3 blocks while Y4 exports). Use one regex for both. L1 (hyphenated "28-day") still stands.

**Verdict for Re-check 1: CHANGES.** C1 is fixed. The one remaining item is C2: restrict the prose skip to sentences with no other FY or year.

## Re-check 2 (round 3, commit 854184d0): CHANGES

Round 3 passes the claimed year into `_prose_states_duration`. It splits prose on `.!?;` and drops any sentence that names another FY or a plain year. X1, X3, X9 and X10 now block, as intended. Y4, Y5, R-H1..R-H5 and T-362 H1..H5 still export. The coordinator reports the targeted files at 1037 passed / 3 skipped / 10 xfailed. I did not run any pytest files: the lead's full suite was running in this worktree. I re-ran the X and Y variants and 15 new ones (Z, W), each in 4 forms, on this code. "main" means `keep_duration` forced off. "r1" means `_prose_states_duration` stubbed to return False, which is round 1's behaviour. All examples are invented.

### C3. The year filter adds honest false blocks against main

A sentence that states a service standard is now ignored whenever it mentions any other year, even when the year has nothing to do with the figure. In each case the claim is "We handled 131 call-outs in 2021/22, attending emergencies within 4 hours." The table has Response time (hours) 4 / 3.

| id | prose in the passage | main | r1 | r3 |
|---|---|---|---|---|
| W1 | "Since 2018 emergencies have been attended within 4 hours." | export | block | **block** |
| W2 | "From April 2021, emergencies are attended within 4 hours." | export | block | **block** |
| W3 | "Our 2022/23 standard remains attendance within 4 hours." | export | block | **block** (arguable) |
| W5 | "Emergencies are attended within 4 hours (standard set in 2019/20)." | export | block | **block** |
| W7 | "Emergencies are attended within 4 hours, a standard unchanged since 2020/21." | export | block | **block** |
| W4 | "In 2021/22 emergencies were attended within 4 hours." | export | block | export |
| W6 | "We met our standard; emergencies are attended within 4 hours." | export | block | export |

"Since 2018" and "from April 2021" are ordinary ways to state a standard, and W1, W2, W5 and W7 are clean honest regressions against main. That is the T-293 problem this gate is guarding.

### C4. The sentence split still leaves the R1 shape open

The year in a narrative often sits in an earlier sentence or clause, or isn't in a form `_fy_keys` reads:

| id | claim | prose | main | r1 | r3 |
|---|---|---|---|---|---|
| Z1 | Voids took 33 days in 2019/20. | "Performance slipped in 2020/21. Voids took 33 days on average." | export | block | **export** |
| Z2 | Repairs took 5 days in 2019/20. | "In 2020/21 voids took 33 days; repairs took 5 days." (the `;` split drops the year) | export | block | **export** |
| Z8 | Repairs took 5 days in 2019/20. | "2020/21 results: voids 33 days; repairs 5 days." | export | block | **export** |
| Z3 | Voids took 33 days in 2019/20. | "In 2020/21, i.e. our worst year, voids took 33 days." (splits at "i.e.") | export | block | **export** |
| Z4 | Voids took 33 days in 2019/20. | "Voids rose to 33 days in FY20/21." (no key for "FY20/21") | export | block | **export** |
| Z5 | Voids took 33 days in 2019/20. | "Last year voids rose to 33 days." | export | block | **export** |
| Z6, Z7 | same | "in 2020-21" / "in the year to March 2021" | export | block | block |
| X2 | same | "33 days' notice" (unrelated, no year) | export | block | export |

None of these is a regression against main, but each leaves R1 open in an ordinary narrative pattern.

### Root cause and fix

Whether a sentence names a year is the wrong test for "this prose states a standard". C3 and C4 pull in opposite directions under any year-presence rule. What tells them apart is the **wording right before the figure**: a standard says "within / under / no more than / up to / at most / maximum (of) / standard is / target of" N units, while a measured figure says "took / rose to / averaged / was" N units. Proposed rule for `_prose_states_duration`:

1. The prose occurrence must have such a cue in the ~40 characters before the number, on the same line.
2. Reject it when the **clause** holding the figure names an FY other than `y`. The clause ends at `.` `;` `,` `(` before the figure and at `.` `;` `,` `(` `)` after it. Drop the sentence-level plain-year test, so "Since 2018 ..." and "From April 2021, ..." still back the claim.

I tested this in two scratch prototypes, with no file in the worktree changed:

- **Cue only (rule 1):**
  - All of these export: R-H1..R-H5, T-362 H1..H5, Y4, Y5, Y6, Y7, Y9, Y10, W1..W7.
  - All of these block: I1..I5, R-I1..R-I10, X1..X10 (X2 included), Z1..Z8.
  - Y1, Y2, Y3 and Y8 still block, but they block on main too.
  - One leak remains: Z9, "In 2020/21 we answered complaints within 12 working days." backing an invented "12 working days in 2021/22". It blocks on r3 and exports on cue only.
- **Cue + clause filter (rules 1 and 2):** Z9 and Z10 now block, and all of the above stay the same except W3 and W5. W3 ("Our 2022/23 standard ...") is arguable. W5 needs `(` added to the clause-end set after the figure; my prototype left it out.

Please add W1, W2, W5, W7 (honest) and Z1, Z2, Z3, Z5, Z9 (invented) as tests.

### Low follow-ups

L1, L4 and L5 are unchanged. X2 is fixed by the cue rule. Z4 (`FY20/21` and other 2-digit FY forms) is handled by the cue rule too, but `_fy_keys` not reading "FY20/21" is worth a separate look for class 2 as a whole.

**Verdict for Re-check 2: CHANGES.** C3 is an honest regression against main (W1, W2, W5, W7). C4 leaves R1 open in common narrative shapes. Both are addressed by making the prose skip depend on standard wording before the figure instead of on whether the sentence names a year.

## Re-check 3 (round 4, commit 7fa9d270): CHANGES

Round 4 requires standard wording right before the number (`_STD_BEFORE`) and drops a prose occurrence if its clause names another FY. I did not run pytest; the lead's full suite was running in this worktree. I re-ran the X, Y, W and Z variants plus 14 new ones, each in 4 forms, on this code. "main" means `keep_duration` forced off; "r1" means `_prose_states_duration` stubbed to return False. All examples are invented.

**Fixed against re-check 2:**
- W1, W2, W4, W5, W6 and W7 export.
- X1..X10 and Z1..Z10 all block, including X2 and Z4, which were left open in round 3.
- Every case from earlier rounds keeps its expected result, apart from W3, which is accepted as arguable.

### C5. Honest regressions against main: standard wordings outside the `_STD_BEFORE` list

The C1 shape (R-H2) still false-blocks when the passage states the standard in any wording the list doesn't cover. In each case the claim is "We handled 131 call-outs in 2021/22, attending emergencies within 4 hours." The table has Response time (hours) 4 / 3.

| id | prose in the passage | main | r1 | r4 |
|---|---|---|---|---|
| W8 | "Our 4-hour emergency standard applies to all call-outs." | export | block | **block** |
| W9 | "We set a maximum response time of 4 hours for emergencies." | export | block | **block** |
| W10 | "Emergencies are attended in 4 hours or less." | export | block | **block** |
| W11 | "Emergency response target: 4 hours." | export | block | **block** |
| W14 | "Emergencies must be attended no later than 4 hours after the call." | export | block | **block** |
| W16 | "Since 2019/20 we attend all emergencies within 4 hours." | export | block | **block** (the clause veto reads "since 2019/20" as another FY) |
| W12, W13, W15, W18 | "aim to attend within", "target is to attend within", "within 4 hours of the call (2021/22 contract)", "within 4.0 hours" | export | block | export |

Six common ways to word a standard regress against main, and requiring the cue right before the number is what causes it. The PASS bar is no honest regression against main, so this stays CHANGES.

### Residual leaks against r1 (narrow, acceptable as low)

| id | claim | prose | main | r1 | r4 |
|---|---|---|---|---|---|
| Z11 | Voids took 33 days in 2019/20. | "In 2020/21, homes were re-let within 33 days." (a comma cuts the year off) | export | block | export |
| Z12 | same | "During 2020/21 void times slipped; homes were re-let within 33 days." | export | block | export |

Z13 ("in under 33 days in 2020/21") and Z14 ("Our standard was 12 working days in 2020/21, now 10.") block. The leaks need standard wording **and** a year cut off by punctuation. They are never worse than main, so I accept them as a low follow-up.

### Fix (prototype checked in scratch, no worktree files changed)

Make the cue sentence-level, rule out narrative figures by the verb before the number, and stop the clause veto treating "since / from FY" as a binding year:

1. Split the prose line into sentences on `(?<=[.!?])\s+(?=[A-Z])`. A sentence is a standard sentence when it contains `within | under | no (more|later|longer) than | not more than | less than | or (less|fewer|sooner) | up to | at most | max(imum) | standard(s) | target(s) | aim* | must | commit* | pledge* | promise* | guarantee* | SLA`.
2. Reject the occurrence when a measured verb (`took | take(n|s) | averag* | rose | fell | increased | decreased | reached | stood | total(l)ed | improved | slipped | dropped | climbed`), followed by up to 2 words, comes right before the number. Do **not** include `was` / `were`, because "were attended within 4 hours" is a standard (W4).
3. Let the unit match accept a hyphen (`^\s*-?\s*(?:working |calendar |business )?(days?|hours?|hrs?|...)`) so "4-hour standard" counts.
4. Clause veto as now (cut at `; , ( )`), but first remove `since|from (FY)? <FY>` from the clause.

Prototype results on 77 cases (X1..X10, Y1..Y10, Z1..Z14, W1..W18, T-362 I1..I5 and H1..H5, R-I1..R-I10, R-H1..R-H5), each in 4 forms:
- every invented case blocks except Z11 and Z12, the residual above;
- every honest case exports except Y1, Y2, Y3, Y8 and W17, which block on main too, and W3, which is accepted.

Please add W8, W9, W10, W11, W14 and W16 as export tests.

**Verdict for Re-check 3: CHANGES** (C5). The low follow-ups still stand: L1, L4, L5, Z11/Z12, and the `FY20/21` key form.

## Re-check 4 (round 5, commit 12bc2767): PASS

I ran everything against the **actual branch code** at 12bc2767; no prototype was patched in. I did not run pytest: the lead's full suite was running in this worktree, and the coordinator reports t362 + t362_review at 184 passed and t361/t361_r2/t293g/t350b at 596 passed. As before, "main" means `keep_duration` forced off, and "r1" means `_prose_states_duration` stubbed to return False. All examples are invented.

**Evidence: 4 forms each (raw, flat, chunked, formfeed), and every case gives the same result in all 4**

- **rc1, rc2 and rc3 sets** (X1-X10, Y1-Y10, Z1-Z14, W1-W18) plus 8 new probes:
  - Z15: "Our target is 28 days but in 2020/21 it was 33 days."
  - Z16: "Against our 28-day target, voids averaged 33 days in 2020/21."
  - Z17: "We missed the standard in 2020/21: voids lasted 33 days."
  - Z18: "In 2020/21 voids were 33 days, above target."
  - Z19: "Our target was missed. In 2020/21 homes stood empty for 33 days."
  - W19: "Emergency attendance standard (all years): 4 hours."
  - W20: "We commit to attend within 4 hours, 24/7."
  - W21: "Our SLA is 4 hours from call to arrival."

  That is 60 cases in total.
  - **Invented (32):** all block except Z11 and Z12. Z15-Z19 all block, so standard wording elsewhere in a narrative sentence does not open a leak.
  - **Honest (28):** all export except Y1, Y2, Y3, Y8 and W17, which also block on main, and W3, which is accepted as arguable. W8, W9, W10, W11, W14 and W16 (C5) and W19, W20 and W21 export.
- **Test-file cases** read from the branch's own lists (T-362 I/H, review INV/HON/_W/_Z): 42 cases, all as expected.
- **Round-1 sets:**
  - The AI1-AI12 invented variants: 12/12 block, against 1/12 on main.
  - The PH set: PH4 and PH5 (the C1 regressions) export. PH1, PH2, PH6, PH7 and PH8 block exactly as on main.
  - The AH set: AH8, AH10 and AH14 now export, as on main, thanks to the unit-family filter. AH15 still blocks. It has no prose backing, and its "4 hours" is the 2020/21 column value, so it is a wrong-year figure. I classed it arguable in round 1, and a block is defensible.

**Against the PASS bar:**
- No honest variant exports on main and blocks on the branch, apart from W3, which is accepted.
- The only invented variants that blocked in round 1 and now export are Z11 and Z12. Both are narrow (standard wording plus a year split off by punctuation) and never worse than main. They are documented in the docstring.

### Follow-ups (low, not blocking)

- **Z11 / Z12.** Standard wording with the year split off by `,` or `;`, for example "In 2020/21, homes were re-let within 33 days.", still exempts an invented "33 days in 2019/20". This would need clause-to-clause year carry-over.
- **L1.** The hyphenated forms ("28-day", "6-month") are still not skipped by `_SKIPFIG_UNIT`. That affects classes 1, 3 and 4, and class 2 always binds them (PH6 blocks on main and on the branch).
- **L4.** `_wrong_one` accepts a unit-family match in **any** header cell. A first-column title like "KPI (days unless stated)" lets unrelated count rows bind (Y1 and Y2 block, as on main).
- **L5.** `_SKIPFIG_UNIT` and the duration-unit regexes disagree. "hrs", "calendar days" and "business days" are plain figures to `_duration_of`, so they get no prose skip and no family filter (Y3 blocks while Y4 exports).
- **FY20/21.** `_fy_keys` does not read two-digit FY forms ("FY20/21", "FY 20/21"). This is worth a separate look for class 2 as a whole.
- **W3.** "Our 2022/23 standard remains ... within 4 hours" blocks a 2021/22 claim. Accepted as arguable.

**Verdict for Re-check 4: PASS.** T-362 can merge once the lead's full suite is green.
