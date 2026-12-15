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

## Re-check 1

Branch @ d54e9d2c (the fix commit on top of e27c84a0). Reviewer: `reviewer` (opus). Product code not edited.

**Verdict: CHANGES** (one must-fix: more credential words still leak in natural tender English; everything else is resolved)

### Status of the earlier findings

| # | Finding | Status |
|---|---|---|
| 1 | `_CRED_CLAUSE` incomplete, no folding | **Fixed as listed.** All 27 leak tails from section B now block (27/27). `_cred_clause()` matches raw and `_fold_text(raw)`. The comment is now accurate (it no longer claims to "mirror" OPINION_NEVER, and it says bare have/has/had are left out). New leaks in the same class remain: see R1. |
| 2 | `(held on file)` and similar false blocks | Documented in the comment as an accepted fail-closed cost. Accepted. |
| 3 | Cross-tenant coverage test | **Fixed.** `test_coverage_batched_queries_stay_tenant_scoped` seeds an opinion claim on A's draft, has B build its own pack, and asserts B's rows, opinions and claim counts hold none of A's data, and that A's own coverage does show it. That is what nit 4 asked for. |
| 4, 5 | Import position, docstring | Fixed. |

### Tests (reviewer, `-n 2` as asked; the lead is running the full suite separately)
- `python -m pytest -p no:cacheprovider -q -n 2 tests/test_tender_claimcheck*.py tests/test_tender_review.py`: **11722 passed, 59 skipped,
  45 xfailed, 0 failed, exit 0**. This is 44 more than the first review's 11678, which matches the 31 new leak params plus the 13 new honest params.
  The repo's pytest config suppresses the summary line, so I counted the result characters in the run log.

### B again: probe harness (main vs e27c84a0 vs d54e9d2c)
Same harness as before: the draft is `We hold ISO 9001 [E-1] <tail>.`, a supported claim covers the cited span, and E-1 = ISO 9001 certification.
I ran each tree's `claimcheck.py` from a scratch `git archive` or `main` copy, outside the repo, so the tree stays clean.
- The 27 earlier leak tails: **27/27 block** on the branch (all 27 exported on main and on e27c84a0).
- 165 new leak probes: 66 still export on the branch, 14 newly block compared with e27c84a0, and the rest already blocked through other rules
  (scheme names like CHAS/SafeContractor/Gas Safe, figures, "cover", "staff hold ...", `_COMMIT_CLAUSE`).
- 98 honest probes, deliberately weighted towards the new words own/operate/carry/checked/compliant: 84 exported on e27c84a0, **50** export
  on the branch, so **34 are new false blocks** (see R2).

#### R1 (must fix): credential claims that still export on the branch
These are natural tender sentences. Every one asserts a credential, inspection result, scheme membership or insurance with no citation:

| Tail (after `We hold ISO 9001 [E-1] `) | Missing word |
|---|---|
| `and we have public liability`, `with PL` | `liability`, `pl` (insurance named without insured/cover) |
| `and we have CSCS cards` (whereas `staff hold CSCS cards` blocks) | `cscs` (bare `have` is left out by design) |
| `and we are NICEIC` | `niceic` (other scheme names already block through the scheme/caps rules) |
| `and we are rated Good`, `and we are rated`, `and we are graded` | `rated`, `graded` (the T-293c comment already treats "rated" as a claim word) |
| `and we are inspected`, `and we were inspected`, `and we are assessed`, `and we are tested`, `and we passed audit`, `and we are passed` | `inspected`, `assessed`, `tested`, `passed` |
| `and we are cleared`, `and staff are SC-cleared` | `cleared`, `clearance` (`security cleared` blocks, `SC-cleared` does not) |
| `and we are prequalified` (whereas `pre-qualified` blocks) | `prequalifi\w*` |
| `and we are on the framework`, `and we are framework suppliers` | `framework` |
| `and we are listed`, `and we are enrolled`, `and we are permitted`, `and we are B Corp` | `listed`, `enrolled`, `permit\w*`, `corp` |
| `and we are underwritten`, `and we are warranted`, `and we are warrantied`, `and we are protected`, `and we are fully protected` | `underwritten`, `warrant\w*`, `protected` |

**The fix:** add the words above to `_CRED_CLAUSE`, and add these tails to `LEAKS` in `test_tender_claimcheck_t292b.py`. This is the second
round of a growing denylist, so I repeat finding 1(c): a short uncovered run should count as scaffolding only when every content word is in a
closed allowlist (OPINION_VOCAB, the scaffold words, and the honest adjectives already in `HONEST`). That is fail-closed by construction, and
it would also close the residual leaks below.

#### Residual leaks (not must-fix; record them in the comment if the denylist is kept)
- **Possession through bare `have`/`run`/`lease`** (consistent with the documented `have` exclusion): `and we have a fleet`, `a depot`,
  `premises`, `an office`, `a warehouse`, `and we have vans`, `and we run a fleet`, `and we lease vans`. These are uncited operational
  facts. Note that `and we operate a fleet` and `and we have 12 vans` do block.
- **Spelling-level evasions:** misspellings (`certifed`, `acredited`, `insurred`, `lisenced`, `liscensed`, `accrediated`), hyphen or space
  splits (`ins-ured`, `in-sured`, `insu-\nred`, `i n s u r e d`) and precomposed accents (`insuréd`). These are unlikely in model output and
  would need edit-distance or hyphen folding. Low.
- **Re-assertions of the cited credential** through a pronoun (`and we achieved it`, `obtained it`, `earned it`, `have it`, `possess it`):
  these refer back to the cited claim. Acceptable.

#### R2 (low, acceptable as fail-closed): new false blocks from own/operate/carry/checked/compliant/recognised
New blocks compared with e27c84a0 (34). Two kinds:
- **Arguably correct**, because they are uncited facts: `and we operate locally`, `in Kent`, `across the borough`, `here`,
  `and we are family-owned`, `locally owned`, `employee-owned`, `owned by us`, `operated by us`, `fully compliant`,
  `and we are compliant with it`, `and we are recognised locally`.
- **Genuinely honest scaffolding that now blocks:** `our own`, `on our own`, `as our own`, `in our own words`, `we own this`,
  `we own the outcome`, `and we own the process`, `which we own`, `and we carry on`, `and we carry this through`, `carried forward`,
  `and we carry our values`, `and we operate with care`, `as we operate`, `which we operate to`, `and we operate it/this/it daily`,
  `and checked`, `as checked`, `(checked annually)`, `and we are checked in`.

These cost an edit or a citation, not a wrong export, so they are acceptable. The most common one in real drafts will be `our own`
(`own` as an adjective). If it shows up in eval false-block rates, limit `own` to the verb form (`\bwe\s+own(?:s|ed)?\b`, or
`own(?:s|ed)\b`) and `carr(?:y|ies|ied)` to a following noun object. The `HONEST` test list holds none of these, so the cost is untested;
adding 2 or 3 of them as `xfail(strict=True)` would record the accepted cost.

### Must-fix before merge
1. R1: add the credential words listed above (or move to the allowlist from 1(c)), with the R1 tails as blocking params. Re-run the
   claimcheck files and record any new honest false blocks.

Once R1 is in, a narrow re-check of the R1 table is enough. S1, S2 and the tenant-scope test are approved.

## Re-check 2

Branch @ f91e88c3 (R1 words added to `_CRED_CLAUSE`, `LEAKS_R1` added as blocking tests, 3 accepted false blocks pinned as strict xfail).
Reviewer: `reviewer` (opus). Product code not edited. The allowlist redesign (finding 1(c)) is moved to a follow-up task, as the lead decided.

**Verdict: PASS** for this slice, on two conditions: the lead's full `-n 6` suite run comes back green, and the follow-up allowlist task
carries the residual leaks below as its test cases.

### Tests (`-n 1`, while the lead's full suite runs)
- `pytest -p no:cacheprovider -q -n 1 tests/test_tender_claimcheck_t292b.py tests/test_tender_claimcheck_t278.py`: all passed, plus 3 xfailed,
  0 failed. In the t292b file, `-rA` shows 87 results: 84 passed and 3 XFAIL (`in our own words`, `and we carry on`, `(checked annually)`),
  with no XPASS.

### Harness: main vs d54e9d2c vs f91e88c3 (same draft shape as section B)
- **R1 table: 27/27 block** on the branch. All 27 exported on main and on d54e9d2c.
- **50 extra probes in the same class:** 36 block and 14 still export. 20 of the blocks are new against d54e9d2c (for example `re-inspected`,
  `pre-assessed`, `passed inspection`, `on the Framework`, `B-Corp`, `Ofsted rated`, `SC cleared`, `NPPV-cleared`, `highly rated`,
  `PAT-tested`, `permit holders`, `listed suppliers`).
- **73 honest probes,** weighted towards the R1 words: 36 new false blocks against d54e9d2c.

#### Residual leaks (for the follow-up allowlist task, not this slice)
| Tail | Gap |
|---|---|
| `and we are reassessed`, `appraised`, `evaluated`, `benchmarked`, `scored`, `monitored`, `reviewed` | assessment words not in the list (`assessed` matches only on a word boundary) |
| `and we are BCorp`, `and we are a B Corporation` | `corp` matches only as a whole word |
| `and we have EL` | employers' liability abbreviation (`EL and PL` blocks through `pl`) |
| `and we are shortlisted`, `on the DPS`, `on the register`, `on the roster` | list/register words |

These are the same denylist long tail as before. f91e88c3 never exports anything d54e9d2c or main blocked, so merging makes main strictly
safer. Closing the class needs the allowlist, which the lead has scheduled.

#### New honest false blocks from the R1 words (36; fail-closed, so acceptable for this slice)
- **`listed`:** `as listed below`, `as listed`, `listed above`, `the listed items`
- **`passed`:** `passed to us`, `passed to the council`, `passed on`, `(as passed)`
- **`permit\w*`:** `as permitted`, `where permitted`, `where the weather permits`, `as time permits`
- **`framework`:** `under the framework`, `this framework`
- **`tested`:** `tried and tested`, `well tested`, `tested in practice`
- **`assessed`:** `as assessed`, `when assessed`, `self-assessed`
- **`cleared`:** `and we are cleared to start`, `once cleared`, `as cleared`
- **`protected`:** `and we are protected by it`, `the site is protected`
- **`warrant\w*`:** `warranted by the evidence`, `where warranted`, `as warranted`
- **`rated` / `graded`:** `and we are rated by clients`, `as rated`, `and we are graded on it`
- **Others:** `and we are enrolled to start`, `as inspected`, `inspected daily`, bare `corp`/`Corp`

These cost an edit or a citation, never a wrong export. They only bite in short uncovered tails, because longer runs already block
through `_FRAG_MIN_WORDS`. The likeliest ones in real drafts are `as listed below` / `listed above`, `where permitted` / `as time permits`,
and `tried and tested`.

Suggestions:
- Pin `as listed below` and `as time permits` as strict xfail next to the existing three, so the cost is recorded.
- Have the follow-up allowlist task treat `as listed`, `as permitted` and `where permitted` as scaffolding.
- Watch the eval false-block rate after merge.

`p.l.`, `plc` and `Ltd` still export, so `pl` does not over-match those.

### Merge conditions
1. The lead's full suite is green on f91e88c3.
2. The follow-up allowlist task is on the board, with the residual-leak table above as blocking cases and the honest list above as exporting
   cases.
