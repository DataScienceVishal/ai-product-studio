# PCN representation desk for small van and vehicle fleets

- slug: small-fleet-pcn-representation-desk
- stage: G0
- market and segment: UK businesses running 5 to 100 vans or cars (trades, couriers, caterers, small hire firms), below the 100+ vehicle size that FORS and Logistics UK PCN services target
- one-line pitch: Reads each penalty charge notice or parking charge, matches it to the vehicle's job records, decides pay, nominate driver or challenge, and drafts the representation with evidence inside the 28-day window.

## Problem and who has it
Fleets receive PCNs by post or via their leasing company. Leasing providers often pay the fine and re-bill it with an admin fee, so the fleet may have no time to appeal. A small fleet has no PCN team: an office manager forwards letters to drivers and pays. The wedge hypothesis: nobody drafts evidence-based representations for sub-100-vehicle fleets, because the large providers (Transfer 360, Logistics UK, FORS) work on liability transfer and volume.

## Evidence
| Source (URL) | Accessed | What it shows |
|---|---|---|
| https://www.fleetnews.co.uk/media/1/root/fleet-and-fines-part-one.pdf and https://www.fleetnews.co.uk/fleet-management/best-practice/how-to-navigate-the-penalty-charge-notice-nightmare (search summaries) | 2026-12-13 | Leasing and rental companies' processes frequently leave a fleet or driver no time to appeal because the provider pays and recharges |
| https://www.alphabet.com/en-gb//drivers/fleet-management-services/vehicle-fine-support (search summary) | 2026-12-13 | Alphabet charges GBP 14.40 incl. VAT when it pays a fine or transfers liability: a fixed per-PCN admin fee paid today |
| https://bvrla.co.uk/home/discover/news-and-analysis/rising-fines-mounting-paperwork-how-are-uk-fleets-coping (fetched) | 2026-12-13 | 14.4 million private parking charges in the year to March 2025, more than double 2019; 9.46 million London and TfL PCNs in 2024/25, up 13.5% in a year; digital handling cuts manual time 50% to 90% (provider-collected feedback) |
| https://www.fors-online.org.uk/cms/2023/09/navigating-the-urban-landscape-introducing-the-new-fors-penalty-charge-notice-management-service/ (fetched) | 2026-12-13 | FORS PCN service (an Affinity Partner) manages PCNs for operators; "most benefits" at 100+ vehicles; no fees published |
| https://logistics.org.uk/files/public/services/pcn-flyer.pdf (search summary) | 2026-12-13 | Logistics UK sells dispensations, appeals and bespoke appeals with an admin fee on a monthly invoice; amount not shown |

## Current alternatives and prices
| Alternative | Price | Gap |
|---|---|---|
| Leasing company fine service (Alphabet) | GBP 14.40 incl. VAT admin per action | Pays or transfers; does not contest |
| Logistics UK PCN service / FORS PCN service | admin fee, amount not published | Aimed at larger operators and members |
| Transfer 360 (digital liability transfer) | not published | Serves parking operators, councils, leasers; no representation drafting seen |
| Chevin FleetWave and similar fleet software | bundled | Tracks fines and deadlines (per search summary), does not argue the case |
| Free chatbot or consumer appeal tools | about 0 | Main substitute for the drafting step |

## Why AI is essential (and the moat)
Each PCN is a photo or scan with a contravention code, location, time and a council or operator rule set. Drafting a representation means reading the notice, the signage or bay rules, the job record (delivery note, telematics, loading evidence) and picking the right statutory ground. LLM plus retrieval over council and TPT guidance fits. The moat is thin: a fleet system or leasing company could add it. The wedge is only size and channel.

## Rough build plan and Azure cost
Email-in or upload of PCN, extraction, a job-record matcher (CSV from the fleet's system), representation drafts, deadline tracker, outcome log. Demo with synthetic PCNs and public TPT decisions. About GBP 20 a month on Azure. No telephony; fully demoable in mock mode.

## Risks, and what would prove this wrong
- Pay is not proven: no PCN-handling price except GBP 14.40, and the PCN value itself (GBP 60 to GBP 130 in London) was not verified from a primary page.
- Contesting success rates by ground are not yet sourced (TPT annual report is the next check).
- Close to legal advice on contested cases; scope must stay at "draft for the operator to send".
- Kill test: 40 synthetic PCNs plus 10 real public TPT decisions; the system must pick the correct action in 85% of cases and never invent a ground.

## Score (validator)
| Pain /20 | Pay /20 | AI /15 | Reach /10 | Build /15 | Competition /10 | Risk /10 | Total /100 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

Scout pre-score guess: Pain 9, Pay 6, AI 10, Reach 6, Build 11, Competition 5, Risk 5 = about 52. Ceiling about 58.

## Gate log
- 2026-12-13 T-461 scout: written at G0. Not scored.
