# T-487 scout summary (round 24, 2026-12-14)

Brief: test the one gap T-478 left open: an AI tool that drafts UK R&D tax relief technical narratives from a company's own engineering records (Jira/Linear, git, design docs), each sentence traceable to a record, driven by HMRC scrutiny of formulaic AI narratives and the Additional Information Form (AIF).

Method: 6 searches and 5 fetches, all public, accessed 2026-12-14. Nobody contacted, nothing signed up for, no prompt injection seen. Two vendor pages returned 403 again (WhisperClaims at wolterskluwer.com, AccountingWeb node 230372), so WhisperClaims and SmartClaim claims rest on T-478 and search summaries. Fiscal Nav: no results found. RANKING.md and BOARD.md not edited. No G0 idea file written.

## Verdict: DOES NOT SURVIVE (fails filters a and c, partly d)

### Evidence by vendor (claimed gap vs the vendor's own pages)

| Vendor | What its own page says | URL (accessed 2026-12-14) |
|---|---|---|
| Novel (UK, adviser R&D software) | "Novel Intelligence: Technical" drafts a narrative from a report, document or call transcript, with DSIT references and a hallucination check. Call Companion drafts projects with uncertainty, baseline and advance. Builds competent-professional profiles from a CV. Pre-fills and checks the AIF. "Every figure traced to source", full audit trail. No Jira/GitHub integration named. Prices on a separate page, tiered by users and organisations. Sold to advisers. | https://novelapp.co.uk/ (fetched) |
| innoscripta (UK launch Aug 2026) | Daily capture of project, hours and a short note. Names Git, Jira and test-bench logs, Teams, calendars, CAD, ERP and uploaded files as sources. AI assigns documents to project, employee and period. Says the closed week gives "dated evidence ready for an audit". It does not say it writes narratives, and it shows no sentence-level tracing. No price (demo or funding estimator only). Buyer: CFO, Head of Tax, CTO, founder, plus consulting partners. | https://www.innoscripta.com/en-gb (fetched); launch: https://www.consultancy.uk/news/45269/innoscripta-aims-to-expedite-uk-rd-tax-claims-with-technology (T-478 fetched) |
| Boast (US/Canada) | Direct Jira, GitHub, Azure DevOps, GitLab and Bitbucket connections pull project descriptions, technical challenges and time. Narrative outlines are written by its own team, with AI doing classification. US federal and state credits only. No UK mention. No price. | https://www.boast.ai/en-us/platform (fetched) |
| Neo.Tax (Thomson Reuters, US) | Connects payroll and project tools by API and says it can remove the need for time surveys and interviews. No narrative-from-Jira claim found. US only. | https://tax.thomsonreuters.com/en/corporation-solutions/c/neotax (search summary) |
| SmartClaim / WhisperClaims | Two-person start-up, AI partner of WhisperClaims (Wolters Kluwer, white-labelled to accountants). Narrative drafting and feedback on a submitted draft. Enquiry-response drafting on its roadmap. No price found. | https://www.accountingweb.co.uk/node/226636 (search summary; 403 in T-478) |
| Fiscal Nav | Nothing found. | n/a |

Answer to the key question: no UK-sold tool was verified to turn Jira or git records into a narrative with sentence-level citations. But the pieces are close, sold to the same buyers. Novel already has a hallucination check and "traced to source" on figures. innoscripta already ingests Git and Jira as evidence. Boast already does Jira-to-narrative in the US. None of these gaps would take an incumbent more than a quarter to close, and Novel and innoscripta are exactly the vendors whose messaging targets HMRC's AI-narrative scrutiny (the FF News piece is innoscripta's own press release: https://ffnews.com/news/ai-generated-r-d-tax-claims-could-put-accurate-ones-under-more-scrutiny-says-inn-31f5629b).

### Demand-side signals (real, but they favour evidence-first process, not a new drafter)
- HMRC manual and adviser commentary: build narratives from primary evidence (tickets, test results, design iterations); formulaic AI text is a risk flag. https://www.taxadvisermagazine.com/article/rd-relief-where-ai-changes-test (search summary); AIF required before the CT600 or the claim is not accepted: https://www.gov.uk/guidance/submit-detailed-information-before-you-claim-research-and-development-rd-tax-relief (search summary).
- Tribunal ruling forced HMRC to disclose whether automated systems are used on R&D claims; brought by Novel's co-founder (ACCA, https://www.accaglobal.com/uk/en/technical-activities/uk-tech/in-practice-ezine-archive/In-Practice-archive-2025/September/Landmark-ruling-goes-against-HMRC.html, search summary). Shows the leading adviser-software vendor is the one pushing this area.
- Price anchors (from T-478): Sleek 15% plus VAT, minimum GBP 1,495 (https://sleek.com/uk/?p=47411); Swanson Reed GBP 195-395 an hour (https://swansonreed.co.uk/our-fees). Software price points for Novel, innoscripta, SmartClaim are not public, so Pay evidence is only adviser fees, not a software price.

## The four filters
- (a) Near-duplicate / SME-reachable AI incumbent: FAIL. Novel, SmartClaim/WhisperClaims, innoscripta, TaxWorkz all sell AI narrative drafting; Novel claims source tracing. The residual "git/Jira, sentence-level citation" wedge is a feature, not a moat.
- (b) Platform or scheme owner bundles it: borderline PASS (HMRC gives no drafting tool), but adviser platforms (Novel, WhisperClaims) are the channel owner and bundle it.
- (c) Evidenced spend about GBP 100 a month or a per-item fee for this job: FAIL. Fees price adviser judgement and liability. No public software price. Claims fell 17% in 2024-25 (T-478, unverified here). One annual job per claimant, so no subscription. Advisers will not pay for a tool that replaces their writing fee, and a claimant firm will not buy a once-a-year tool when an adviser contingency fee covers it.
- (d) AI essential and buildable by two people: PARTIAL. Grounded RAG with citations is buildable, and AI is essential. But demo needs a company's real engineering records (public repos and synthetic Jira are demoable), and liability for the narrative stays with the adviser or claimant, which a two-person studio cannot absorb.

Desk ceiling estimate: about 45-50, below the 70 write threshold in playbooks/pipeline.md (line 53). Not written up.

## Lessons for the next scout
- The last untested gap in UK R&D is now tested: it is occupied or closable by Novel (adviser buyer), innoscripta (claimant buyer, Git/Jira capture) and SmartClaim/WhisperClaims. Do not scout UK R&D tax drafting again unless a vendor-published price shows a claimant-side subscription.
- Fetch vendor pages directly: novelapp.co.uk and innoscripta.com/en-gb fetched fine; wolterskluwer.com and accountingweb.co.uk return 403 to the fetch tool. Use search summaries for those and label them.
- Software prices in this niche are hidden (demo or sales-led). Without a public price, filter (c) cannot pass; check this first and stop early.
- A forcing function (HMRC AI scrutiny, AIF) drives vendor marketing before it drives new product gaps. Incumbents with a press-release programme respond fastest.
- Combined with T-478, UK finance-and-tax back-office desk scouting is exhausted. Buyer-side evidence (named advisers or claimants willing to pay) is the missing input, and the studio cannot contact anyone until selling unlocks.
