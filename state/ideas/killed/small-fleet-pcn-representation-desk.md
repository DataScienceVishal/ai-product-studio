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
| 10 | 5 | 7 | 6 | 11 | 2 | 5 | **46** |

Scout pre-score guess: Pain 9, Pay 6, AI 10, Reach 6, Build 11, Competition 5, Risk 5 = about 52. Ceiling about 58.

### Validator scoring (T-461, 2026-12-13, sources accessed 2026-12-13; "summary" = search-result summary)

| Criterion | Score | Held by contact | Reason |
|---|---|---|---|
| Pain /20 | 10 | 4 | Volume is real and growing: 10,195,456 PCNs from London boroughs, LLCS and TfL in 2025/26, up 7% (Fleet News, summary, https://www.fleetnews.co.uk/news/pcn-rise-with-101-million-tickets-issued-in-a-year); BVRLA figures in the scout file; FleetCheck publicly calls the system too varied (GB News, summary). Contesting works when done: London parking appeals about 49% allowed in 2024-25 (10,496 of 21,246, my arithmetic from the ETA report summary, https://www.londontribunals.gov.uk/sites/default/files/Adjudicators%20Annual%20Report%202024%2025.docx). But only about 56,000 London appeals reached the tribunal in 2025-26 against 10.2 million PCNs (summary, RUCAT/London Tribunals), and there is no per-fleet cost or hours figure for small fleets. |
| Pay /20 | 5 | 4 | Only Alphabet's GBP 14.40 admin per fine, which is a fee for paying or transferring, not for contesting. Logistics UK and FORS charge an unpublished admin fee; OASIS FileSmart a flat licence (no price, summary, https://www.oasisgroup.com/wp-content/uploads/2025/11/104H_Managing-fleet-PCNs.pdf). No price for drafted representations anywhere. |
| AI /15 | 7 | 0 | Reading a PCN and picking a ground is exactly what free consumer AI tools already do; matching to job records is a deterministic join on time and registration. |
| Reach /10 | 6 | 2 | Small van fleets are many but diffuse; trade bodies (Logistics UK, FORS) sell their own PCN service, so they are competitors more than channels. |
| Build /15 | 11 | 0 | Simple stack, mock-mode demo with synthetic PCNs and public tribunal decisions. Council-by-council rules add upkeep. |
| Competition /10 | 2 | 0 | Free AI appeal drafters already exist: Which? appeal-letter tool, Parksy (reads the ticket, checks grounds, drafts, routes council vs private), Resolvo, PCN Appeal Assistant, Sevenoaks District Council's own AI phone assistant that writes the appeal, RBKC's "Chatbot Max" (summary, https://www.sevenoaks.gov.uk/news/article/402/ai_help_appealing_parking_fines , https://www.rbkc.gov.uk/parking-permissions/parking-fines-and-penalty-charge-notices-pcns/help-your-penalty-charge-notice-pcn/challenge-your-pcn-chatbot-max , https://www.producthunt.com/posts/pcn-appeal-assistant). Fleet side: Logistics UK PCN service does appeals, OASIS FileSmart covers the full PCN lifecycle, Chevin FleetWave tracks fines. The only wedge is "fleet size under 100", which is not evidenced as unserved (Logistics UK serves members of any size). |
| Risk /10 | 5 | 0 | Legal-advice adjacency (statutory grounds, tribunal route) is close to the off-limits line; driver identity and telematics location data per notice; councils' own AI assistants set the free baseline. |
| **Total** | **46** | **10** | |
| **Desk ceiling** | about 52 | | Pain +3 and Pay +3 at most from more desk sources. Full contact-held points give 56. |

**Verdict: KILL (first attempt; desk ceiling about 52, below 70).**

Reason: the drafting step is already free. Councils themselves (Sevenoaks, RBKC) and consumer tools (Which?, Parksy, Resolvo) read the notice and write the representation with AI, and the fleet side (Logistics UK appeals, OASIS FileSmart, FleetWave) already manages the lifecycle. The fleet's real loss comes from the leasing company paying or transferring before the fleet sees the notice, which is a process and contract problem, not an AI one. No one publishes a price for contesting, so Pay rests on a GBP 14.40 admin fee for not contesting. Legal-advice adjacency adds risk.

Lessons:
- When the public sector itself ships the AI (council appeal assistants), the consumer-grade version of the job is free and the business version needs a different wedge.
- Tribunal win rates look like pain but measure only the tiny share that is contested (about 56,000 of 10.2 million in London); they show nothing about whether fleets would pay to contest more.

What would revive it: a published per-PCN contesting fee or a fleet survey showing hours lost per vehicle, plus evidence that leasing companies would route notices to a third-party desk before paying (contract change), plus a re-score of 70 or more.

## Gate log
- 2026-12-13 T-461 scout: written at G0. Not scored.
- 2026-12-13 T-461 validator: scored 46, KILL on first attempt (desk ceiling about 52). Move to `state/ideas/killed/`.
