# T-461 validator gate (2026-12-13)

Method: scored the three T-461 G0 files against `playbooks/pipeline.md`. Ran about 14 searches and 4 page fetches (CHAS blog, CHAS membership page, SafeContractor solutions, HASpod). Public sources only, nobody contacted, no prompt injection seen. Full tables, sources, lessons and revive conditions are in each idea file.

| Slug | Pain | Pay | AI | Reach | Build | Comp | Risk | Total | Held by contact | Desk ceiling | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ssip-accreditation-evidence-pack | 9 | 10 | 8 | 7 | 11 | 3 | 7 | **55** | 9 | about 60 | KILL (first attempt, ceiling < 70) |
| small-fleet-pcn-representation-desk | 10 | 5 | 7 | 6 | 11 | 2 | 5 | **46** | 10 | about 52 | KILL (first attempt, ceiling < 70) |
| ota-commission-dispute-desk-small-hotels | 6 | 4 | 5 | 7 | 11 | 2 | 8 | **43** | 9 | about 48 | KILL (first attempt, ceiling < 70) |

No red flags. None reaches the 63-69 proof-test band, so no benchmark is worth running.

## Key reasons

- **SSIP pack (55).** The incumbent check found no AI tool for SSIP, PAS 91 or CAS submissions. CHAS, Constructionline, SafeContractor, Acclaim/SMAS and Achilles show no AI features, and the nearest tools are generic AI bid writers (AutogenAI, EasyPQQ). But the scheme operators bundle the help with the membership the buyer must buy anyway:
  - CHAS Standard: 100+ templates, model policies, a 24/7 helpline and CHAS Assist (https://www.chas.co.uk/contractors/health-safety-assessment/).
  - SafeContractor: templates and an advice line. Alcumus's SafeWorkforce sells certification support and PQQ documents from GBP 126 a month (https://safecontractor.com/en-gb/solutions).
  - SSIP deem-to-satisfy removes most multi-scheme re-keying (https://ssip.org.uk/ssip-core-criteria/).
  - Paid help (Veritas GBP 295 to 1,200 one-off) buys a human competent person and implementation evidence, which the assessor checks and AI can't create.
- **PCN desk (46).** Free AI appeal drafting already exists: Which?, Parksy and Resolvo, plus Sevenoaks and RBKC councils' own AI assistants. Logistics UK, OASIS FileSmart and FleetWave cover fleets. The real loss is the lease company paying first. There is no contesting price, and the idea sits close to legal advice.
- **OTA dispute desk (43).** Booking.com waives no-show commission when the property marks the no-show in the extranet within about 48 hours, and small-property PMS (Little Hotelier, NightsBridge, SiteMinder, eviivo) already sync it. What's left is a deterministic join, and the pain evidence comes only from vendors.

## Scout correction

The scout's line "CHAS says it completes much of the initial application for the client at no charge" could not be re-found. CHAS's current page describes CHAS Assist (guided completion with templates), but its price isn't shown. The conclusion holds either way: the scheme sells or bundles the help.

## Housekeeping for the caller

- RANKING.md: the header now reads 58 scored (the header's own audited count was 55; the board note said 57, and no scored file accounts for the gap), 0 PASS, 36 killed, 21 ranked. Three kill entries and T-461 lessons have been added. The ranked table is unchanged.
- The three idea files still need moving to `state/ideas/killed/`. This validator has no shell, so it couldn't move them. They look newly written in this run, so use plain `mv` if they're untracked, otherwise `git mv`. RANKING.md already links to the `killed/` paths.
