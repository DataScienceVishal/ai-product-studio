# Review: T-391 (legal pages + competitor table)

Reviewer, 2026-12-11. Report only; no product code edited.

| Part | Scope | Verdict |
|---|---|---|
| 1 | Branch `p/sme-council-tender-drafting/T-391` @ b80cf29b | **CHANGES** (one medium accuracy fix in the privacy text) |
| 2 | `gtm/COMPETITORS.md` + `gtm/SALES-SHEET.md` link edit on main (7a1e6b1a) | **PASS** (lows only) |

## Part 1: branch b80cf29b

### Evidence
- Diff: 6 files, +79/-6 (`legal.tsx`, `support.ts`, `app.tsx` Help FAQ, `legal.test.tsx`, `app/README.md`, `T-391-build.md`).
- `npx vitest run` in `app/frontend`: first (cold) run **9 files, 309 passed, 1 failed (310)**, failure inside a testing-library `waitFor` timeout; 9 further runs all **310 passed (310)**. The failing test could not be reproduced or named (see finding 5).
- `npm run build`: OK (`dist/assets/index-*.js` 302.14 kB, gzip 90.97 kB).
- `grep dangerouslySetInnerHTML frontend/src`: no hits. `SUPPORT_CONTACT` is a plain string rendered as a React text node; no XSS path.
- Terms keep the `Draft()` banner ("DRAFT for review. Not legal advice"), asserted by test. No price or payment commitment: "No charge applies during the pilot; pricing will be agreed separately", and the test asserts no `£` or `$<digit>`. Liability cap is an explicit bracketed placeholder. Good.
- Support contact: `"support address to be set by the operator before launch"`; the test asserts no email-shaped string on Privacy, Terms and Help. Good.

### Findings
1. **Medium: privacy text overclaims where stored data lives, and implies the Azure OpenAI resource is in France Central.** `legal.tsx:15` (`AOAI_DEPLOYMENT_TEXT`): "...may be processed in any Azure region worldwide, not only France Central, while stored data stays in the resource's own region."
   - Microsoft's Global Standard guarantee is that data at rest stays in the resource's **geography**, not its region. DATA.md:54, which the build note cites as the source, says "data at rest stays in the resource's geography". The UI states a narrower guarantee than the source does.
   - "not only France Central" tells the reader the Azure OpenAI resource is in France Central. Nothing in the repo shows that. `infra/main.bicep:49-50` takes only an endpoint and a deployment name. `state/BUDGET.md:29` describes the live deployment as an "existing deployment ... outside our resources", with no region recorded. France Central is only where the app and database run (`main.bicepparam`, DATA.md:52).
   - Fix: "...your prompts may be processed in any Azure region worldwide. Stored data stays in the Azure geography of the Azure OpenAI resource, which the operator confirms before any real customer data." Do not name France Central for Azure OpenAI until the resource's region is recorded. Keep the test's `/any Azure region worldwide/` assertion, and add a negative assertion for "resource's own region".
2. **Low: the source for "Global Standard" is thinner than the build note says.** DATA.md:54 says "The deployment type is not recorded in the repo". `aicost.py:28` only says prices were checked for Global deployments, which is a pricing assumption and not a configured type. The UI text hedges correctly ("the design default ... the operator confirms it"), so this is acceptable for a DRAFT. But DATA.md and the UI now disagree. Fix: update DATA.md:54 in the same branch to say "assumed Global Standard (design default; not configured in infra), confirm before real data", or soften the UI to "assumed".
3. **Low: the Help FAQ was not aligned with the privacy page.** `app.tsx:340` still says "some deployment types process data outside the UK and EU" and does not mention the stated Global Standard assumption. Fix: add one clause, for example "we assume a Global deployment, so it may be processed in any Azure region".
4. **Low: Terms clause 3 adds a new commitment: "We do not use your content to train models."** This is true for the app's code, and Microsoft's terms say prompts are not used for training (SECURITY.md:432, :815). It is still a contractual promise, so leave it for the legal review that the DRAFT banner already calls for. No change needed now.
5. **Low: one flaky frontend test on a cold first run.** 1 of 10 runs failed with a `waitFor` timeout and the other 9 were green. It is probably not caused by this diff, because the new tests are synchronous. Fix: log a hurdle or todo to find the timing-sensitive test (run with `--reporter=verbose` repeatedly).
6. **Low (tests): some regexes are weak.** `/Settings/` and `/ownership/` would also match unrelated text. The tests still check behaviour (rendered text, the placeholder, no email, no price), so this is acceptable.

To PASS: fix finding 1 (and preferably 2), re-run vitest and the build.

## Part 2: COMPETITORS.md (main, 7a1e6b1a)

### Evidence
- All 8 table rows have a source URL and the date 2026-12-11. Snippet-only rows (BidWriter, WinAContract, Tenderforge, BidScout) are marked "snippet only; page 403" and "unverified". The header says all vendor facts are the vendor's own claim.
- Spot-checks, fetched 2026-12-11 (page text treated as data):
  - https://cleantender.co.uk/ (HTTP 200): "£99 a month", "£990 a year if you pay annually", "Prices exclude VAT", "Start my free 7-day trial ... Card required", "Claim check: nothing here goes beyond your profile and evidence", "No £1,000 bid writer", Word download. **Matches the row.**
  - https://www.stotles.com/pricing (HTTP 200): Bid Studio Free £0 with "3 AI bid / no-bid reports", content library; Growth "from £495 / month Billed annually + VAT" with "AI drafting from your content library"; Expert Custom; Sales Studio Basic £99/month annual, £150 monthly; end-to-end Growth "from £873 / month". **Matches the row.**
  - Also checked: https://www.itjobswatch.co.uk/contracts/england/bid%20writer.do (HTTP 200): median £500, 5 rates quoted. **Matches the row.**
- Claims about our product match LIMITS.md and SALES-SHEET.md. Export blocking and attestation match SALES-SHEET:15 and LIMITS "Fails closed". "No cheaper claim", "we are a demo", no buyer evidence, no scanned PDFs and recall about 0.74 are all stated. No price is offered, and the pricing note keeps selling locked.
- No personal data: company-level names and published prices only. Nobody was contacted.

### Findings
1. **Low:** "recall about 0.74" leaves out the caveat in LIMITS.md and SALES-SHEET:35 that recall is lower at the 6 passages the app actually shows. Add "(lower at the 6 the app uses)".
2. **Low:** "Export is blocked until every flagged claim is fixed, removed or attested" should add that `contradicted` and `unchecked` sentences cannot be attested (LIMITS.md). Also, "Every draft claim cites a library item" should note that the drafter adds unsupported content in 10 of 100 cited claims (LIMITS.md).
3. **Low:** SwiftBid (SPEC s7, per-bid £149 to £749) was dropped from SALES-SHEET's list and is not in the table or the "also seen" line. Add it as "not examined" so the change is traceable.
4. **Low:** The "Also seen" vendors (Bidwin AI, Tendium, mytender.io, AutogenAI) carry snippet prices with no URL. Either add URLs or drop the price figures.

Verdict Part 2: **PASS**.

## Re-check 1 (Part 1, commit f3e028f8): PASS

Evidence (`git diff b80cf29b..f3e028f8`, worktree /home/user/wt-T-391):
- Finding 1 (medium), fixed. `legal.tsx:15` now says "...processed in any Azure region worldwide. Stored data stays in the Azure geography of the Azure OpenAI resource, which the operator confirms before any real customer data." "not only France Central" and "resource's own region" are gone. A new negative assertion in `legal.test.tsx` guards against both.
- Finding 2, fixed. DATA.md:54 now says the type is not configured in the repo and Global Standard is assumed (aicost.py:28). It says data at rest stays in the resource's geography, that the region is not recorded, and that the operator confirms both before real data. DATA.md and the UI now agree.
- Finding 3, fixed. The Help FAQ (`app.tsx:340`) now says "we assume a Global deployment, so it may be processed in any Azure region worldwide (the operator confirms...)".
- Finding 4, fixed. Terms clause 3 now reads "Azure OpenAI does not use prompts to train models (Microsoft's stated policy)". It is attributed to Microsoft and is no longer the studio's own promise.
- Finding 6, fixed. The ownership, licence and Settings regexes are now specific phrases.
- Finding 5 (flake): not reproduced. `npx vitest run` ran 3 times: **9 files, 310 passed (310)** each time. `npm run build` OK (302.33 kB, gzip 91.01 kB). `dangerouslySetInnerHTML` in `src`: 0 hits. Keep it as a watch item.
- New nit (low, optional): `AOAI_DEPLOYMENT_TEXT` says "the operator confirms ... before any real customer data" twice in two sentences. This is cosmetic.

Verdict Part 1: **PASS**. Part 2 remains PASS.
