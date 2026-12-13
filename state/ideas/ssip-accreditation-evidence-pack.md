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
| | | | | | | | |

Scout pre-score guess (not a validator score): Pain 8, Pay 8, AI 10, Reach 6, Build 11, Competition 5, Risk 6 = about 54. Ceiling about 60.

## Gate log
- 2026-12-13 T-461 scout: written at G0. Incumbent search thin; not scored.
