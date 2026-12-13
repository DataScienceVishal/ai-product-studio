# OTA commission and no-show dispute desk for small hotels and B&Bs

- slug: ota-commission-dispute-desk-small-hotels
- stage: G0
- market and segment: UK independent hotels, inns and B&Bs with 5 to 40 rooms that sell through Booking.com and Expedia and run a light PMS or none
- one-line pitch: Matches each month's OTA commission invoice and payout to the property's bookings, classifies every mismatch (no-show not charged, cancelled outside window, wrong commission) and drafts the dispute with the booking evidence.

## Problem and who has it
OTA invoices, payouts and bank lines arrive on different dates and formats. Small properties do the matching by hand at month end or never, so wrongly charged commission and uncollected no-show fees go unclaimed. The wedge hypothesis: the enterprise tools (Otelier, RobosizeME) and PMS-integrated reconciliation (eviivo, Cloudbeds) don't serve properties on a PMS without deep OTA integration, and none drafts the dispute.

## Evidence
| Source (URL) | Accessed | What it shows |
|---|---|---|
| https://invoicedataextraction.com/blog/hotel-ota-commission-reconciliation (search summary; the site sells extraction, so vendor view) | 2026-12-13 | Describes the month-end routine: download the invoice, check against bookings, dispute no-shows never charged, cancellations outside the window and overcharged commission |
| https://www.hospitalitynet.org/opinion/4132032/reclaim-68-hours-a-month-per-property-on-bookingcom-reservations-and-credit-card-reconciliation (fetched; vendor-authored by RobosizeME) | 2026-12-13 | Claims 8 hours a month per property on Booking.com reconciliation plus about USD 2,000 of labour and incorrect commission recovered; a 200-room hotel might spend 10 to 20 minutes a day; supports Opera Cloud, SevenRooms, Simphony and Adyen (enterprise stack) |
| https://eviivo.com/blog/smarter-payments-invoicing-4-invoicing-ota-reconciliation/ (fetched) | 2026-12-13 | eviivo, the UK PMS for small properties, says improper OTA reconciliation is "a leading cause of inaccuracies" and sells automatic matching of payments to expected amounts through OTA integrations; no figures |
| https://www.smartorder.ai/resources/blog/booking-com-payout-reconciliation/ (search summary) | 2026-12-13 | An AI vendor already writes on and sells Booking.com payout reconciliation |
| https://otelier.io/products/rec/ , https://www.cloudbeds.com/articles/hotel-accounting-software/ (search summaries) | 2026-12-13 | Otelier sells OTA commission reconciliation; Cloudbeds markets it as a feature |

Pain is vendor-sourced only. No hotelier forum or review evidence yet.

## Current alternatives and prices
| Alternative | Price | Gap |
|---|---|---|
| Finance staff time | RobosizeME's own estimate: 8 hours a month per property; hourly cost not sourced | Manual, month end |
| eviivo Suite | pricing page not read | Matches payments within its own PMS; no dispute drafting seen |
| Otelier Rec, Cloudbeds | not published | Mid-market and chain focus |
| RobosizeME automation | "book a call" | Enterprise PMS stack |
| Spreadsheet plus Booking.com extranet | 0 | Default for small hotels |

## Why AI is essential (and the moat)
Invoices and payouts come as PDFs and CSVs with varying layouts; classifying why a booking mismatches (currency, no-show, split stays, taxes) and drafting a dispute needs reasoning over messy inputs. But much of the matching is deterministic and AI document vendors already sell it, so AI is partly decorative. No moat beyond a dispute library per OTA.

## Rough build plan and Azure cost
CSV and PDF ingest, matcher, mismatch classifier, dispute drafts, month-end report. Demo with synthetic booking and invoice sets. About GBP 15 a month on Azure. Fully demoable in mock mode.

## Risks, and what would prove this wrong
- OTA extranets have no public commission-invoice API, so users must upload files; that is a manual step.
- Pain and Pay are vendor-claimed only; the 8-hour figure comes from a competitor.
- PMS and channel-manager vendors (eviivo, Cloudbeds, Otelier) can ship dispute drafting quickly.
- Kill test: 100 synthetic bookings with 12 seeded errors; must find at least 11 and classify at least 10 correctly with no false disputes above 3.

## Score (validator)
| Pain /20 | Pay /20 | AI /15 | Reach /10 | Build /15 | Competition /10 | Risk /10 | Total /100 |
|---|---|---|---|---|---|---|---|
| 6 | 4 | 5 | 7 | 11 | 2 | 8 | **43** |

Scout pre-score guess: Pain 7, Pay 6, AI 7, Reach 7, Build 11, Competition 3, Risk 7 = about 48. Ceiling about 55. Weakest of the three.

### Validator scoring (T-461, 2026-12-13, sources accessed 2026-12-13; "summary" = search-result summary)

| Criterion | Score | Held by contact | Reason |
|---|---|---|---|
| Pain /20 | 6 | 4 | Every source is a vendor (RobosizeME, invoicedataextraction, smartorder.ai, Phacet Labs, eviivo). The 8-hours-a-month figure comes from an enterprise-stack vendor about larger hotels. Only one anecdotal complaint of commission charged on an uncharged no-show (sikayetvar, summary). |
| Pay /20 | 4 | 3 | No price for the job for small properties; Otelier, RobosizeME and smartorder.ai are quote-only; eviivo bundles it. |
| AI /15 | 5 | 0 | Most mismatches are deterministic joins on reservation number and amount. Prevention is a checkbox: Booking.com removes commission on a no-show if the property marks it (and waives the fee) in the extranet within about 48 hours, and invoice changes must be made within 48 hours of check-out (summary, https://www.littlehotelier.com/blog/running-your-property/booking-com-receipt , https://helpcentre.littlehotelier.com/en/articles/9303299-report-a-booking-com-reservation-as-a-no-show-or-payment-invalid). The dispute letter is a short template. |
| Reach /10 | 7 | 2 | Small UK hotels and B&Bs are listed publicly and through tourism associations. |
| Build /15 | 11 | 0 | Simple ingest, matcher and drafts; demoable on synthetic data. No OTA invoice API, so upload only. |
| Competition /10 | 2 | 0 | The small-property PMS and channel managers already push no-shows to Booking.com from inside the PMS (Little Hotelier, NightsBridge, SiteMinder, SabeeApp, Hostaway, Guesty, summary), eviivo sells reconciliation and publishes a 2026 UK invoice and reconciliation guide (https://eviivo.com/wp-content/uploads/2026/01/Invoice-and-reconciliation-Guide-2026-UK.pdf), and AI vendors (smartorder.ai, Phacet Labs, invoicedataextraction) write about and sell the job. No wedge evidenced against the PMS the property already pays for. |
| Risk /10 | 8 | 0 | Guest names and booking data, moderate; no regulated area. |
| **Total** | **43** | **9** | |
| **Desk ceiling** | about 48 | | Pain +2, Pay +2, Competition +1 at most. Full contact-held points give 52. |

**Verdict: KILL (first attempt; desk ceiling about 48, below 70).**

Reason: the main loss is prevented upstream, not recovered downstream. Booking.com waives commission on a no-show the property marks in the extranet within about 48 hours, and the small-property PMS and channel managers (Little Hotelier, NightsBridge, SiteMinder, eviivo) already send those flags and match payouts. What is left is a deterministic month-end join with a template dispute, so AI is close to decorative. All pain evidence is vendor-authored, and there is no price for the job.

Lessons:
- Check whether the platform offers a prevention control (a no-show flag, a correction window) before scoring a recovery product; recovery is only worth selling when prevention is impossible.
- Pain evidence written by a vendor about enterprise hotels doesn't transfer to 5 to 40-room properties.

What would revive it: an independent hotelier survey or forum evidence of material commission overcharges after correct extranet use, a published price for recovery, and a segment whose PMS doesn't sync no-shows; plus a re-score of 70 or more.

## Gate log
- 2026-12-13 T-461 scout: written at G0. Not scored.
- 2026-12-13 T-461 validator: scored 43, KILL on first attempt (desk ceiling about 48). Move to `state/ideas/killed/`.
