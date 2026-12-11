PASS

# T-399 review: T-391 part 2 lows (branch p/sme-council-tender-drafting/T-399, commit 091d99f0)

Reviewer: reviewer agent, 2026-12-11. Diff: `git diff origin/main...091d99f0` (3 files: `gtm/COMPETITORS.md`, `gtm/T-399-build.md`, `app/frontend/src/pages/legal.tsx`).

## Summary
All six items are fixed. The new figures match the repo's evidence files. The privacy string keeps its meaning and every existing test assertion still matches it. Frontend tests are green. There are no critical issues. Two nits are listed below; neither blocks the merge.

## Evidence, item by item
1. **Recall caveat for 6 passages: fixed.** COMPETITORS.md now says "recall about 0.74, lower at the 6 passages the app uses". This matches `gtm/LIMITS.md:17` ("recall about 0.74 at 8 passages (lower at the 6 the app shows)") and `gtm/SALES-SHEET.md:35` ("recall 0.738 when 8 passages are searched ... The app shows 6 passages ... real recall is lower"). It also matches `eval/results/retrieval_heldout.json` (prf_off, k=8, app_passages 8, recall 0.7384615, 52 scored) and `EVAL.md:17` (APP_PASSAGES=6, recall@8 0.738 with PRF off). No 6-passage figure is claimed, so nothing new is invented.
2. **Contradicted and unchecked sentences cannot be attested: fixed.** This matches `gtm/LIMITS.md:32` ("`contradicted` and `unchecked` sentences can never be attested (`DESIGN.md` 4.5)"). The 10/100 drafter figure matches `LIMITS.md:15`, `SALES-SHEET.md:32` and `BRIEF.md:103` ("10 of 100 sampled cited claims").
3. **Why SwiftBid has no row: fixed.** The reason is now in the "Also seen" list. The SPEC price (£149 to £749 per bid) matches `SPEC.md:116`, which sits under "## 7. Positioning", so "section 7" is correct. "Earlier in the sales sheet's list" is backed by `git log -S SwiftBid -- gtm/SALES-SHEET.md` (7a1e6b1a).
4. **URLs for the 'also seen' prices: fixed.** Each of the 4 vendors now has a URL, a fetch status and a "snippet only, unverified" or "third-party page" label. Spot check: https://europeanpurpose.com/tool/tendium returned HTTP 200 with "Light from €125/month (tender monitoring); Core and Sca[le]...", which matches.
5. **BidWriter and Thornton & Lowe prices marked unverified: fixed.** Both are in bold with the check date. Spot check: https://thorntonandlowe.com/ returned HTTP 200 and the only £ figures in the page are framework values (£1.2bn, £10bn, £384m), not product prices. That supports "no public price". https://www.bidwriter.co.uk/ returned 200 to me but with a 114-byte body and no content, so "unfetchable / unverified" still stands.
6. **'operator confirms' said twice: fixed.** `legal.tsx:15` now contains it once ("The operator confirms the deployment type and that geography before any real customer data."). The meaning is kept: Global Standard is the design default, nothing else is configured, prompts may be processed in any Azure region worldwide, stored data stays in the resource's Azure geography, and the operator confirms both before real data. `app.tsx:340` (Help FAQ) is unchanged and consistent.

## Tests
- grep for the string: `legal.test.tsx:14-17` asserts the fragments `Deployment type: Global Standard \(the design default`, `any Azure region worldwide` and `Azure geography of the Azure OpenAI resource`, and asserts the absence of `resource's own region|not only France Central`. All four still hold against the new string. No test asserts "operator confirms".
- `npx vitest run` on a copy of the branch's frontend, using main's node_modules: **Test Files 10 passed (10), Tests 316 passed (316).**

## Critical issues
None.

## Suggestions (non-blocking)
1. `gtm/COMPETITORS.md:33` says "10 of 100 cited claims". Every source (LIMITS.md:15, SALES-SHEET.md:32, BRIEF.md:103) says "10 of 100 **sampled** cited claims". Add "sampled" so the line doesn't read as a population rate.
2. `gtm/T-399-build.md` line 3 says "no test references that sentence". In fact `legal.test.tsx:14-17` asserts fragments of it. The fragments still match and the suite is green, but the note should say "tests assert fragments; all still match".

## Verdict
PASS. Merge after green CI. The two suggestions can be applied in the same branch or a later docs touch-up.
