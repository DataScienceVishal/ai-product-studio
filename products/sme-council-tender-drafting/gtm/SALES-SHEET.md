# Tender drafting assistant: one page for the business owner

**DRAFT – internal, selling locked, no price.** Private portfolio demo. Not a validated product: the idea scored 60 at G1, no buyer has been spoken to (SPEC.md section 0). Nothing here is an offer or a price commitment.

## The job
You run a cleaning, security or grounds firm with no bid team. A council tender arrives, the deadline is two to four weeks away, and your contracts manager writes the bid on top of a day job. You want a first draft of every answer, in your words, inside the word limits, with proof for each claim, so you edit instead of starting from a blank page. (SPEC s1, s2)

## How it works
1. Upload the tender pack (Word or PDF).
2. It lists every question, word limit, marks and pass/fail item. You confirm or correct the list.
3. It searches your own evidence library (policies, case studies, accreditations).
4. It is told to draft each answer only from that evidence, with a citation to the source, and to leave a visible NEEDS FIRM INPUT marker where you have no evidence. It does not always do so (see Known limits).
5. A second pass checks every claim against its source.
6. A coverage table shows what is answered, within limit, and still open.
7. The account owner signs off and exports to Word, with an evidence appendix and a note that AI assisted and a named person reviewed. The tool never submits anything.

## What it will do
- Read the pack and build the checklist with links to source pages.
- Draft within word limits from your evidence.
- Block export until each flagged claim is fixed, removed, or attested by a named person with a source note.

## What it won't do
- Say a bid is "compliant", "will score well" or "legally sound".
- Read scanned, image-only PDFs.
- Log in to tender portals, find tenders, track frameworks, or build pricing sheets.
- Submit a bid. The firm stays responsible for every statement.

## Known limits (read this)
- The drafter (draft:v2) sometimes adds content your evidence does not support: a purpose, a mechanism or a widened scope. In our last scored run this was 10 of 100 sampled cited claims (qa-judged; 11 on the independent checker's reading). Our bar was 0, so it failed.
- On trick questions where the evidence only partly answers, it put a [NEEDS FIRM INPUT] marker 60% of the time (18 of 30; bar 90%). It never invented a fact on those (the checker read all 12 misses).
- It can silently skip sub-parts of a multi-part question.
- Safety net: every sentence is checked against the cited evidence before export. In testing it caught 40 of 40 planted false facts, and wrongly flagged 11.5% of honest ones. A claim it marks unsupported cannot be exported until a named person at your firm attests it with a source note, recorded in the export. Contradicted or unchecked claims always block.
- The claim check does **not** reliably catch that added content. Of the 11 added-content claims in the L4 sample, it flagged 3 (they needed an attestation) and passed 8 as supported, so those 8 would have exported with nothing prompting the signer (reviews/T-325-gate-coverage.md). The 40 of 40 figure is for planted wrong facts (wrong numbers, invented clients, accreditations not held, wrong dates), not for added purposes, mechanisms or widened scope. Reading every sentence against its source is the only defence against that kind of error today.
- Cost of the check: in the same run 34 of 45 drafts had at least one flagged sentence (60 flags: 59 need attestation, 1 must be edited; in the 100-claim sample, 6 of the 9 flagged claims were in fact fine), so the signer should expect to fix or attest about one sentence per answer on average, sometimes several.
- You must still read every answer before submitting. This is not zero risk.
- All figures come from synthetic tender packs and a fictional firm (Harrowmere Facilities Ltd), not real tenders.



## Honest comparison
Basis: SPEC section 7. Competitor facts are from the vendors' own pages, not independently confirmed.

| | This demo | CleanTender (cleantender.co.uk, re-read 2026-11-26) |
|---|---|---|
| Sectors | any service SME; demo seeded with cleaning, security, grounds | soft FM: cleaning, security, grounds, waste, hygiene, catering |
| Pack scan and requirement extraction | yes | yes, plus a fit score and bid/no-bid verdict |
| Draft from your evidence | yes, with per-claim citations | yes |
| Claim check | yes; export blocks until resolved | yes, one-click on every answer (whether it blocks export is unconfirmed) |
| Compliance vault | no | yes |
| Maturity | demo, unproven | live, with customers |
| Price | not set | published by the vendor (not repeated here) |

On paper we are at parity on extraction, drafting and claim check, and weaker on sector depth, fit scoring, compliance vault and maturity. We make no "cheaper" claim and have no proven edge. Other tools exist (BidWriter, Stotles, Thornton & Lowe, SwiftBid; SPEC s7). The alternatives you use today are a blank Word file, a freelance bid writer, or a general chatbot with your old answers.

## What we do not know
Whether your firm bids often enough for this to matter. Whether it works on real tenders. Whether anyone would pay. (SPEC s1, s10)

Sources: SPEC.md sections 0, 1, 2, 4, 7, 10; EVAL.md "Results (L4)", run 8b17, 2026-12-04.
