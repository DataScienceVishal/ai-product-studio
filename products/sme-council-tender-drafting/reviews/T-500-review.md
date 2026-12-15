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
