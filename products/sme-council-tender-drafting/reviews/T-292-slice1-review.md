# Review: p/sme-council-tender-drafting/T-292 slice 1 (head 803ad493)

**Verdict: PASS**

## Summary
- `app/routes/tender.py` coverage route: the three queries per requirement (newest draft, opinion claims, per-verdict counts) are now three queries for the whole pack, over `IN (...)` id lists. The response shape is unchanged.
- `eval/t231_routes.py`: `opinion` is no longer counted as a flag in `rule_of` or in the counterfactual `cf_hit`.

## Evidence
- `pytest -q tests/test_tender_review.py` (Azure env unset, Postgres up): 22 passed, 0 failed.
- Tenant isolation is the same as before. The requirements query is still `scoped(Requirement, tenant)` plus `pack_id` and `status == "confirmed"`, and comes after `get_scoped(TenderPack)` (a 404 for another tenant). The draft query is `scoped(Draft, tenant)` with `requirement_id IN` (ids taken only from that scoped list). The opinion query is `scoped(_Claim, tenant)` with `draft_id IN`. The count query keeps the explicit `_Claim.tenant_id == me.tenant.id`. No query lost a tenant or pack predicate.
- Newest draft per requirement: the rows are ordered `(requirement_id, version desc)` and `setdefault` keeps the first row, so each requirement gets its highest version. Ties cannot happen because of `UniqueConstraint("requirement_id", "version", name="uq_drafts_requirement_version")` in `tender_models.py`.
- Empty pack: `if reqs:` and `if draft_ids:` guard against empty `IN ()` lists. With no drafts, `latest` stays empty and every row gets `claims = {}`, as before.
- Opinion order: before, opinions were ordered by requirement seq, then claim seq. Now the outer loop still walks the requirements in seq order, and each draft's list is ordered by `_Claim.seq`. The order is the same.
- Gate parity: `claimcheck.blocking()` (line 1957) is `any(c.verdict not in ("supported", "opinion"))`. The eval change applies exactly that set. The `hits` filter (line 58) already counted only `unsupported` and `contradicted`.
- The test pins the behaviour. On the old code, q1 = base+3 and q6 = base+18, so `q6 == q1` would fail. It checks newest-version-only (v1 is `supported`, v2 is `opinion`, and the expected counts are `{"opinion":1,"unsupported":1}`), the per-row `words` and `answered` fields, five opinion entries, and that row 0 is identical before and after.

## Critical issues
None.

## Suggestions (non-blocking)
1. `tests/test_tender_review.py`, the seq assertion: `... == [1] + [100+k ...] or len(six["rows"]) == 6` lets a wrong ordering pass whenever there are 6 rows. Drop the `or` clause so the row order is actually pinned.
2. `tender.py`, the draft query loads every version of every draft, with the full `text`, just to keep the newest. That is fine at current pack sizes. If drafts accumulate many versions, a `DISTINCT ON (requirement_id)` or a `max(version)` subquery would bound it.
3. `verdicts = counts.get(d.id, {})` hands the shared dict to the response. It is safe because nothing mutates it afterwards. Note this in case later code edits `row["claims"]` in place.
4. No cross-tenant case was added for the batched queries. Existing isolation tests cover the route, but a test that puts a second tenant's draft on the same `requirement_id` set would make the scoping explicit.
