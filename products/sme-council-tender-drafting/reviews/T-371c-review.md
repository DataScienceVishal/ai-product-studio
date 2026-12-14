# T-371c review: H11 unit word before a next label (T-365 F4)

Branch `p/sme-council-tender-drafting/T-371c` at c922fd67, compared with `origin/main` (e4f4818c). Reviewer: reviewer agent, 2026-12-14.

## Verdict: CHANGES

The fix clears H11, but it fails open. `_unit_leads` treats any word that starts two label gaps, each followed by a different word, as a unit. That
pattern is just as common for a **noun shared by sibling labels** ("Vans North: 12 / Vans South: 9"). In those layouts the previous label's value
picks up that noun, so invented claims that main blocks now export. The build note lists this as a "residual risk". Under the fail-closed bar it is a
blocker, because the layouts are ordinary council or supplier figures, not unusual edge cases.

## Summary of the change

- `claimcheck.py` around lines 1688-1710: new `_unit_leads(text)` (lru_cache 16). For each figure that is a label value followed by another
  `label:`, it records the gap's first word and the rest of the gap. It returns the first words that appear with two or more different rests.
- `claimcheck.py` around lines 1722-1726: when `_near_words(label=True)` would blank the after-gap, it now keeps the gap's first word if that word is in
  `_unit_leads(text)` and the gap has two or more words.
- Tests: the strict xfail was removed, and H11 joined the HON twins. The new U01-U05 honest and V01-V08 invented twins each run in 4 forms.

## Critical issue

### C1. Sibling-label nouns are read as units, so invented claims export (fail-open regression)
`app/backend/app/tender/claimcheck.py`, `_unit_leads` (about lines 1695-1710) and the keep branch in `_near_words` (about line 1726).

The rule "a word that leads two gaps with different following words" cannot tell `4 hours Urgent repairs:` / `24 hours Routine repairs:` (a unit)
apart from `4 Vans North:` / `12 Vans South:` (the first word of sibling labels). I ran my own probes through the same `_run` as the T-361/T-365
tests, in all four forms (raw, flat, chunked, formfeed). Main blocks every one of these, and the branch exports every one in all four forms:

| id | claim (invented) | passage | main | branch |
|---|---|---|---|---|
| A1 | We run 4 vans. | `Fleet\nDepots: 4\nVans North: 12\nVans South: 9` | block | **export** |
| A2 | We have 3 staff. | `Organisation\nSites: 3\nStaff North: 40\nStaff South: 45` | block | **export** |
| A3 | We have 12 offices. | `Staff\nVans: 12 Offices Alpha: 3 Offices Beta: 2` | block | **export** |
| A4 | We have 4 offices. | `Estate\nRegions: 4 Offices Alpha: 3 Offices Beta: 2` | block | **export** |
| A5 | We employ 25 engineers. | `Workforce\nManagers: 25\nEngineers gas: 60\nEngineers electrical: 40` | block | **export** |
| A6 | We hold 8 contracts. | `Portfolio\nBoroughs: 8\nContracts housing: 14\nContracts highways: 6` | block | **export** |
| A11 | We have 2 managers. | `Team\nSites: 2 Managers North: 3 Managers South: 4 Managers East: 5` | block | **export** |
| A12 | We have 30 vehicles. | `Assets\nStaff: 30 Vehicles owned: 12 Vehicles leased: 8` | block | **export** |

In each case the claim takes the figure of label X and attaches the noun of the next sibling labels. That is exactly the "unit borrowed from the
neighbouring label" invention the T-245 blanking exists to stop. V06 in the new tests covers only the single-word gap (`Vans: 12 Offices: 3`), so
it never reaches the new branch.

Checks that did not regress: A7 (`Complaints: 10 working days Stage two: ...`, wrong claim) still blocks; A10 still blocks; A8 exports on both
(pre-existing, not this branch). Honest H1 (the H11 passage) now exports, as intended.

**Fix direction (for the builder; any fix must keep A1-A12 blocking):**
- Require evidence that the word is a unit of the values, not the start of a label. For example, the word must also follow the **last** value
  of the run (the value with no next label: `Routine repairs: 20 days` / `... 24 hours` at end of line or block). In H11 every value
  carries a unit word. In A1-A6 the last value (`9`, `45`, `2`, `40`, `6`) has none.
- Or: the word must appear as the gap's first word after **every** label value in the run, including the first and the last. "Repeated
  twice" is not enough.
- Or: restrict it to a closed list of unit words (hours, days, working days, weeks, months, minutes, %, units, staff-days...). This is the
  narrowest change and the easiest to reason about for a block-only check.
- Add A1-A6, A11 and A12 as invented twins in 4 forms. They must block on the branch, and they pass on main today.

## Suggestions

- S1. The build note's "Residual risk" paragraph named this exact case (`4 Offices Alpha: 3 Offices Beta: 2`). A known fail-open in a block-only
  checker should be a blocker, not a residual note. It would be worth adding that to the builder brief.
- S2. Performance is fine. `_unit_leads` is linear: 0.15 s for 1.65 MB of label text, and the cost grows in step with size (93 KB 0.009 s,
  388 KB 0.037 s, 1.65 MB 0.153 s). It is only called on the label-next path. `lru_cache(maxsize=16)` keyed on the full text is fine, because the
  callers (`claimcheck.py` lines 1450 and 1500) pass the same text for every figure in one comprehension. Python caches string hashes, so a hit costs
  nothing extra. Memory is at most 16 retained passage strings, which is acceptable.
- S3. `_gap_words` duplicates the `w` lambda's regex in `_near_words`. Reuse `_GAP_WORD` there.
- S4. Test quality: the U and V twins test real behaviour in 4 forms, which is good. But no V twin exercises the new code path with a multi-word
  sibling-label gap, and that is the only path the change opens. The build note says "V01-V08 pass both ways". That confirms they do not detect
  the regression risk this change introduces.

## Evidence

- Probe script: run against both worktrees with `/tmp/claude-0/venv371c`. Results: A1-A6, A11 and A12 are `True` (blocking) on main and `False` on the
  branch in raw/flat/chunked/formfeed. H1 is `True` on main and `False` on the branch (the intended fix).
- Tests on this head: `tests/test_tender_labelpairs_t365.py` plus all `tests/test_*claimcheck*.py`, run with `-n 4`. The result is in the section below.

## Test run (this head)

`python -m pytest -q -n 4 tests/test_tender_labelpairs_t365.py tests/test_*claimcheck*.py`: exit 0, 10749 passed, 59 skipped, 30 xfailed, 0 failed.
The suite is green, but green tests do not clear C1: no existing test covers a sibling-label noun gap on the new code path.

## Re-check 1 (head e970c872): CHANGES

The round-2 fix: a word counts as a unit lead only when the chain's last value (the one with no label after it) "carries a word". It closes A1-A6,
A11 and A12 as written: they block on main and on the branch in all 4 forms, and they are now in the invented twins. But the condition is "**any** word
after the last value". It is not "the same unit word". The last value's gap also runs past the newline and past the end of the table into whatever text
follows. So almost every real passage meets the condition, and C1 comes back.

### C1b. Any text after the table re-opens the sibling-noun fail-open (`claimcheck.py` `_unit_leads`, about lines 1696-1718, the `if aw:` branch)

New invented probes, base `Fleet\nDepots: 4\nVans North: 12\nVans South: 9`, claim "We run 4 vans." (the figure of Depots with the noun of the
sibling labels). Results per form are raw/flat/chunked/formfeed (B = blocks, e = exports):

| id | what follows the last value | main | branch |
|---|---|---|---|
| B1 | ` vans` (builder's named residual) | BBBB | **eeee** |
| B4 | `\nSource: fleet register 2025` | BBBB | **eeee** |
| B5 | `\nAll vehicles are Euro 6 compliant.` | BBBB | **eeee** |
| B6 | `\n\nOur depots operate seven days a week.` | BBBB | **eeee** |
| B7 | ` in total` | BBBB | **eeee** |
| B9 | `\nVehicle policy\nAll vans are tracked.` | BBBB | **eeee** |
| B10 | 4-row chain, last `Vans East: 7 approx` | BBBB | **eeee** |
| B13 | flat prose `Fleet summary. Depots: 4 Vans North: 12 Vans South: 9 Electric vans are on order.` | BBBB | **eeee** |
| B2 | "We have 3 staff." / `...Staff South: 45 total` | BBBB | **eeee** |
| B3 | "We employ 25 engineers." / `...Engineers electrical: 40 (approx)` | BBBB | **eeee** |
| B8 | "We hold 8 contracts." / `...Contracts highways: 6 (as at March)` | BBBB | **eeee** |
| B11 | "We have 12 offices." / `Vans: 12 Offices Alpha: 3 Offices Beta: 2 Total headcount 140` | BBBB | **eeee** |

Only B12 (a pipe-delimited row ending in `| Notes`) still blocks. B4, B5, B6 and B9 are the most serious. A source line, a following sentence or
the next heading after a small `label: value` list is the normal shape of an uploaded council or supplier document. With these, the A-series inventions
export again, even in the raw form with a blank line between. The added A twins pass only because each passage ends exactly at the last figure.
A9 (the odd `4\nhours Urgent repairs:` layout) now exports too. It is borderline and not counted.

The honest H11 passage still exports, and so does H3 (H11 plus a `Source:` line). The intended fix works.

**Fix direction:**
- Require the last value's trailing word to be the **same stem** as the lead word (H11: `20 days` vs lead `hours` would then fail, so allow it
  if the trailing word is itself a lead word or a unit). Or, simpler and fail-closed, use a closed list of time and quantity unit words (hours,
  days, working days, weeks, months, minutes, years, %, ...) as the only words that may be kept.
- Bound the last value's gap to its own line or cell (stop at a newline in raw form and at a sentence end), and only count the **first** word
  after the value.
- Add B1-B11 and B13 as invented twins in 4 forms. All of them block on main today.

### Tests (e970c872)
`python -m pytest -q -n 4 tests/test_tender_labelpairs_t365.py tests/test_*claimcheck*.py`: 10781 passed, 59 skipped, 30 xfailed, 0 failed.
Performance is unchanged: one linear pass, and `_ends_colon` is now checked first, which is cheaper. Review S3 (reuse `_GAP_WORD`) is done.

### Verdict after Re-check 1: CHANGES (C1b)

## Re-check 2 (head 06a3a183): CHANGES

The closed time-unit list (`_TIME_UNIT_WORDS`) closes every earlier probe. A1-A6, A11, A12, B1-B11 and B13 block in all four forms, on main and on the
branch. H1/H11, H3 and H5 (an honest mixed hours/days table) export as intended. Wrong-unit, wrong-row and wrong-year probes against the list (C7-C14)
also still block. But the list has a hole: a time word is often the **first word of a label** ("Hours contracted", "Days lost", "Months delivery",
"Years experience"). In that layout the value of the row before picks up the time word, which is the same C1 mechanism.

### C1c. A time-unit word that starts sibling labels is read as a unit (`claimcheck.py` `_unit_leads`, `_TIME_UNIT_WORDS`)

Invented claims, raw/flat/chunked/formfeed (B = blocks, e = exports):

| id | claim (invented: the figure belongs to another row) | passage | main | branch |
|---|---|---|---|---|
| C5 | Our operatives work 38 hours a week. | `Workforce\nOperatives: 38\nHours contracted North: 37\nHours contracted South: 40` | BBBB | **eeee** |
| D3 | Our operatives work 38 hours. | same as C5 plus `\nSource: payroll` | BBBB | **eeee** |
| D4 | Our drivers work 12 hours a week. | `Workforce\nDrivers: 12 Hours worked weekdays: 40 Hours worked weekends: 8` | BBBB | **eeee** |
| D1 | Sickness absence was 4 days. | `Absence\nSites: 4\nDays lost North: 9\nDays lost South: 3` | BBBB | **eeee** |
| D6 | Our contract runs for 5 months. | `Contract\nLots: 5\nMonths mobilisation: 2\nMonths delivery: 24` | BBBB | **eeee** |
| D7 | Engineers have 10 years experience. | `Team\nEngineers: 10\nYears experience lead: 20\nYears experience average: 8` | BBBB | **eeee** |

These are realistic tender inventions. Contracted hours, days lost, contract months and years of experience are among the most common figures in
council quality questions, and swapping a headcount for an hours or experience figure is exactly what the check must catch. C1, C3, C4, C6 and D2
(similar shapes) still block, so the hole depends on the exact wording, but it is real. D8 ("work 37 hours", the real North figure) now exports in
raw and chunked forms. That one is honest-ish and not counted.

**Fix direction (keep the time list, add a discriminator that H11 meets and these do not):**
- Require the chain's **last** value to be followed, on its own line or cell, by a time-unit word from the list as its first trailing word (H11:
  `20 days`). In C5, D1, D4, D6 and D7 the last value (`40`, `3`, `8`, `24`, `8`) is bare, or is followed by a non-unit word or a newline and the
  next heading. Re-check 1 showed that "any word" is not enough. It has to be a list word, bounded to the line or sentence.
- And/or, in raw and chunked forms, keep the unit only when it is on the same line as its value (`4 hours\nUrgent`), not at the start of the next line
  (`38\nHours contracted`). In flat form, when this cannot be told apart, fall back to blocking.
- Add C5, D1, D3, D4, D6 and D7 as invented twins in all four forms. All of them block on main.

### Tests (06a3a183)
`python -m pytest -q -n 4 tests/test_tender_labelpairs_t365.py tests/test_*claimcheck*.py`: 10829 passed, 59 skipped, 30 xfailed, 0 failed.
Performance is unchanged: one linear pass, and the list is a fixed set of stems.

### Verdict after Re-check 2: CHANGES (C1c)
