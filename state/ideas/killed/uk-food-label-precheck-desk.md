# UK food label pre-check desk for small producers

- slug: uk-food-label-precheck-desk
- stage: KILLED (T-466 validator, 2026-12-14, first attempt, score 50, desk ceiling about 57)
- market and segment: UK small and micro food and drink manufacturers (about 12,130 manufacturers, 97% SMEs per FDF) launching or refreshing pack labels; also the small food-consultancies and co-packers who sell label checks
- one-line pitch: Reads a pack's artwork PDF plus the recipe and spec, checks it against UK FIC, allergen, QUID, claims and Windsor Framework rules with a clause-cited report, replacing a GBP 250-300 per-label human review for a fraction of the price.

Scout note (T-466): this is a weak survivor. It passes the four filters narrowly. The biggest doubt is Competition (a US-led AI label checker exists and may already cover UK rules). Pre-score guess 55-60, ceiling unknown. Validator should try to kill it on Competition first.

## Problem and who has it

Small food producers must get every pack label right (mandatory particulars, allergen emphasis, nutrition declaration, QUID, claims, net quantity, UK/NI marks). Many pay a certification body or consultancy per label. SALSA sells a label check at GBP 250 per label ex VAT, available to members and non-members, and needs recipe, raw material, allergen policy, nutrition data, claims and packaging specs. Campden BRI says a thorough review typically starts around GBP 300 and rises for complex products or claims. A producer with 10 to 30 SKUs and a yearly refresh therefore spends roughly GBP 2,500 to GBP 9,000 a year (estimate: 10 to 30 labels x GBP 250-300; the label count is an assumption, not sourced).

## Evidence
| Source (URL) | Accessed | What it shows |
|---|---|---|
| https://www.salsafood.co.uk/services/label-check (fetched) | 2026-12-14 | Label Check GBP 250 per label ex VAT, reviewed by labelling specialists; no AI or software mentioned; inputs needed are recipe, allergen policy, nutrition data, claims, packaging specs |
| https://www.campdenbri.co.uk/services/food-labelling-guidance.php (fetched) and search summary of Campden guidance | 2026-12-14 | Comprehensive review and specification-to-label verification sold by quotation (price not on the page); search summary said a thorough review typically starts around GBP 300 and rises with complexity; page does not mention AI |
| Campden BRI start-up page https://www.campdenbri.co.uk/services/startup-companies-info.php (search summary only, not fetched) | 2026-12-14 | Specialist food technologist consultation about GBP 150-200 per hour |
| https://www.foodmanufacture.co.uk/Article/2014/12/12/Labelling-law-errors-could-cost-100k-per-product-line (search result headline only, 2014) | 2026-12-14 | Headline claim that labelling-law errors can cost up to GBP 100k per product line; old and unverified, pain signal only |
| https://www.fdf.org.uk/fdf/business-insights-and-economics/facts-and-stats/ (search summary) | 2026-12-14 | 12,130 UK food and drink manufacturers, 97% SMEs; number has fallen two years running (Q4 2025 State of Industry report) |
| https://www.foodlabellingservices.co.uk/services/food-label-checking (search summary; fetch returned empty) | 2026-12-14 | A further UK specialist sells label checking covering allergens, nutrition format, date coding and claims; no price shown |
| https://govisually.com/pricing (fetched) | 2026-12-14 | Competitor: Lite USD 16 per user per month (1-5 users), Pro USD 33 per user per month (3 user minimum); CPG suite "20+ frameworks (FDA, EU, UK, Canada)" tailored price; no free plan |

Independent pain signals: (1) SALSA per-label price, (2) Campden BRI per-label price and consultancy rate, (3) FDF count of 12,130 mostly small manufacturers, (4) the 2014 trade-press cost-of-error headline. Signals 1 and 2 are both sellers' price lists, so independence is limited; no buyer-side complaint (forum, review) was found. This is a gap.

## Current alternatives and prices
| Alternative | Price | Gap |
|---|---|---|
| SALSA Label Check (human) | GBP 250 per label ex VAT | Slow, per label, no AI stated; the certification body is also the buyer's assessor |
| Campden BRI label review (human) | from about GBP 300 per label (search summary), by quotation | Same; sold for launches and refreshes |
| Food Labelling Services and other consultancies | no public price | Human |
| GoVisually AI label review | USD 16 to 33 per user per month; CPG suite tailored | Strongest competitor. Vendor says UK/FSA rules covered (food and beverage page, search summary) but its free check page names only FDA CFR 21 and its pricing page lists "UK" only inside the CPG suite. UK depth unverified |
| Verify CheckAI (GlobalVision) | no price, demo only | Enterprise ("thousands of SKUs", J&J); EU and FIC mentioned in an image caption; UK not confirmed |
| Trading Standards / Primary Authority and FSA guidance | free to GBP low | Advice from the council is free for some businesses; coverage and speed vary by council. Check before scoring Competition |
| Pasting the artwork into a general chatbot | about GBP 0 to 20 a month | The cheapest substitute; no audit trail or cited rule set |

## Why AI is essential (and the moat)

The job is reading artwork (vision plus layout: font size by x-height, emphasis of allergens in the ingredient list, front-of-pack versus back-of-pack consistency, claim wording) and judging it against a rule set. Deterministic parsing can't do the artwork read, and rule checks need an LLM with retrieval over FSA and GOV.UK guidance (Open Government Licence, so lawfully usable). The moat is thin: a UK-specific rule set with a regression test of labelled UK errors, retailer code-of-practice add-ons, and a signed-off audit trail a consultant can reuse. GoVisually or a certification body could add the UK rules in weeks. A wedge to test: UK and Northern Ireland labelling after the Windsor Framework, and retailer artwork-approval standards.

## Rough build plan and Azure cost

Demo from public and synthetic data: generate 30 to 50 synthetic UK pack labels (some with seeded errors: missing allergen emphasis, wrong QUID, claim not permitted) and score detection. FSA and GOV.UK guidance is the RAG corpus. Mock mode loses nothing: no paid telephony or WhatsApp. Stack: PDF/image to vision model, rules retrieval, structured report with clause cites; Azure Container Apps plus Blob; model cost per label likely a few pence (estimate, to measure). Total Azure under about GBP 20 a month at demo scale (estimate).

## Risks, and what would prove this wrong

- Competition: GoVisually's UK coverage may be real, and it costs USD 16 to 33 per user a month. Proof test: upload 10 synthetic UK labels with known errors to its free trial (no sign-up for paid service needed if the free check accepts it) and see if it flags UK-specific errors. If it catches most, kill.
- Pay: if buyers only need a label check a few times a year, GBP 250 per label is the anchor but a subscription must beat GoVisually's price. Consultancies as buyers (label review per client) might support GBP 50-150 a month (estimate, no evidence).
- Liability: output must be a first-pass check, never a compliance sign-off; avoid anything that reads as legal advice. Needs clear wording.
- Accuracy: artwork text extraction errors on tilted or curved packs (lesson from restaurant-margin-copilot photo kill). Benchmark on realistic PDFs, not photos.
- No buyer-side pain signal found; contact is locked.
- Free substitutes: SALSA bundles help for members; Trading Standards advice.

## Score (validator)

T-466 validator, 2026-12-14. About 13 searches and 8 page fetches, all public and company-level. Nobody was contacted and nothing was signed up for. No prompt injection was seen.

| Row | Score | Held by contact | Why |
|---|---|---|---|
| Pain /20 | 8 | 5 | Label errors are real and costly. FSA allergy-alert numbering ran to AA 85 in 2025 (inferred from the sequence, not a published total), and several alerts were for small producers (Flapjackery, Brookie Bakes, Spoon Cereals, The Bakewell Bakery). But there is still no buyer-side complaint. Many allergy alerts come from a wrong recipe, a supplier change or a wrong pack on the line, and an artwork check against the producer's own recipe can't see those. Label count per SME is still unsourced. Labels change at launches and refreshes, which is episodic. |
| Pay /20 | 9 | 4 | SALSA charges GBP 250 per label ex VAT (re-fetched and confirmed; human specialists, no AI). Campden BRI's page has **no price**: it sells by quotation (re-fetched), so the scout's "from about GBP 300" figure is unverified. Trading Standards sells pay-as-you-go advice at GBP 67 to 95 an hour (West Berks GBP 67, Telford GBP 75, Devon and Somerset GBP 95, Oxfordshire GBP 91.77 ex VAT, with Primary Authority at GBP 1,013 for 10 hours). Software anchors are low: Food Label Maker starts at USD 49 a month (Capterra). Per-label and per-hour spend is one-off. A first-pass tool doesn't replace the paid sign-off, because buyers pay SALSA and Trading Standards for assurance, and Primary Authority's assured advice protects against enforcement. That puts the tool beside the paid spend, not in place of it. |
| AI /15 | 8 | 0 | The artwork read (vision, layout, allergen emphasis, front-of-pack versus back-of-pack consistency) really does need AI. But the rules are public guidance that every rival uses, and four vendors already ship the same AI technique (see Competition). No proprietary data. |
| Reach /10 | 6 | 2 | FDF counts 12,130 UK manufacturers, 97% of them SMEs. SALSA has almost 2,000 approved members and sold more than 2,000 audits in 2025. There are trade shows and associations. But the natural channels (SALSA, Campden, Normec, consultancies) are also the sellers of the job. |
| Build /15 | 10 | 0 | A synthetic-label demo on the default stack is feasible at a few pence per label (estimate). The accuracy bar for allergens is high, though. Curved or tilted artwork and Windsor Framework marks add edge cases, and the restaurant and pEPR kills show extraction tests failing at 82 to 89%. A miss here is a safety incident. |
| Competition /10 | 3 | 0 | There is no evidenced wedge. (1) **Normec Foodcare AI Label Compliance Tool**: a European certification and lab group sells exactly this hybrid. You upload a label, the tool checks the presence, form and wording of mandatory statements against FIC (plus additives, flavourings, claims and country rules), and you can have Normec specialists validate the result. It comes as a licence with implementation and 10 free specialist validations. UK coverage and price are unverified (its page returned 403; search summary only). (2) **GoVisually**: its food page says the AI checks against "FDA, EU, UK and Canada rules", but its free checker names only FDA CFR 21, and the multi-market AI checks are only in the CPG suite, which has no published price. (3) **Verify CheckAI (GlobalVision, March 2026)**: an enterprise tool whose rulebooks include FIC. (4) **Food Label Maker UK**: from USD 49 a month it builds UK labels from the recipe, with automatic detection of the 14 allergens, emphasis and QUID, and AI compliance checks in Enterprise. That prevents the error at the source for the SMEs we would target. (5) Also present: FoodCompli (AI label validation, launched 2025), RegASK, SALSA, Campden BRI, Food Labelling Services, Trading Standards. The only candidate wedge is "SME price for an AI artwork check". It is unevidenced: the AI checkers' prices aren't published, so we can't show they price SMEs out, and Food Label Maker already serves SMEs at a low price. A UK-depth proof test against GoVisually would test only one of four rivals. |
| Risk /10 | 6 | 0 | No personal data. But a missed allergen can cause harm. The FSA Science Council says AI should only support decisions, with humans accountable. GoVisually and Normec both position their tools as first-pass checks with human validation, and GoVisually adds "not legal advice". An advisory-only tool can be sold, but the advisory framing is exactly what keeps buyers paying the human reviewer, which hurts Pay. |
| **Total** | **50** | 11 | |
| **Desk ceiling** | about 57 | | This assumes a UK-depth trial showing a measured gap against GoVisually and Normec (Competition up to about 6) and a sourced label-frequency figure (Pain +1). Pay and Pain stay capped by the one-off, assurance-driven spend until buyers can be contacted. Below 63, so no proof test. |

No red flag: not off-limits (product-information compliance, not medical or legal advice), no paid service, no scraping, and synthetic labels can show the core value.

### Verdict: KILL (first attempt; desk ceiling below 70)

The idea fails because the job is already sold in both forms, and the paid spend is for assurance that software can't give. Normec Foodcare already sells an AI FIC label checker with optional specialist validation, the same hybrid this idea proposes. GoVisually and Verify CheckAI claim UK, EU or FIC rulebooks. Food Label Maker UK builds compliant labels from the recipe (allergen emphasis, QUID) from USD 49 a month, which prevents the error before any artwork check. What producers pay GBP 250 per label to SALSA, or GBP 67 to 95 an hour to Trading Standards, for is a human sign-off and, under Primary Authority, assured advice that protects them from enforcement. An advisory AI pre-check doesn't remove that spend, so it can only be priced as a cheap add-on next to it. Label work is also episodic (launches and refreshes), which argues against a subscription, and the scout's Campden BRI price couldn't be verified (quotation only).

Evidence links (accessed 2026-12-14):
- SALSA Label Check, GBP 250 ex VAT, human: https://www.salsafood.co.uk/services/label-check
- Campden BRI, quotation only, no price on page: https://www.campdenbri.co.uk/services/food-labelling-guidance.php
- Normec Foodcare AI Label Compliance Tool (search summary; fetch returned 403): https://foodcare.normecgroup.com/digital-qa-qc-solutions/ai-label-compliance-tool
- GoVisually food page ("FDA, EU, UK and Canada rules"): https://govisually.com/industries/food-and-beverage ; pricing (multi-market AI only in the CPG suite): https://govisually.com/pricing ; free checker (FDA only): https://govisually.com/free-tools/compliance
- Verify CheckAI (FIC rulebook): https://www.globalvision.co/blog/verify-checkai-your-new-label-compliance-assistant
- Food Label Maker UK (allergen emphasis, QUID, AI compliance in Enterprise): https://foodlabelmaker.com/gb/ ; from USD 49 a month: https://www.capterra.com/p/10013353/Food-Label-Maker/pricing
- FoodCompli (AI label validation, Product Hunt 2025): https://www.producthunt.com/products/foodcompli
- Trading Standards hourly advice: https://www.westberks.gov.uk/article/40680/Trading-Standards-Advice-for-Businesses , https://www.telford.gov.uk/public-protection/business-advice-and-support/ , https://www.devonsomersettradingstandards.gov.uk/business/food-law-guidance/new-food-businesses , https://www.oxfordshire.gov.uk/node/2170
- FSA allergy alerts 2025 (e.g. AA 85): https://www.food.gov.uk/news-alerts/alert/fsa-aa-85-2025
- FSA Science Council on AI as decision support: https://www.gov.uk/government/publications/report-artificial-intelligence-applications/science-council-report-of-project-artificial-intelligence-applications-in-food-safety-and-authenticity
- SALSA almost 2,000 UK members: https://salsafood.co.uk/ireland

### Lessons
- Check the certification and testing groups' own software (Normec, SGS, Eurofins) as well as SaaS vendors. In compliance markets, the human-review incumbents are shipping "AI plus our specialist" hybrids.
- Check the upstream tool that prevents the error (recipe-to-label generators such as Food Label Maker and Nutritics) before pricing a downstream checker.
- When the paid spend buys assurance (a certification body's sign-off, Primary Authority assured advice), an advisory AI doesn't replace it. Score Pay as an add-on.
- Re-fetch the scout's price pages. Campden's "from GBP 300" was a search-summary figure; the page only gives quotations.

### What would revive it
All three would be needed:
1. A published price for Normec's tool, GoVisually's CPG suite or Verify CheckAI that shows UK SMEs priced out, plus a trial showing those tools (and Food Label Maker) miss UK-specific errors: allergen emphasis, UK/NI marks, QUID.
2. Buyer-side evidence that SMEs, or the consultancies doing per-label checks, would pay monthly for a pre-check. This needs contact, so it is locked.
3. A sourced figure for labels per SME per year that supports a subscription.

## Gate log
- 2026-12-14 (T-466 scout): G0 written. Weak survivor of four filters; not scored.
- 2026-12-14 (T-466 validator): scored 50 (Pain 8, Pay 9, AI 8, Reach 6, Build 10, Competition 3, Risk 6). KILL on the first attempt, because the desk ceiling (about 57) is below 70. Main reason: Normec Foodcare already sells an AI FIC label checker with specialist validation, Food Label Maker UK prevents the error from USD 49 a month, and the paid per-label spend buys assurance that advisory AI doesn't replace. Move the file to `state/ideas/killed/`.
