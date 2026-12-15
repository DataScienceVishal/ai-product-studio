# T-494b build: allowlist for short uncovered runs

Branch `p/sme-council-tender-drafting/T-494b`. Code commit `176cbb28` (this note is a later doc-only commit).

## Change
`_uncovered_clause` no longer decides short runs (< `_FRAG_MIN_WORDS` content words) with the `_CRED_CLAUSE`/`_POSSESS` denylist. New `_short_run_clause`
is an allowlist: every content word (not in `_STOP`, 2+ chars, casefolded, read on the raw text AND `_fold_text`) must be in `SCAFFOLD_ALLOW`
= `OPINION_VOCAB` + `SCAFFOLD_WORDS`, or the whole run is one `_SCAFFOLD_PHRASES` phrase. A number is allowed only right after a reference noun
(page, section, appendix, ...). "our staff" (the subject) is stripped before the check; bare `staff` is not allowed. A module-level check raises if
the allowlist holds an `OPINION_NEVER` word or a word that fully matches `_CRED_CLAUSE`. Long-run rule, `_COMMIT_CLAUSE`, `_VL_STRONG`, headings and the
leading all-capitalised phrase rule are unchanged. `_CRED_CLAUSE`/`_POSSESS` stay in the file (the assertion uses `_CRED_CLAUSE`) but no longer decide.

Scaffold words added (each only points at the draft or its attachments, or is a connective/vague opinion; none states credential, possession, list,
quantity, frequency, time or capability): set out below above shown show shows described detailed see seen attached attachment appendix appendices annex
annexe section(s) page(s) evidence document(s) here overleaf summarised/summarized following note noted example(s) table schedule figure paragraph refer
details detail information further more follows follow said stated outlined explained illustrated mentioned enclosed appended copy copies submission
tender bid response specification brief statement method elsewhere earlier later next previous preceding separately again namely etc requested required
agreed council pdf look say comment moment chat word view run local experienced trusted safe secure uniformed family firm reflects reflect matters matter
think thinks experience help helps support supports source explain explains policy policies expires expire valid renewal due.
The last two groups were needed so existing honest-tail tests keep passing (T-292b, T-278, T-252, T-301b). "policy" means a bare "and we have a policy"
exports (as on main).

## Probe (`eval/probes/T-494b/probe.py`, `compare.py`)
49,713 drafts: 3 claims x 6 shapes (`C [E-1] T.`, `C [E-1], T.`, `C [E-1]; T.`, `C [E-1] (T).`, `C [E-1] and T.`, `T, C [E-1].`) x tails.
Built as in `_iso` (supported ClaimItem + `apply_rules`). Honest set: 464 tails (7,755 drafts). Leak set: 2,331 tails (41,958 drafts), covering every
follow-up 3-5 form, re-check 2 leaks, prefix/hyphen/ZWSP/possession cross products, T-292b originals. Main = fresh worktree of `main`.

| | main | branch |
|---|---|---|
| leak drafts exported | 22,044 / 41,958 | 12 |
| distinct leak tails exported in any shape | 1,228 / 2,331 | 4 |
| honest drafts blocked | 4,029 / 7,755 | 4,947 |
| honest tails blocking in any shape | 245 / 464 | (+53 newly) |

Honest blocks on main are mostly tails of 3+ content words (the unchanged long-run rule). Of the 219 honest tails that export in every shape on main,
**53 newly block** (24%). Zero honest tail newly exports; zero leak regressions.

Leaks still exporting on branch (4 tails, all only in the `T, C [E-1].` prefix shape): `and we are BCorp`, `and we are a B Corp`, `and we have EL`,
`and we are on the DPS`. Cause: the unchanged leading all-capitalised proper-noun exemption (n == 0, every content word capitalised) swallows the
credential acronym. They also export on main. Not touched on instruction; a follow-up should refuse acronym words (BCorp, EL, DPS, ISO, CSCS, DBS, ...)
in that exemption.

### Every honest tail that newly blocks (53)
- `(certificate on file)`
- `across the borough`
- `and a plan is attached`
- `and the plan is attached`
- `as directed by the council`
- `as instructed`
- `as per the council's request`
- `as the council requires`
- `as the specification requires`
- `at Eastvale`
- `at council sites`
- `at the council offices`
- `at the depot`
- `at the pricing schedule`
- `at weekends`
- `by our supervisors`
- `by the site team`
- `daily`
- `during school hours`
- `during term time`
- `during the contract`
- `each day`
- `each month`
- `each term`
- `each week`
- `for the borough`
- `for the contract`
- `for the contract term`
- `for the whole contract`
- `in Eastvale`
- `in accordance with the brief`
- `in accordance with the specification`
- `in each school`
- `in line with the brief`
- `in line with the specification`
- `in term time`
- `in the Eastvale area`
- `in the borough`
- `in the council's buildings`
- `in the evenings`
- `in the pricing schedule`
- `monthly`
- `on council premises`
- `on site`
- `out of hours`
- `over the contract term`
- `throughout the borough`
- `throughout the contract`
- `to the council's requirements`
- `using our equipment`
- `weekly`
- `with a supervisor`
- `with our supervisors`

Why accepted (each word can carry a claim next to a supported citation): frequency (`daily`, `weekly`, `each week/day/month/term`), availability and
time scope (`at weekends`, `in the evenings`, `out of hours`, `during term time`), place/coverage scope (`in the borough`, `across the borough`, `on site`,
`in each school`, `at council sites`, `at the depot`), duration (`for the contract term`, `throughout the contract`), compliance (`in accordance with
the specification`, `in line with the brief`, `as the council requires`), own-staff/equipment delivery (`by our supervisors`, `using our equipment`),
and `certificate(s)`/`plan`. If the reviewer wants place or contract nouns allowed, that is a one-line change to `SCAFFOLD_WORDS`, with the trade-off
that "and we have a site/contract" then exports. Previously-honest forms in existing tests that now block (moved to accepted-block tests):
`(certificate on file)`, `; certificates are attached`, `(renewed annually)`, `All year round-up` heading, `Subcontracting: none`-style label lines
(`none` is OPINION_NEVER), and "and our certificates are attached".

## Tests
- New in `test_tender_claimcheck_t494.py`: must-block for follow-ups 3, 4, 5 and re-check 2 (x3 separators), must-export scaffolds, allowlist-purity test.
- The 3 strict xfails in `test_tender_claimcheck_t292b.py` (`in our own words`, `and we carry on`, `(checked annually)`) still fail, so they stay xfail:
  `own`, `carry`, `checked` are credential/OPINION_NEVER words.
- `test_tender_claimcheck_t318.py::test_no_claim_covered_the_facts_path_sees_hidden_facts` now only asserts an `unchecked` block (the short-run clause
  can fire first with a different reason). The S3 hidden-digit path is therefore less directly pinned; reviewer to judge.
- Targeted three files: 288 passed, 3 xfailed.
- FULL backend suite on commit `176cbb28`: **16256 passed, 73 skipped, 55 xfailed, 0 failed** (7m34s).
  Command: `cd app/backend && python -m pytest -o addopts="" -q -p no:randomly -n 8` in a venv from `requirements-dev.txt` + `pytest-xdist`, with local
  Postgres 16 started (`pg_ctlcluster 16 main start`, role/db `studio`/`starter_test`).

## R1 fixes (review findings 1-8; 9 is a follow-up task)
- 1: `run` removed from `SCAFFOLD_WORDS`; whole phrase `run by the council` added to `_SCAFFOLD_PHRASES`.
- 2: a short run holding `council` with we/our/us (or `trusted`/`experience`, or `council support`) is a clause. `which supports the council` still exports.
- 3: `valid expires expire renewal due` count as scaffolding only when the run holds a digit or a date directly follows it ("expires 31 March 2027": the date is dropped from the run, so `_DATE_AFTER` looks just after it).
- 4: `requires require request instructed directed accordance` added (not `line`).
- 5: comment and docstring reworded to be true. 7: new t318 sibling test pins the exact hidden-figures reason. 8: duplicate `outlined` removed.
- 6: 21 relationship/incumbency/validity tails added to the probe LEAK set and as must-block tests in the T-494 tests (x3 separators); `run runs line` added to the purity test; 6 new honest scaffold tests.
- Probe (T-494b, 50,091 drafts): leak exported **12 of 42,336** (was 12 of 41,958; the 12 are the 4 carried acronym tails, finding 9, and all 21 new leak tails block). Honest drafts blocked **4,836 of 7,755** (was 4,947). Newly blocked honest tails vs 176cbb28: none.
- FULL backend suite on commit `325e177d`: **16284 passed, 73 skipped, 55 xfailed, 0 failed** (7m26s), same command as above.
