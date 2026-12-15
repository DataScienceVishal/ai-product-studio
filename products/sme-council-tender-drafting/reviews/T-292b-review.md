# T-292b review: opinion cap distinct spans, short credential clause, slice-1 nits

Branch `p/sme-council-tender-drafting/T-292b` @ 87256593 against `main`. Reviewer: `reviewer` (opus).
Product diff: `app/backend/app/tender/claimcheck.py` (+9/-5), new `tests/test_tender_claimcheck_t292b.py`, `tests/test_tender_review.py`.

**Verdict: CHANGES**

## Summary

- **S1 (second cap pass counts distinct spans): correct, and never looser than the first pass.** Each newly exporting draft has at most
  `limit` opinion sentences. Every draft that goes over the cap still blocks. See probe table A.
- **S2 boundary tests:** they test the right things, and two of them fail on main as the build note claims.
- **`_CRED_CLAUSE`:** tighten-only (it adds one `or`). It closes the reported sentence, but the denylist leaks:
  - plurals and inflections of its own stems ("with accreditations", "and we are insurers"),
  - "DBS-checked" (`checked` is in OPINION_NEVER, which the comment says the regex mirrors),
  - common credential words ("authorised", "compliant", "chartered", "bonded", "indemnified", "verified", "screened"),
  - every look-alike or zero-width spelling of a listed word.

  This is a fail-closed export gate, and the task's stated claim is "an uncovered short clause with a credential/possession/insurance
  word blocks", so the fix is incomplete (finding 1).
- **Slice-1 nit 4 (cross-tenant coverage):** not actually addressed. The new test repeats an assertion that an existing test already
  makes (finding 3).

## Evidence

### Tests (run by reviewer, Postgres 16 already accepting on :5432)
- `python -m pytest -p no:cacheprovider -n 4 tests/test_tender_claimcheck_t292b.py tests/test_tender_review.py tests/test_tender_claimcheck_t310.py`: **53 passed**.
- `python -m pytest -p no:cacheprovider -n 6 tests/test_tender_claimcheck*.py tests/test_tender_review.py` (86 claimcheck files + review):
  **11678 passed, 59 skipped, 45 xfailed, 0 failed** (215 s, exit 0).
- **Fail-on-main check.** I ran the new test file against main's `claimcheck.py`, loaded as a scratch module (an untracked copy,
  removed afterwards, so the tree was left clean): **10 failed, 7 passed**.
  - Failing on main:
    - `..._listed_twice_plus_unlisted_at_limit_exports`
    - `..._repeated_occurrences_..._count_each_occurrence`
    - `test_short_uncovered_credential_clause_blocks` for insured, accredited, certified, fully insured, licensed, vetted and won an award
    - `test_the_probe_sentence_blocks`
  - On the branch: 17 passed. The build note's "10 failed on main" claim is verified.
  - `..._listed_twice_over_limit_blocks` and the `members`/`cover` params pass on main. They lock in behaviour; they do not test the fix.

### A. Cap probes (12 sentences means limit 3; 8 sentences means limit 2), main vs branch

| Case | Opinion sentences | main | branch |
|---|---|---|---|
| same span listed x2 + 2 unlisted | 3 | block | **export** (correct) |
| same span listed x2 + 3 unlisted | 4 | block | block |
| same span listed x3 + 2 unlisted | 3 | block | **export** (correct) |
| span in draft twice, listed x2, + 1 unlisted | 3 | block | **export** (correct) |
| span in draft twice, listed x2, + 2 unlisted | 4 | block | block |
| span in draft x3, listed x1 or x2, + 1 unlisted | 4 | block | block |
| 2 distinct listed + 1 unlisted | 3 | export | export |
| 2 distinct listed + 2 unlisted | 4 | block | block |
| "X." and "X" (period differs) listed + 2 unlisted | 3 | block | block (over-count, fail closed) |
| dup listing, one copy model-verdict supported (rule 5 demotes it) + 2 unlisted | 3 | block | **export** (correct) |
| dup listing, one copy kind factual + 2 unlisted | 3 | block | block |
| fact-free (T-293c) route dup x2 + 2 / + 3 unlisted | 3 / 4 | block / block | **export** / block |
| no supported claim, dup + 1 unlisted | 2 of 5 | block | block |
| 8 sentences: dup x2 + 1 unlisted / + 2 unlisted | 2 / 3 | block / block | **export** / block |

**Why S1 cannot be looser than the first pass:**
- `by_span[s]` is the number of occurrences of `s` in uncited sentences. It depends only on `(draft, span)`, so duplicate listings
  share one value, and the `{c.span ...}` set dedups them exactly as `n_exempt` does.
- Only rule-decided candidates can hold verdict `opinion` with `decided_by="rule"`. A model-set `opinion` gets the `.get(sp, 1)`
  default, and `blocking()` blocks it anyway.
- Rule-6 rows are `unchecked`/`unsupported` when `n_now` is computed.
- Spans that differ only in whitespace are stripped before `out`.
- Distinct spans that cover the same sentence over-count, which fails closed.

### B. `_CRED_CLAUSE` probes

Draft: `We hold ISO 9001 [E-1] <tail>.`, with a supported claim on `We hold ISO 9001 [E-1]` and E-1 = "Our company holds ISO 9001
certification for quality management." The same harness was run against main and the branch.

**Newly blocked (main export, branch block): 28 tails.**
- Credential and insurance words:
  - insured, we're insured, fully insured, INSURED, Insured
  - have insurance, ISO-certified
  - hold licences, hold licenses, hold certificates
  - won awards, registered, qualified
  - members, a member, approved contractors
  - INSURED + combining acute, a bare "Insured"
- Possession words: hold it, have held it.
- Already blocked on main via `_COMMIT_CLAUSE`: hold cover, fully covered, possess cover, hold Safecontractor, are SSIP.

**Still EXPORT on the branch (leaks):**

| Tail | Why |
|---|---|
| `with accreditations`, `with certifications`, `and qualifications`, `and we have approvals`, `and registration` | plural/noun forms missing (`accredit(?:ed\|ation)\b`, `certif(?:ied\|ication)\b`, ...) |
| `and we are insurers`, `and we have insurers` | `insur(...er)\b`: no plural |
| `and we are certificated`, `and we are accredit` | stems not covered |
| `and we are DBS-checked`, `and staff are checked` | `checked` is in OPINION_NEVER but not in `_CRED_CLAUSE` |
| `and we are authorised`, `compliant`, `chartered`, `bonded`, `indemnified`, `verified`, `endorsed`, `recognised`, `and staff are screened`, `vetting-cleared` | not in list |
| `and we own vans` | possession verbs (`own`, `have`, `carry`, `employ`, in OPINION_NEVER) not in list |
| `insurеd` (Cyrillic e), `іnsured`, fullwidth `ｉｎｓｕｒｅｄ`, `in­sured` (soft hyphen), `in​sured` (ZWSP) | regex runs on raw text only. `_CRED_CLAUSE.search(_fold_text(s))` matches all five (checked) |

**Honest tails still exporting (good):** proud, friendly, honest, local, care, experienced, reliable, a family firm, trusted, safe,
secure, uniformed, renewed yearly, `(certificate on file)`.

**Leading-run exemption:** `Insured, we hold ...`, `Fully Insured, ...`, `Licensed, ...`, `Insurance: ...`, `Also insured, ...` all block
on both main and the branch. The n == 0 capitalised-phrase skip does not consult `_CRED_CLAUSE`, but other rules catch these.

## Findings

1. **Medium-High (must fix): `_CRED_CLAUSE` is an incomplete denylist with no folding.** `claimcheck.py` ~4464 and ~4874.
   - **Why it matters:** the bug class is "a short uncovered clause asserts a credential". Natural tender English still exports:
     "We hold ISO 9001 [E-1] and our staff are DBS-checked.", "... [E-1] with accreditations.", "... [E-1] and we are fully
     authorised.", and look-alike or zero-width spellings of "insured".
   - **Accuracy of the comment and build note:** the code comment says the list "mirrors OPINION_NEVER's credential words". It does not:
     `checked`, `have/has/had`, `carry`, `employ` and `operate` are missing.
   - **Fix:**
     - (a) Match `_CRED_CLAUSE` on `_fold_text(raw)` as well as on `raw`, as T-361 does for figures.
     - (b) Complete the stems:
       - `accredit\w*`
       - `certif(?:ied|icated|ications?)` (keep `certificate` out if the t278 tail must stay)
       - `insur(?:ed|ances?|ers?)`, `licen[cs](?:ed|es?)`, `qualifi(?:ed|cations?)`, `approv(?:ed|als?)`
       - `regist(?:ered|rations?)`, `checked`
       - `authori[sz]ed`, `compliant`, `chartered`, `bonded`, `indemnified`, `verified`, `screened`, `endorsed`
       - possession `own(?:s|ed)?`
     - (c) Better, and fail-closed by construction: treat a short uncovered run as scaffolding only when every content word is in an
       allowlist (OPINION_VOCAB plus the existing scaffold words). This is how the opinion route already works.
     - Add the leak tails above as parametrized blocking cases, re-run the full suite, and record any honest tails that newly block.
2. **Low (accept or document): new honest-ish false blocks.**
   - `(held on file)`, `as held on file`, `which we hold`, `as approved`, `as audited` now block. Before, they exported.
   - This is inconsistent with the deliberate `(certificate on file)` exemption.
   - Fail-closed, so acceptable, but either exempt the `on file` tails consistently or note the choice in the comment.
3. **Low: slice-1 nit 4 not addressed; the new test overclaims.**
   - `test_coverage_is_tenant_scoped_and_other_tenants_get_404` (tests/test_tender_review.py ~123) checks that B gets a 404 on A's
     coverage. The existing `test_other_tenants_get_404_everywhere_and_nothing_is_signed` already asserts exactly that (line ~117).
   - The docstring says "B's own coverage holds none of A's rows or opinions", but the test never fetches B's own coverage.
   - The nit asked for a second tenant's draft and claims alongside A's, so that the batched `IN (...)` queries are shown to stay
     scoped: B creates its own pack, A's opinion claims exist, and B's coverage `opinions`/`claims` contain none of A's.
4. **Nit:** `import pytest` sits mid-file in `test_tender_claimcheck_t292b.py` (E402). Move it to the top.
5. **Nit:** `test_boundary_same_opinion_listed_twice_over_limit_blocks` passes on main. That is fine as a lock, but say so in its
   docstring (the same point as T-310 S2).

## Notes
- S1 and S2 are sound. Once findings 1 and 3 are fixed, a narrow re-review of the `_CRED_CLAUSE` probe table is enough.
- Slice-1 nit 2 (DISTINCT ON) was deliberately left out. Agreed.
