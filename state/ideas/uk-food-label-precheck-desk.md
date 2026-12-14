# UK food label pre-check desk for small producers

- slug: uk-food-label-precheck-desk
- stage: G0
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
| Pain /20 | Pay /20 | AI /15 | Reach /10 | Build /15 | Competition /10 | Risk /10 | Total /100 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## Gate log
- 2026-12-14 (T-466 scout): G0 written. Weak survivor of four filters; not scored.
