# Tender drafting assistant: one page for the business owner

**DRAFT, internal, selling locked, no price.** Private portfolio demo, refreshed 2026-12-11. Not a validated product: the idea scored 60 at G1 and no buyer has been spoken to (SPEC.md section 0). Nothing here is an offer, a price or a commitment. Pricing is indicative only and not offered: none is set. Full limits: `gtm/LIMITS.md`.

## The job
You run a cleaning, security or grounds firm with no bid team. A council tender arrives, the deadline is two to four weeks away, and your contracts manager writes the bid on top of a day job. You want a first draft of every answer, in your words, inside the word limits, with a source for each claim, so you edit instead of starting from a blank page. (SPEC s1, s2)

## How it works
1. Upload the tender pack (Word or PDF).
2. It lists every question, word limit, marks and pass/fail item. You confirm or correct the list.
3. It searches your own evidence library (policies, case studies, accreditations).
4. It drafts each answer only from that evidence, with a citation, and is told to leave a NEEDS FIRM INPUT marker where you have none. It does not always do so.
5. A second pass checks every claim against its source.
6. A coverage table shows what is answered, within limit, and still open.
7. The account owner signs off and exports to Word, with an evidence appendix and a note that AI assisted and a named person reviewed. Export is blocked until every flagged sentence is fixed, deleted or attested by the owner with a source note. The tool never submits. (`app/BRIEF.md` sections 3 and 4.6; `DESIGN.md` 4.5)

## What the blind test showed (T-341, passed 2026-12-11)
- 30 made-up drafts, written blind, sealed and run once. 20 each had one invented sentence hidden inside; 10 were honest.
- 18 of 20 invented drafts were surfaced to a person: blocked, or needing the owner to attest. 0 of 10 honest drafts were blocked. Bars set beforehand: at least 14, and at most 3. Cost $0.0669. (`eval/t341/PREREG.md`; `eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267)
- "Surfaced" is not "stopped": the owner can attest an unsupported claim and export it (`DESIGN.md` 4.5).
- Small and easy: drafts of 5 to 8 sentences, synthetic firm. Not a rate, and 0 of 10 honest is not a promise (`gtm/LIMITS.md`).

## What it won't do
- Say a bid is "compliant", "will score well" or "legally sound".
- Read scanned, image-only PDFs.
- Log in to tender portals, find tenders, track frameworks, or build pricing sheets.
- Submit a bid. The firm stays responsible for every statement.

## Known limits (read this; full list in `gtm/LIMITS.md`)
- Misses 2 of 20 hidden invented sentences: a widened scope ("food waste rounds" where the evidence covers only recyclables) and an added "always" (`eval/t341/sealed_set.json`, D08 and D12).
- In the earlier full-draft run (L4), the check passed 8 of 11 added-purpose or added-scope sentences as supported. T-341 was a different, smaller set and does not erase that (`EVAL.md` amendment 2026-12-04 item 3).
- The drafter adds unsupported content in 10 of 100 sampled cited claims (bar 0), put the gap marker on 18 of 30 trap questions (bar 90%), and can skip parts of multi-part questions (`EVAL.md` Results L4).
- Safety net on planted wrong facts: 40 of 40 flagged to a person (flagged, not stopped: the owner can attest an unsupported claim).
- Honest sentences get blocked too. At L4, 34 of 45 drafts had at least one flagged sentence and the false-flag rate was 15 of 130 genuine claims (0.115). Expect to fix or attest about one sentence per answer, sometimes several. Earlier honest sets blocked 7 to 11 of about 15 drafts (`EVAL.md` amendment 2026-12-03). Several known edge cases are open (`gtm/LIMITS.md`).
- Search can miss the right evidence: recall 0.738 when 8 passages are searched, against a 0.8 target (`eval/results/retrieval_heldout.json`). The app shows 6 passages to the drafter, so real recall is lower.
- All figures come from synthetic tender packs and a fictional firm (Harrowmere Facilities Ltd), not real tenders.
- You must still read every answer before submitting. This is not zero risk.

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
| Price | indicative only, not offered; none set | published by the vendor (not repeated here) |

On paper we are at parity on extraction, drafting and claim check, and weaker on sector depth, fit scoring, compliance vault and maturity. We make no "cheaper" claim and have no proven edge. Other tools exist (BidWriter, Stotles, Thornton & Lowe, freelancers and more; full table with sources and dates in `gtm/COMPETITORS.md`, checked 2026-12-11). Today's alternatives are a blank Word file, a freelance bid writer, or a general chatbot with your old answers.

## Status and what we do not know
- Q-25 (open, default A after 12 hours) asks whether to prepare the private demo pack. Until answered, nothing is shown to anyone (`state/QUESTIONS.md` line 204).
- Not done: deployment to Azure, a real-tender test, pricing, real email, live payments (`EVAL.md` amendment 2026-12-04 item 6).
- Unknown: whether your firm bids often enough for this to matter, whether it works on real tenders, whether anyone would pay (SPEC s1, s10).

Sources: SPEC.md sections 0, 1, 2, 7, 10; EVAL.md Results L4 and amendments 2026-12-03, 2026-12-04; `gtm/LIMITS.md`; `app/BRIEF.md`; `eval/t341/` and `eval/results/t341/`; `state/DECISIONS.md` line 1267; `state/QUESTIONS.md` Q-25.
