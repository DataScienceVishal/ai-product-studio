# T-500 review: acronym tails before the claim, council support, vague self-praise

Branch `p/sme-council-tender-drafting/T-500`, HEAD `6bfb5039`, diff `origin/main...HEAD` (code commit `ec3f9c10`, tests `1b4b3301`, `6bfb5039`).

**Verdict: CHANGES**

## Summary
All the leaks the task lists now block. The council-support and vague self-praise changes work, and the nits are done. But the new `_CAP_RUN_CLAIMISH` guard treats **any** all-caps or internal-capital word in a leading capitalised run as a credential. That causes a new class of false blocks on ordinary honest openings that are very common in UK public-sector tenders ("For the NHS, ...", "Across the UK, ...", "At NHS Fife, ..."). The T-494b probe corpus has no acronym-bearing honest leads, so the build note's "honest blocked 4,836 -> 4,836" result cannot detect this.

## Evidence
- Targeted tests (t500, t494*, t292b), run in a scratch venv: **322 passed, 3 xfailed, 0 failed** (22.7s). I did not run the full suite; the coordinator is running it.
- Probes: I called `apply_rules` + `blocking` directly on `origin/main` (extracted via `git archive`) and on the branch. The evidence text names every organisation used. The claim is `we hold ISO 9001 [E-1]` (supported). Scripts are in the reviewer's scratchpad (`probe.py`, `probe2.py`, `probe3.py`).

### Listed leaks: fixed
| Draft | main | branch |
|---|---|---|
| `and we are BCorp, We hold ISO 9001 [E-1].` | exports | blocks |
| `and we are a B-Corp, ...` / `and we are a Bcorp, ...` | exports | blocks |
| `At Eastvale Borough Council and we are BCorp, ...` | exports | blocks |
| `At Eastvale we have EL, ...` / `At NHS Fife we have EL, ...` | exports | blocks |
| `In Eastvale we are on the DPS, ...` / `At Acme we have PL, ...` | exports | blocks |
| `We hold ISO 9001 [E-1], with the support of the council.` (space, `,`, `;`) | exports | blocks |
| `... as you can see, we are trusted.` | exports | blocks |

These still export, as they should: `in our experience`, `run by the council`, `as the council requires`, `At Eastvale Borough Council, we hold ...`, `In Eastvale, we hold ...`.

## Findings

### 1. BLOCKING: false blocks on honest leads that contain an acronym or internal-capital name
`app/backend/app/tender/claimcheck.py`, `_CAP_RUN_CLAIMISH` (new, near line 5126), used in `_uncovered_clause` (line 5062).

The alternatives `\b[A-Z]{2,}\b` and `\b[A-Z][a-z]*[A-Z]\w*` match any acronym or Mc/Mac/De-style name. They are not limited to credentials. Each of these honest drafts exported on main and **blocks on the branch** with `No claim covered part of this sentence: "<lead>"`:

- `Across the UK, we hold ISO 9001 [E-1].`
- `In the UK, ...`
- `For the NHS, ...`
- `At NHS Fife, ...`
- `For the DfE, ...`
- `In the EU, ...`
- `At the BBC, ...`
- `At McKenzie Cleaning, ...`

Why it matters: "UK", "NHS", "DfE" and "EU" openings are routine in council tender answers. Each false block means the SME has to rewrite or override an honest sentence. That is the "honest blocked" cost the product is trying to bring down.

Fix: narrow the guard to the actual signals. The task's leaks are all caught by first-person words, a leading coordinator, or a short credential-acronym list. I monkeypatched this pattern into the branch (probe3):

```python
_CAP_RUN_CLAIMISH = re.compile(r"\b(?i:we|our|us|i['’]m)\b|^[\s,;(\[]*(?i:and|or|plus|also)\b|"
                               r"\b(?i:B\s?-?Corp\w*|DPS|EL|PL|ISO|CHAS|DBS|CSCS|SSIP|SMAS|NVQ)\b")
```

Result: all 8 honest leads above export again. All 10 `PREFIX_LEAKS` and the 4 named-lead leaks (with and without a comma) still block. You could also reuse an existing credential-acronym list in `claimcheck.py`, if there is one, instead of adding another.

### 2. BLOCKING (tests): no honest-lead test with an acronym
`tests/test_tender_claimcheck_t500.py`: `test_honest_tail_exports` only covers tails. Nothing tests honest **leads**, so finding 1 went through green. Add a parametrised export test covering `Across the UK`, `For the NHS`, `At NHS Fife`, `At McKenzie Cleaning` and `For the DfE`, plus the existing `At Eastvale Borough Council` and `In Eastvale`. The T-494b probe should also gain acronym-bearing honest leads, so its "honest blocked" figure can see this class.

### 3. Low (follow-up): sibling council-endorsement phrasing still exports
`We hold ISO 9001 [E-1], with support from the council.` exports with all three separators, on main and on the branch. It is the same claim as the newly blocked "with the support of the council". Suggest extending `_COUNCIL_ENDORSE` with `support\s+from\s+(?:the\s+)?councils?`.

### 4. Low: "trusted" and "experienced" are handled differently
`and we are trusted` now blocks, but `and we are experienced` still exports, because `_VAGUE_SELF_PRAISE` matches `experience` but not `experienced`. This looks like a deliberate choice (it stays in the t292b HONEST list), but write the reason down in a comment so a later change doesn't "fix" it by accident.

### 5. Low: full suite not re-run after the test-only fixes
The build note says so itself. The coordinator's full run covers this. Merge only once it is green.

### Nits (done correctly)
- `_COUNCIL_WE` is renamed to `_COUNCIL_WORD`.
- The `_FIRST_PERSON` branch is removed. `_PRONOUN_WE`'s `\bwe\b` does match `we've`/`we're`; probes confirm `and we've experience` blocks.
- The inline split is named `_SENT_END`.
- The t292b HONEST change (removing "and we are trusted") is intended and consistent.

## Security / performance
- No new endpoints and no data access.
- The new regexes are linear with no nested quantifiers, so there is no ReDoS risk.
- No AI cost change.

## Re-check 1 (HEAD `bf0416d7`)

**Verdict: CHANGES** (one small regex fix; everything else is fixed)

### Evidence
- Targeted tests (t500, t494*, t292b), with `/usr/bin/python3` in the worktree: **343 passed, 3 xfailed, 0 failed** (28.6s).
- Probes call `apply_rules` + `blocking` directly. The draft is `<lead>, we hold ISO 9001 [E-1].`, and the evidence names every organisation and place used. I ran each probe on `origin/main` (a `git archive` copy) and on the branch. The scripts are `probe4.py` and `probe5.py` in the reviewer scratchpad.

### Findings 1 to 4: fixed
- F1: these export on the branch: `Across the UK`, `For the NHS`, `At NHS Fife`, `For the DfE`, `At McKenzie Cleaning`, `For the MoJ and the DfE`, `Like the NHS`, `At HMRC`, `In Plymouth and the UK`. Tested with both `we` and `We` after the comma.
- All leaks still block, with and without a comma. That covers the full T-500 list plus new ones: `At NHS Fife we have EL`, `At DWP sites we have EL`, `Across the UK we are on the DPS`, `At HMRC our team is DBS checked`, `In the NHS and HMRC estate and we are BCorp`, `or SMAS`, `also CHAS`, `plus BCorp`, `and we are a B Corporation`.
- F2: 10 honest-lead rows, 8 acronym-lead leak rows and 3 "support from the council" rows were added and pass.
- F3: `with support from the council` / `from councils` now block with all three separators (space, `,`, `;`).
- F4: the comment is present. `and we are experienced` still exports; `as you can see, we are trusted` blocks.

### New ISO/CHAS/DBS list
The list causes no new false blocks in the cases asked about. `At ISO-certified sites`, `At ISO 9001 sites`, `For CHAS-accredited buyers`, `At the DBS office`, `For the ISO audit`, `At DWP sites`, `In the NHS and HMRC estate` and `Across NHS and DWP sites` all block, but **they block identically on main**. The cause is the existing rule that lowercase content words such as "sites", "estate" and "office" in an uncovered lead need covering. It is not T-500. See follow-up F-B.

### R1-1. BLOCKING: two parts of the narrowed `_CAP_RUN_CLAIMISH` add new honest false blocks (the same class as F1)
`app/backend/app/tender/claimcheck.py`, `_CAP_RUN_CLAIMISH` (around lines 5129-5130). These export on main and **block on the branch** with `No claim covered part of this sentence`:

| Lead | Cause |
|---|---|
| `Also in Eastvale,` / `Also across the UK,` / `Also in the UK,` | leading-coordinator alternative `^...(?i:and\|or\|plus\|also)\b` |
| `And in Eastvale,` / `Or in Eastvale,` | same |
| `Plus Dane Housing,` (a real UK housing association) | same |
| `In El Paso,` / `At El Corte Ingles,` | the acronym list is inside `(?i:...)`, so `EL` matches "El" (and `PL` would match "Pl") |

"Also across the UK, ..." is a normal tender opening. This was my own suggested regex from round 1, so the regression is partly mine.

**Fix (verified):** drop the coordinator alternative and make the acronym list case-sensitive, keeping only the B Corp variants case-insensitive:
```python
_CAP_RUN_CLAIMISH = re.compile(r"\b(?i:we|our|us|i['’]m)\b|\b(?i:B\s?-?Corp\w*)|\b(?:DPS|EL|PL|ISO|CHAS|DBS|CSCS|SSIP|SMAS|NVQ)\b")
```
I monkeypatched this into the branch. All the leads in the table export again. Every leak listed above still blocks, including `and BCorp`, `plus BCorp`, `or SMAS` and `also CHAS`, because the acronym does the work there. The same targeted tests give **343 passed, 3 xfailed** with the patch. Add `Also across the UK,`, `And in Eastvale,` and `In El Paso,` to `HONEST_LEADS`.

### Follow-ups (low, non-blocking)
- **F-A:** an honest lead that *names* a credential body still blocks: `At ISO Central Secretariat,` and `For DBS Barring,`. These are rare in tenders, so accept it for now, but note it next to the list.
- **F-B (pre-existing on main):** honest leads with a lowercase location noun block: `At DWP sites,`, `In the NHS and HMRC estate,`, `At ISO-certified sites,`, `At the DBS office,`. Consider adding common location nouns (sites, estate, office, premises, schools, depots) to `SCAFFOLD_WORDS` in a later task, with leak tests alongside.
- **F-C:** the T-494b 50k-draft probe script is not in the repo, so the "honest blocked" figure cannot be re-run. Commit it, or add a probe file under `tests/`, in a later task.
- **F-D:** carried over from round 1: merge only after the coordinator's full suite is green.

## Re-check 2 (HEAD `e0f9bfeb`)

**Verdict: CHANGES** (tests only; the code fix is correct)

### Evidence
- Targeted tests (t500, t494*, t292b), `/usr/bin/python3`, run in the worktree: **345 passed, 5 xfailed, 0 failed** (20.4s).
- Probe `probe6.py` in the reviewer scratchpad was run on the branch and on a `git archive` copy of `main` (`e16484eb`).

### 1. Regex: matches the proposal
`_CAP_RUN_CLAIMISH` at `app/backend/app/tender/claimcheck.py:5131-5132` is the same as the Re-check 1 fix. `’` in the raw string is the same character as the literal `’`. The new comment explains why the acronyms match case-sensitively.

### 2. Leaks: all still block
On the branch, with and without a comma, all of these block: `and BCorp`, `plus BCorp`, `or SMAS`, `also CHAS`, `and NVQ`, `and we are BCorp`, `and we are b-corp`, `and we are a B Corporation`, `and we have EL`, `and we hold DBS`, `Also we are ISO certified`, `At NHS Fife we have EL`, `Across the UK we are on the DPS` and `At HMRC our team is DBS checked`. Main lets six of these through in the comma form, so the branch is stricter than main, which is the intent of T-500. `Also across the UK,`, `Also in the UK,`, `And in Eastvale,` and `Or in Eastvale,` now export.

### 3. Xfail claim: the facts are right, the reason is wrong
It is true that `_named("Plus Dane Housing, We hold ISO 9001 [E-1].")` and `_named("In El Paso, ...")` block on both main and the branch, and that T-500's code is not the cause. But this is **not an honest false block**:
- The cause is the fact-trigger name check at `claimcheck.py:5574-5588` (T-230 C2 / T-235). A capitalised name in the sentence that appears in no cited passage counts as an invented fact. The reason given is `No claim covered the facts in this sentence.`
- The `_EV` fixture in `test_tender_claimcheck_t500.py` does not mention Dane Housing or El Paso. So blocking is the **correct** behaviour: the draft names an organisation the evidence does not support. Control check: `At Dane Housing,` and `In Paso,` (no coordinator and no `El`) block in the same way.
- When the evidence names them (`... Also at Plus Dane Housing and El Paso.`), both leads **export on the branch and on main**. That is exactly the R1-1 regression, and it is now fixed.

### R2-1 (test-only, must fix before merge)
`tests/test_tender_claimcheck_t500.py:65-69`. The strict xfail pins the wrong thing. It does not guard the R1-1 fix: if someone made `EL` case-insensitive again, this test would still xfail, so nothing would fail. It also tells the next run that correct behaviour is a bug. Fix:
1. Add `Plus Dane Housing` and `El Paso` to `_EV`.
2. Move `"Plus Dane Housing,"` and `"In El Paso,"` into `HONEST_LEADS`.
3. Delete `test_honest_lead_pre_existing_block`.
4. Drop or re-scope follow-up T-501. Its premise is wrong.

### Still open (non-blocking, from Re-check 1)
- `At El Corte Ingles,` still blocks even when the evidence names it. It blocks the same way on main, so the cause is not T-500. I did not trace it; low priority.
- F-A, F-B, F-C and F-D still stand.

## Re-check 3 (HEAD `8d072ed3`)

**Verdict: PASS**

### Evidence
- The R3 diff touches tests only (`tests/test_tender_claimcheck_t500.py`). It does what R2-1 asked:
  1. `_EV` now names `Plus Dane Housing` and `El Paso`.
  2. `"Plus Dane Housing,"` and `"In El Paso,"` are now in `HONEST_LEADS`.
  3. `test_honest_lead_pre_existing_block` and its strict xfail are gone.
- `claimcheck.py` has not changed since Re-check 2.
- Targeted run, `/usr/bin/python3 -m pytest -o addopts="" -q -p no:randomly tests/test_tender_claimcheck_t500.py`: **70 passed, 0 failed** (5.6s).
- Mutation check, run independently: I monkeypatched `_CAP_RUN_CLAIMISH` so the acronym group matches case-insensitively again (`(?i:DPS|EL|...)`), using a script in the reviewer scratchpad. The worktree was left untouched. Result: **1 failed, 69 passed**. The failure is `test_honest_capitalised_lead_exports[In El Paso,]`, so the R1-1 fix is now guarded by a test.

### Remaining (non-blocking)
- R2-1 step 4: drop or re-scope follow-up T-501 on the board. Its premise was wrong.
- `At El Corte Ingles,` still blocks, as it does on main. F-A, F-B, F-C and F-D still stand. F-D: merge only after the coordinator's full suite is green.
