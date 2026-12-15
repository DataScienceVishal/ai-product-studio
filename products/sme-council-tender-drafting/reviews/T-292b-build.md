# T-292b build: opinion cap distinct spans, credential short-clause leak, slice-1 nits

Branch `p/sme-council-tender-drafting/T-292b`, code tree 4412d082 (build note commit follows it; no code change after).

## Changes
1. **T-310 S1** `app/backend/app/tender/claimcheck.py` apply_rules: `by_span` hoisted out of `if opinion_cands` (line 5175); the second cap pass now computes
   `n_now = sum(by_span.get(sp, 1) for sp in {c.span for c in out if c.verdict == "opinion"})` (about line 5366): one count per distinct span, using the same uncited-occurrence count as the first pass. Same definition as the first pass, so never looser. The per-index `opinion_occ` dict is removed.
2. **T-310 S2** tests in `app/backend/tests/test_tender_claimcheck_t292b.py`:
   - `test_boundary_same_opinion_listed_twice_plus_unlisted_at_limit_exports` (12 sentences, limit 3, exactly at the limit: exports)
   - `test_boundary_same_opinion_listed_twice_over_limit_blocks` (one over: blocks)
   - `test_boundary_repeated_occurrences_of_duplicate_listing_still_count_each_occurrence` (occurrences still count; 4 blocks, 3 exports)
3. **Credential leak** (`We hold ISO 9001 [E-1] and we are insured.`): reproduced on main through apply_rules + blocking() (exported; also "accredited", "certified", "fully insured"). Cause: `_uncovered_clause` needs >= 3 content words or a commitment word; "and we are insured" has 1. Fix: new `_CRED_CLAUSE` regex (claimcheck.py ~4462) used in the run test (~4874): any uncovered run holding a credential/possession/insurance word is a clause, so the sentence becomes a blocking `unchecked` claim. "certificate" is deliberately not in the list (existing honest tail "(certificate on file)", tests/test_tender_claimcheck_t278.py).
   Tests: `test_short_uncovered_credential_clause_blocks` (9 params), `test_the_probe_sentence_blocks`, honest twins `test_short_pure_opinion_clause_stays_exportable` (proud/friendly/honest export), `test_cited_claim_alone_still_exports`.
4. **Slice-1 nits** `tests/test_tender_review.py`: dropped `or len(rows)==6` (order already pinned by the query's `order_by(Requirement.seq)`, test passes); added `test_coverage_is_tenant_scoped_and_other_tenants_get_404` (tenant B gets 404 on A's coverage, body has no A ids). DISTINCT ON not done (risk/benefit: left as is).

## Fail-on-main evidence
New test file run with claimcheck.py reverted to main (git checkout HEAD~N of the file):
```
FAILED ...::test_boundary_same_opinion_listed_twice_plus_unlisted_at_limit_exports
FAILED ...::test_boundary_repeated_occurrences_of_duplicate_listing_still_count_each_occurrence
FAILED ...::test_short_uncovered_credential_clause_blocks[and we are insured|accredited|certified|and are fully insured|licensed|vetted|and we won an award]
FAILED ...::test_the_probe_sentence_blocks
```
(10 failed on main; all pass with the fix.)

## Full suite
Postgres 16 started locally (role studio/studio), `pip install -r requirements.txt -r requirements-dev.txt pytest-xdist`.
`cd app/backend && python -m pytest -q -p no:cacheprovider -n 4` on tree 4412d082: **15265 passed, 73 skipped, 52 xfailed, 0 failed**, exit 0. Nothing deselected, no RL_invariant. (First run found one failure, t278 "(certificate on file)", fixed by the narrowing above; the complete re-run is the one reported.) Not run with `-x`; xdist was used for time.
