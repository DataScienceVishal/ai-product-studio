# SSIP and principal-contractor accreditation pack builder for small subcontractors

- slug: ssip-accreditation-evidence-pack
- stage: G0
- market and segment: UK construction and building-services subcontractors with 2 to 50 staff that must hold an SSIP scheme (CHAS, SafeContractor, Constructionline, etc.) and answer each principal contractor's PQQ
- one-line pitch: Reads the firm's own policies, insurance, training and project records, maps them to the SSIP or Common Assessment Standard questions, drafts the missing policy text and evidence list, and re-uses the answers at each annual renewal and each client questionnaire.

## Problem and who has it
Small subcontractors lose work or time when an accreditation assessor or a principal contractor returns a questionnaire with gaps (missing policy, out-of-date evidence). They pay a scheme fee every year and often a consultant to prepare the file. The same facts are re-keyed into several schemes and client portals. The wedge hypothesis is a reusable "evidence graph" per firm, with renewals and client PQQs as the recurring use. Not yet verified: how often assessments fail, and how many firms use a paid consultant.

## Evidence
| Source (URL) | Accessed | What it shows |
|---|---|---|
| https://www.capitallaw.co.uk/safety-health-training-consultancy/ssip-accreditation-support/ (search summary) | 2026-12-13 | Consultants sell gap analysis of existing H&S documents, help building policies and evidence, and guided submission: the job is paid for today |
| https://www.trade2base.com/blog/chas-constructionline-guide (search summary, unverified) | 2026-12-13 | A trade blog puts a CHAS application at about GBP 479 for 5-15 employees and Constructionline Bronze from about GBP 280 a year |
| https://www.designingbuildings.co.uk/wiki/Pre_qualification_questionnaires_and_PAS_91 and https://www.local.gov.uk/sites/default/files/documents/pas-91-2010-construction--48e.pdf (search summaries) | 2026-12-13 | 2024 government guidance says PAS 91 is no longer actively supported and the Common Assessment Standard is preferred for public projects: a standards change that forces re-mapping of answers |
| https://www.vextrix.com/our-services/construction-accreditation-support-services/ , https://www.ccconsulting.uk.com/services/accreditations-support-service , https://smasltd.com/?p=133 (search results) | 2026-12-13 | At least four separate firms sell accreditation or PQQ support, all human-led; no AI-generated PQQ tool appeared in the search results |
| https://www.chas.co.uk/faq/ (search summary) | 2026-12-13 | CHAS says it completes much of the initial application for the client at no charge: a free substitute for the first-year job |

Pain signals so far are weak (consultants exist; no quantified failure or rework rate). Needs three firm-level signals (trade forums, Checkatrade or Trustpilot reviews of schemes) before G1.

## Current alternatives and prices
| Alternative | Price | Gap |
|---|---|---|
| CHAS application (trade blog, unverified) | about GBP 479 for 5-15 employees | Scheme fee, not help; CHAS also assists free |
| Constructionline Bronze | from about GBP 280 a year (blog) | Scheme fee |
| Consultants (Capital Law, Vextrix, CC Consulting, SMAS, Safety Accreditation Solutions) | quote-only; not found | Human, one-off; no reusable answer bank seen |
| Generic H&S document packs and RAMS generators (see killed/parked subcontractor-rams-drafting) | GBP 7 a RAMS (from RANKING) | Documents only, not assessor-style gap mapping |
| Free chatbot with the firm's documents pasted in | about 0 | Main substitute; no evidence trail or renewal memory |

## Why AI is essential (and the moat)
The input is a messy folder (PDF policies, insurance schedules, training certificates, photos of cards) and the output is a judgement: does this evidence satisfy question X of scheme Y, and what text is missing. That is document understanding plus mapping, not a lookup. The moat is weak: an annual-renewal memory and the firm's own evidence, plus mapping tables per scheme. Honest view: a scheme or H&S consultancy could add this in a quarter.

## Rough build plan and Azure cost
RAG over the firm's documents, a per-scheme question map (public scheme guidance only), a gap report and draft policy text, a renewal calendar. Demo on synthetic firm files. About GBP 15 to 30 a month on Azure (Container Apps, Blob, Postgres, small-model calls). No telephony. Fully demoable in mock mode.

## Risks, and what would prove this wrong
- The assessor is human and scheme rules may prohibit AI-written submissions; check each scheme's terms.
- CHAS free assistance and consultants may already satisfy buyers; Pay is one annual fee.
- Incumbent check is thin (one query). Next check: each scheme's own site for "AI", RFP tools (Loopio, Responsive) sold down-market, and Citation or Peninsula H&S portals.
- Kill test: 5 realistic synthetic firm folders; the mapper must find at least 90% of seeded gaps with no more than 1 false "pass" per folder.

## Score (validator)
| Pain /20 | Pay /20 | AI /15 | Reach /10 | Build /15 | Competition /10 | Risk /10 | Total /100 |
|---|---|---|---|---|---|---|---|
| 9 | 10 | 8 | 7 | 11 | 3 | 7 | **55** |

Scout pre-score guess (not a validator score): Pain 8, Pay 8, AI 10, Reach 6, Build 11, Competition 5, Risk 6 = about 54. Ceiling about 60.

### Validator scoring (T-461, 2026-12-13, all sources accessed 2026-12-13; "summary" = search-result summary, "fetched" = page read)

| Criterion | Score | Held by contact | Reason |
|---|---|---|---|
| Pain /20 | 9 | 4 | CHAS's own blog (fetched, https://www.chas.co.uk/blog/why-uk-contractors-struggle-with-common-assessment-standard-and-ssip-compliance/) names the pain: the commonest failure is not showing how policies are implemented, records go stale between renewals, lean teams, scattered records. Once For All's SSIP guide (summary, https://www.constructionline.co.uk/wp-content/uploads/2025/10/Once-For-All-Health-and-Safety-SSIP-Question-Set-October-2025.pdf) mentions a 30-day resubmission lock, so a failed submission costs a month. No failure or rework rate anywhere; every signal is from a scheme or consultant selling the fix. Annual job. |
| Pay /20 | 10 | 3 | The job is paid for: Veritas Consulting completes a CHAS application for GBP 295 to 1,200 for firms under 5 staff (summary, https://www.veritas-consulting.co.uk/Construction/CHAS-Registration-Applications-Service.html); SafeWorkforce (Alcumus, runs alongside SafeContractor) sells certification support, policy updates and PQQ tender documents from GBP 126 a month (fetched, https://safecontractor.com/en-gb/solutions); SafeContractor plans from GBP 419 a year. But the consultant fee is one-off and the subscription buys a human "competent person", which software can't replace. |
| AI /15 | 8 | 0 | Mapping a messy folder to question sets is real document judgement, but the assessor's main test is evidence of implementation (CHAS blog), which AI can't create. The question sets are public PDFs, so a free chatbot given the PDF and the firm's policy does most of the drafting. |
| Reach /10 | 7 | 2 | CHAS and Constructionline public directories, trade associations (NFRC, etc.), principal contractors' supply-chain lists. Buyers are numerous and findable; not tested. |
| Build /15 | 11 | 0 | RAG plus per-scheme question maps from public PDFs; about GBP 15-30 a month. Maintenance load: the CAS has had six updates (Build UK, Construction News 2 Nov 2026, summary) and Constructionline moved Gold members to CAS V5 in January 2026. |
| Competition /10 | 3 | 0 | No AI SSIP/CAS tool found (five searches, below). But the scheme operators bundle the help: CHAS Standard includes 100+ templates, model policies, step-by-step guides and a 24/7 H&S helpline, and CHAS Assist (an expert who guides you through, with templates, initial assessment within two working days) (fetched, https://www.chas.co.uk/contractors/health-safety-assessment/); SafeContractor gives guidance notes, templates and an advice line; SafeWorkforce at GBP 126 a month; HASpod gives a free CHAS guide and an unlimited H&S documents plan. SSIP deem-to-satisfy means one SSIP pass is recognised by the other SSIP schemes (summary, https://ssip.org.uk/ssip-core-criteria/), which removes most of the "re-key into several schemes" pain. The only wedge is "an AI version of what the scheme gives free with membership", which the scheme can add itself. No evidenced wedge: 0-3 band. |
| Risk /10 | 7 | 0 | Company documents, some named training certificates. Ethical trap: drafting H&S policy text a firm hasn't implemented helps it pass a safety check on paper; scope must be gap-finding, not paper-filling. |
| **Total** | **55** | **9** | |
| **Desk ceiling** | about 60 | | Pain +2 (forum/Trustpilot signals), Pay +2 (CHAS Assist price), Competition +1 at most. Full contact-held points would give 64, still under 70. |

**Incumbent check (requested, 2026-12-13).**
- CHAS: no AI feature on its membership page or 2026 blog; bundles templates, model policies, helpline and CHAS Assist (above). The scout's "CHAS completes much of the application free" claim was not re-found; CHAS Assist is the scheme's own assisted route (price not shown).
- Constructionline: no AI assistant found; SSIP via Once For All is included in all paid tiers; CAS V5 in profile for Gold/Platinum (summary, https://www.constructionline.co.uk/products-services/common-assessment-standard/). Says over 80% of UK suppliers get CAS accreditation through it.
- SafeContractor (Alcumus): no AI; templates, advice line, SafeWorkforce consultancy from GBP 126 a month (fetched).
- Acclaim / SMAS Worksafe, Achilles: no AI feature found in searches (searches returned nothing relevant; not verified on their own sites). SMAS also sells PQQ support (https://smasltd.com/?p=133).
- AI tools: none found for SSIP/PAS 91/CAS. Nearest: general AI bid writers (AutogenAI writes on PQQs, https://autogenai.com/blog/pqq-what-it-is-and-how-to-complete-it/; EasyPQQ), PQS (free supplier registration, G-Cloud, handles SSIP/PAS 91 checks), GenieAI H&S policy templates. A free chatbot with the public question set is the cheapest substitute.
- Verdict on the check: the empty AI result is real, but the gap sits inside a scheme membership the buyer must pay for anyway, and the scheme already supplies the help.

**Verdict: KILL (first attempt; desk ceiling about 60, below 70).**

Reason: the buyer must buy a scheme membership every year, and every scheme (CHAS, SafeContractor, Constructionline via Once For All) already bundles templates, model policies, a helpline and an assisted-completion service with it, while SSIP deem-to-satisfy removes most of the multi-scheme re-keying. The paid help that exists (GBP 295 to 1,200 one-off consultants, GBP 126 a month SafeWorkforce) is paid for a human competent person and implementation evidence, which software can't supply. The job is annual, the question sets are public PDFs a chatbot can read, and the scheme operator owns the assessor, the question set and the customer, so it can add AI in a quarter. Competition 3 and Pay 10 cap the idea near 60.

Lessons:
- In accreditation markets, the scheme operator is both the assessor and the main seller of help. Check what is bundled into the membership before counting consultants as Pay evidence.
- Mutual-recognition rules (SSIP deem-to-satisfy) can delete the "re-keyed into several schemes" pain. Read the scheme federation's rules first.
- "No AI tool found" is not a wedge when the incumbent controls the question set and the customer relationship.

What would revive it: evidence (from contact, so locked) that a large segment fails first submission repeatedly and does not use CHAS Assist or SafeWorkforce; or a principal-contractor-side buyer (supply-chain teams checking hundreds of subcontractor packs) with a published price for that check; plus a re-score of 70 or more.

## Gate log
- 2026-12-13 T-461 scout: written at G0. Incumbent search thin; not scored.
- 2026-12-13 T-461 validator: scored 55, KILL on first attempt (desk ceiling about 60). Move to `state/ideas/killed/`.
