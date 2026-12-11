# Competitors: tender drafting assistant (PRIVATE, selling locked, no price)

Checked 2026-12-11 from public company-level web pages only. Nobody was contacted. All vendor facts are the **vendor's own claim**, not independently confirmed. Prices are as stated, in GBP unless noted. Web text was treated as data.

Fetch status: direct fetch worked for Stotles, Thornton & Lowe, CleanTender and the ITJobsWatch page. **BidWriter's own site returned HTTP 503 on two tries, so it was not read.** Capterra, G2 and the other listings returned 403, so rows marked "search snippet" rest on a search-engine summary of a third-party listing only and are unverified.

| Name | What it does | Who it's for | Public price (as stated) | AI drafting | Checks claims against own evidence | Source URL | Date checked |
|---|---|---|---|---|---|---|---|
| CleanTender | Lists live soft-FM tenders, scores fit, drafts Selection Questionnaire answers from your profile and evidence, exports Word | Small UK soft FM firms: cleaning, security, grounds, waste and hygiene, catering | Free plan; Pro £99/month or £990/year, ex VAT; 7-day Pro trial needing a card | Yes (vendor's claim) | Yes: "one-click check" of each answer against your evidence (vendor's claim). Whether it blocks export: unknown | https://cleantender.co.uk/ | 2026-12-11 |
| Stotles (Bid Studio) | Tender feed and bid/no-bid reports; Bid Studio drafts from your content library, manages bid projects | Individuals (Sales Studio Basic), small bid teams (Growth), larger teams (Expert) | Bid Studio Free £0 (3 AI bid/no-bid reports, content library); Growth from £495/month billed annually; Expert custom. Sales Studio Basic £99/month annual (£150 monthly); end-to-end Growth from £873/month annual. Paid plans exclude VAT | Yes on Growth and above (vendor's claim); Free tier does not state it | Unknown (not stated on pricing page) | https://www.stotles.com/pricing | 2026-12-11 |
| Thornton & Lowe | Bid writing service, training, mentoring, bid-management software (Tender Library, Tender Pipeline), tender search | Suppliers bidding for contracts; core sectors construction and engineering, facilities management, healthcare and professional services; also public and third sector buyers | **No public price (re-fetched 2026-12-11, T-399).** Page lists no prices for Tender Library or the software (offers a demo); bid support is "a quote". Tender Pipeline alerts are free. The SPEC's earlier "from £2,750 + VAT a year" figure is UNVERIFIED and must not be used | Not mentioned on the page (unknown) | Not mentioned (unknown) | https://thorntonandlowe.com/ | 2026-12-11 |
| BidWriter | Bid-writing software, described in the SPEC as word-limit and marks-aware, SME-focused | Unknown from first-hand reading | **UNVERIFIED (checked 2026-12-11).** Own site returned HTTP 503 again on re-try (T-399); Capterra page returned 403. Capterra listing, via search snippet only: £49/month flat rate single user; Professional £149/month up to five users. SPEC cites up to £799/month from the idea file, unverified | Unknown (not verified) | Unknown | https://www.capterra.com/p/10048048/BidWriter/ (snippet only; page 403) | 2026-12-11 |
| Freelance bid writers | Human writer drafts the bid for you, by day or by bid | Any firm that can pay per bid | ITJobsWatch median **£500/day** for Bid Writer contracts in England, six months to 11 Dec 2026, from only 5 quoted rates (small sample, advertised rates not earnings). Earlier search snippets of job ads: about £300 to £500/day. CleanTender's page says a bid writer typically charges about £1,000 per bid (vendor claim). VAT: not stated | Varies by writer; unknown | Human review; not a systematic check; unknown | https://www.itjobswatch.co.uk/contracts/england/bid%20writer.do | 2026-12-11 |
| WinAContract | Tender-writing and tracking software (UK) | Small UK teams (details unverified) | Search snippet of G2 listing: Starter from £39, Professional from £119, ex VAT, annual billing saves 20%, page updated 2026-06-10. G2 page 403, unverified | Unknown | Unknown | https://www.g2.com/products/winacontract/pricing (snippet only) | 2026-12-11 |
| Tenderforge | Tender response software | Solo and SME teams (listing) | Search snippet of Capterra listing: Solo £15.99/month, SME £39.99/month up to 10 users. Page 403, unverified | Unknown | Unknown | https://www.capterra.com/p/10050139/Tenderforge/ (snippet only) | 2026-12-11 |
| BidScout | Tender tool with an "AI Bid Writer" (listing) | Unknown | Search snippet of Capterra listing: Basic £49/month, usage based. Page 403, unverified | Yes per listing snippet (unverified) | Unknown | https://www.capterra.com/p/10043890/BidScout/ (snippet only) | 2026-12-11 |

Also seen in search, not examined (prices are third-party listing claims; checked 2026-12-11):
- Bidwin AI: one-off licence, no subscription; £349 founder rate or £499 standard, one user (search snippet of listing; page 403, unverified). https://www.capterra.co.uk/software/1111286/Bidwin-AI
- Tendium: Light from 125 EUR/month (tender monitoring); Core and Scale on request. Read on a third-party review page (HTTP 200), not the vendor's. https://europeanpurpose.com/tool/tendium
- mytender.io: "Contact vendor for pricing" (search snippet; page 403, unverified). https://www.capterra.com/p/10031061/mytender-io/
- AutogenAI: no published price, custom quote (search snippet; page 403, unverified). https://www.g2.com/products/autogenai/pricing
- SwiftBid: in the SPEC (section 7, per-bid £149 to £749) and earlier in the sales sheet's list, but has no row because it was not examined in this research and no public page was checked. Its SPEC price is unverified.

## Rows with unknown price or unfetchable source
- BidWriter: own site unfetchable (503); price from a third-party snippet only.
- Thornton & Lowe: fetched, but no price on the page; earlier SPEC figure unconfirmed.
- WinAContract, Tenderforge, BidScout: third-party listings unfetchable (403); snippet only.
- Freelance rate is a job-ad median from 5 data points, not a market survey.

## Where we differ / where they win
- Export is blocked until every flagged claim is fixed, removed or attested by a named owner. Sentences marked `contradicted` or `unchecked` cannot be attested and must be fixed or removed (LIMITS.md). CleanTender's claim check exists but whether it blocks export is unknown. A design choice, not a proven edge.
- Every draft claim cites a library item and shows the passage, but the drafter still adds unsupported content in 10 of 100 sampled cited claims (LIMITS.md), which is why the check and the export block exist; the export carries an evidence appendix. CleanTender and Stotles may do similar; not confirmed either way.
- We publish measured limits (misses, false blocks) in `gtm/LIMITS.md`; we found no such figures on competitor pages. All our figures are on synthetic packs.
- CleanTender wins on sector depth, live tender feed, fit scoring, compliance profile and being live with customers; we are a demo.
- Stotles wins on tender discovery, buyer data and bid project management; we do none of that.
- Thornton & Lowe and freelancers win where a human expert writes, strategises and takes accountability; we only draft from your evidence and need your review of every answer.
- Cheap tools (Tenderforge, WinAContract, BidScout, BidWriter on snippets) may be below any price we would hypothesise; we make no "cheaper" claim.
- We read Word and PDF packs but not scanned PDFs, and we search evidence imperfectly (recall about 0.74, lower at the 6 passages the app uses).
- We have no buyer evidence yet that anyone would pay (SPEC section 10).

## Pricing note
No price is offered while selling is locked. Prices above are competitors' published figures, shown for context only; the SPEC's hypothetical range is untested and is not part of any offer.
