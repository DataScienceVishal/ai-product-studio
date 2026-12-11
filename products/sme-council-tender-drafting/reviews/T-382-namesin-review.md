# Review: T-382 names_in apostrophe prefix (commit e89bd253)

Reviewer gate. Scope: `git diff a99f164d e89bd253` on `p/sme-council-tender-drafting/T-382` (head 6ede40d2).
Files: `app/backend/app/tender/claimcheck.py` (1 line, `names_in` single-word regex), `app/backend/tests/test_tender_claimcheck_t382.py` (new, 6 cases), `app/tests/e2e/tender_flow.cjs` (2 assertions).

## Verdict: CHANGES

The fix does what it says for single-word names and closes two old false negatives. But it opens a new false negative in the
safety gate: a full name built from two different people in the evidence now passes, because `_CAPS_RUN` was not given the same
apostrophe prefix. This breaks the invariant that `names_missing` documents ("a run is never assembled from words found separately").

## Summary

- `names_in` now treats `O'Brien` / `O’Brien` / `D'Arcy` as one word, matching `match_tokens`, which already keeps `o'brien` whole and folds `’` to `'`.
- Honest claims with apostrophe surnames no longer get blocked ("Brien" missing).
- Invented apostrophe names are still flagged, and two cases that the base let through by mistake are now flagged.
- `_CAPS_RUN` (line 114, `\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)+`) still cannot cross `O'`, so "Sarah O'Brien" is never one run. It gets checked as two single words, "Sarah" and "O'Brien".

## Probe evidence (base a99f164d vs branch e89bd253; `names_in` -> `names_missing`)

| Claim | Evidence | Base | Branch |
|---|---|---|---|
| Our lead Sarah O'Brien runs it. | same | `['Brien']` (false block) | `[]` OK |
| ... Sarah O’Brien (curly) | straight `'` | `['Brien']` | `[]` OK |
| ... Sarah O'Brien (straight) | curly `’` | `['Brien']` | `[]` OK |
| Led by D'Arcy-Smith since 2020. | same | `['Arcy']` | `[]` OK |
| Zoë O’Brien–Núñez ... (e2e text) | same | flagged | `[]` OK (unit test) |
| Sarah O'Neill | evidence has Sarah O'Brien | `['Neill']` | `["O'Neill"]` OK |
| Sarah O'Brien | evidence has Sarah Brien | `[]` (old false negative) | `["O'Brien"]` fixed |
| Sarah Brien | evidence has Sarah O'Brien | `['Sarah Brien']` | `['Sarah Brien']` OK |
| Run by X'Smith. | Run by Smith. | `[]` (old false negative) | `["X'Smith"]` fixed |
| Run by Smith. | Run by X'Smith. | `['Smith']` | `['Smith']` OK |
| we said I'VE done it / I'LL | same, lower case | `['VE']` / `['LL']` (false block) | `[]` better |
| Then I'M sure WE'D DO IT, I'VE SEEN IT. | same | `['VE SEEN IT']` | `['VE SEEN IT']` same as base (all-caps run, not new) |
| ACME LTD WON'T FAIL | same | `['ACME LTD WON']` | same as base |
| **Our lead Sarah O'Brien runs it.** | **Sarah Jones and Tom O'Brien run it.** | `['Brien']` (blocked) | **`[]` PASSES: regression** |
| **Our lead Dr O'Brien runs it.** | **Dr Smith and Tom O'Brien.** | `['Brien']` | **`[]` PASSES** |
| Our lead Sarah Brien runs it. | Sarah Jones and Tom Brien run it. | `['Sarah Brien']` | `['Sarah Brien']` (the non-apostrophe control: correctly blocked) |
| Run by O'Brien's team. | same | `['Brien']` | `["O'Brien"]` still a false block (see S1) |
| We supply L'Oréal stores. | same | `[]` | `[]` (not extracted; accented letters are outside `[A-Za-z]`, already true on base) |

The security angle: the prefix can't be used to sneak a name past the check. `X'Smith` against `Smith` is now flagged, and so is the reverse.
The prefix lets one letter plus an apostrophe in, and `match_tokens` keeps the whole token, so the two sides must match exactly.

## Critical issues

### C1. A full name assembled from two people now passes (`claimcheck.py:114` `_CAPS_RUN`, together with line 425)
- **What:** the claim "Sarah O'Brien" against evidence that has "Sarah Jones" and "Tom O'Brien" returns `[]`. The equivalent "Sarah Brien" against "Sarah Jones ... Tom Brien" is correctly flagged as `['Sarah Brien']`.
- **Why it matters:** the claim check is the product's honesty gate. An invented person built from a real first name and a real surname in the same document is exactly the hallucination it must stop ("a run is never assembled from words found separately", `names_missing` docstring, line 2085). Before this commit the case was blocked, by accident, through the "Brien" split. After it, the case passes.
- **Fix:** give `_CAPS_RUN` the same optional prefix on each word, e.g. `\b(?:[A-Z]['’])?[A-Z][A-Za-z]+(?:\s+(?:[A-Z]['’])?[A-Z][A-Za-z]+)+`. Then "Sarah O'Brien" and "Dr O'Brien" become runs, matched whole against `hay`. Also check that the `_COMMON_FIRST` drop and `seen` still behave the same.
- **Tests to add:** in `test_tender_claimcheck_t382.py`:
  - "Sarah O'Brien" against "Sarah Jones and Tom O'Brien" must give `["Sarah O'Brien"]`.
  - The same with curly `’` on one side only.
  - "Sarah O'Brien" against "Sarah O'Brien" (with mixed apostrophes) must give `[]`.

## Suggestions

- **S1 (base behaviour, not caused by this commit):** possessives on the evidence side still block honest claims. "Run by O'Brien's team." checked against the same text flags `O'Brien`, and "Tesco's" fails the same way on base. `names_missing` strips `'s` only from the claim word, but the `have` set keeps the evidence token `o'brien's`. Worth a follow-up task: add each `have` token with `'s` removed as well.
- **S2:** `L'Oréal`-style names with non-ASCII letters are not extracted at all (pre-existing, because of `[A-Za-z]`). That fails open, but it is a known gap. Log it.
- **S3:** the `tender_flow.cjs` change ("Page or section", "section 1") is about the appendix column header, not names. It looks like it belongs to another task's output change. Fine to keep if the e2e passes, but say so in the commit message.
- **S4:** in the test file, `test_apostrophe_name_still_flagged_when_evidence_names_someone_else` is good. Add a case where the invented name is missing and the evidence has an unrelated apostrophe name (`O'Neill` against `O'Brien`).

## Tests

See the run note at the end (the backend tests need Postgres because of the autouse fixture in conftest; run against a throwaway local Postgres 16).

## Re-check 1 (commit d04fda75): PASS

**C1 is resolved.** `_CAPS_RUN` (line 114) now accepts the optional `[A-Z]['’]` prefix on each word, so "Sarah O'Brien" is checked as one run.

**Probes on d04fda75** (claim against evidence, result of `names_missing`):

| Claim | Evidence | Result |
|---|---|---|
| Sarah O'Brien | Sarah Jones and Tom O'Brien | `["Sarah O'Brien"]` (blocked) |
| Dr O'Brien | Dr Smith and Tom O'Brien | `["Dr O'Brien"]` |
| Supplier Mary D'Arcy | Mary Smith and Joe D'Arcy | blocked |
| O'Brien Smith | Tom O'Brien and Jane Smith | blocked |
| O'Brien Smith | same text | `[]` |
| straight `'` / curly `’`, mixed between claim and evidence | same name | `[]` |
| O'Neill | evidence names O'Brien | blocked |
| O'Brien | evidence has Brien | blocked |
| X'Smith | evidence has Smith | blocked |
| Smith | evidence has X'Smith | blocked |
| I'VE / I'LL / "I'VE SEEN IT" | same text | `[]` (fewer false blocks than base) |

- Through the export-path helpers: `_uncovered_invented` returns True for the two-people case and False for the honest case. `fact_triggers` now reports "Sarah O'Brien" and "D’Arcy Ltd" as triggers, which it did not before.

**Other `_CAPS_RUN` call sites only fail closed.**
- The new regex accepts everything the old one did, plus an optional prefix.
- Fuzz check: 200,000 random strings built from capitals, `'`, `’`, spaces, newlines and name pieces. In 0 cases did the old regex's matched characters fall outside the new one's, and in 0 cases did `.search` match under the old regex but not the new one.
- What that means for each call site:
  - `fact_triggers` (~2994): the same triggers or more.
  - Opinion rules (~4596, ~4685): `not _CAPS_RUN.search` refuses in the same cases or more.
  - `facts` (~4851): True in the same cases or more.
  - `_uncovered_invented` (~4021): when a trigger overlaps the missing text, the name check now runs on the whole name ("O'Brien Smith") instead of a fragment ("Brien Smith"). An invented run is still flagged (probes above). Only the honest apostrophe run stops being flagged, which is the point of the task.
- None of these changes makes an export easier to pass.

**Tests:** `tests/test_tender_claimcheck_t382.py` 10 passed, 0 failed, against local Postgres 16 (UTF8) at 127.0.0.1:5432. I did not run the full `test_tender_claimcheck*.py` suite myself; the coordinator's run covers it.

**Still open, not blocking:**
- S1: a possessive on the evidence side ("O'Brien's", "Tesco's") still blocks an honest claim. Same behaviour as on base.
- S2: names with accented letters (L'Oréal) are not extracted. Same as base; this fails open.
- S3: the e2e appendix-header change is outside this task's scope.
