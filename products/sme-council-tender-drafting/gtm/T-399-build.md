# T-399 build note: fixes for T-391 review part 2 lows

Date 2026-12-11. Public pages only; nobody contacted; web text treated as data. Not committed or pushed by this agent; vitest not re-run (text-only change in legal.tsx, no test references that sentence).

## Items
1. Recall caveat: `gtm/COMPETITORS.md` now says "recall about 0.74, lower at the 6 passages the app uses".
2. Attestation: export-block line now says `contradicted` and `unchecked` sentences cannot be attested (LIMITS.md). The citation line now says the drafter adds unsupported content in 10 of 100 cited claims (LIMITS.md).
3. SwiftBid: added to the "Also seen" list as not examined, with the reason it has no row (SPEC s7 price £149 to £749, unverified).
4. "Also seen" source URLs added (see outcomes below). Prices labelled as third-party listing claims.
5. BidWriter: marked UNVERIFIED with date checked 2026-12-11 (own site 503 again; Capterra 403). Thornton & Lowe: re-fetched OK, still no public price; the SPEC "£2,750 + VAT" figure is marked UNVERIFIED, do not use.
6. Privacy text de-duplicated: `app/frontend/src/pages/legal.tsx:15` (`AOAI_DEPLOYMENT_TEXT`). "operator confirms" now appears once: "The operator confirms the deployment type and that geography before any real customer data." The asserted phrase "any Azure region worldwide" is kept. app.tsx:340 (Help FAQ) was left unchanged; it has one mention.

## URLs checked and outcomes
- https://www.bidwriter.co.uk/ : HTTP 503 (no price read).
- https://thorntonandlowe.com/ : 200; no prices for Tender Library or software, demo offered, bid support by quote, Tender Pipeline alerts free.
- https://www.capterra.com/p/10048048/BidWriter/ : 403.
- https://www.capterra.co.uk/software/1111286/Bidwin-AI : 403. Price (£349 founder / £499 standard, one-off) from search snippet only.
- https://europeanpurpose.com/tool/tendium : 200; "Light from €125/month (tender monitoring); Core and Scale ... on request". Third-party page.
- https://www.capterra.com/p/10031061/mytender-io/ : 403. "Contact vendor for pricing" from search snippet only.
- https://www.g2.com/products/autogenai/pricing : 403. "No pricing provided" from search snippet only.
