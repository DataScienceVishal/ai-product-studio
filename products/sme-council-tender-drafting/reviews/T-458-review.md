# Review: p/sme-council-tender-drafting/T-458 (head 98eabb59)

Reviewer, 2026-12-13. Diff `origin/main...98eabb59`: draft.py (+9/-4), scripted_ai.py (+16/-2), tender.tsx (3 lines), new test file, build note.

## Summary
Small, well-scoped follow-up to the T-452 review suggestions 1-2 plus a fake-AI fix. No behaviour change in production paths.

1. **`_confirmed_question_filters`** (draft.py ~519): returns exactly the four predicates previously inlined in both
   `confirmed_questions` and `count_undrafted` (tenant_id, pack_id, status=confirmed, kind=question). Tenant scoping is
   preserved; `count_undrafted` still adds `undrafted_clause(tenant_id)`. Pure refactor, verified by the t445 agreement tests.
2. **`key={id}`** on `PackPageView`, `ChecklistPageView`, `CoveragePageView` (tender.tsx 314, 525, 1360): forces a remount
   when the `?id=` changes, so stale per-pack state cannot leak across packs. Matches the existing DraftPageView pattern.
3. **scripted_ai.py `_claim_sentences` + figure strip**: only used by `ScriptedFakeAI._claimcheck` (tests, e2e, offline demo).
   `claimcheck.py` (real path) is untouched; no app module other than scripted_ai imports it. Uses `cite.LEAD`, the same
   rule the real path documents.

## Edge cases probed (ad hoc script against the branch)
| Draft | Result |
|---|---|
| `Turnover was 3.5 million. [E-1][E-2] Next.` | cites [1,2] attached to sentence 1, supported; `Next.` uncited, unsupported |
| `Turnover was 3.5. [E-1]` | decimal not split; `3.5.` stripped to `3.5`; supported |
| `[E-1] Lead first.` (cite leads the first sentence) | stays on that sentence (no previous one); correct |
| `A. [E-1] [E-2] B [E-1].` | multiple leading cites all re-attached to `A.` |
| `We employ 1,000, e.g. in Leeds [E-2].` | splits after `e.g.` (pre-existing `_sentences` behaviour, unchanged) |

## Tests (run by reviewer)
- Backend targeted (`/usr/bin/python3 -m pytest -n 3`, DB starter_test): t445, scripted_claimcheck_t458, claimcheck, claimcheck_t340,
  draft, ai, ai_gate, eval, l4, t199, t266, t312, extract, caps_t253: **730 passed, 1 skipped, 0 failed**.
  Demo seed / eval ledger / eval keys / retrieval eval / score attest: **77 passed**.
- Frontend: `npx tsc --noEmit` clean; `npx vitest run` **13 files, 449 passed**.
- E2E: `E2E_ONLY=tender_flagfirst bash scripts/e2e.sh` exit 0, `E2E PASS: tender flag-first review: remove, rewrite, re-check, sign-off`.
- Full backend suite not re-run by reviewer (builder reports 13741 passed / 0 failed); the change surface is covered by the targeted files.

## Critical issues
None.

## Suggestions (low)
1. Abbreviations (`e.g.`, `Ltd.`, `No.`) still split sentences in the fake (`_sentences`), so a cited sentence containing
   `e.g.` yields an uncited first half flagged unsupported. Fake-only and pre-existing; fix only if an e2e/demo text hits it.
2. `_claim_sentences` re-attaches a leading cite to the previous sentence even if that sentence already carried its own cite
   (`A [E-1]. [E-2] B.` gives A both ids). Same as the documented `cite.LEAD` rule, so acceptable; worth one test to pin it.
3. No vitest for the `key={id}` remounts (builder notes mocking cost). Acceptable for a 3-line change; a cheap test would
   render `PackPage` twice with different `?id=` and assert a fresh fetch.
4. Test file name `test_scripted_claimcheck_t458.py` imports private `_claimcheck`/`_claim_sentences`; fine for a fake, but
   prefer driving through `ScriptedFakeAI.complete()` if the internals are renamed later.

## Verdict
**PASS**
