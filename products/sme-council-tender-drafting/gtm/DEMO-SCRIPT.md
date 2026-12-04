# Demo script: five minutes, core flow (PRIVATE portfolio demo)

Status: DRAFT, internal. Selling is locked. This is a private portfolio demo (SPEC.md section 0: idea scored 60, built under Q-18 C). No price is shown or spoken (SPEC section 8). Nothing here contacts anyone.

Show condition (T-325, EVAL.md amendment 2026-12-04): A6c still fails and the claim check does not stop added content (3 of 11 flagged, 8 exported silently; reviews/T-325-gate-coverage.md). Under the SPEC section 6 rule the demo is not shown until Vishal answers Q-23. If shown, the Known-limits beat is mandatory and must be read as written.

Seed data: Harrowmere Facilities Ltd (fictional), 102 staff, three fictional council clients. Packs: S04 (cleaning, halls and toilets), S08 (security, trust CCTV and keyholding), S12 (grounds, Hallowby town). Source: `demo-data/SOURCES.md` (D1, D2). Use S04 for the live walk-through. S08 and S12 are already loaded, to show it is not one hand-picked file.

Before you start: sign in as the account owner (attestation and sign-off are owner-only, DESIGN.md 4.5). Have the S04 pack already extracted and drafted from the recorded run, so no wait on screen. The live model is slow (tens of seconds per call, DESIGN.md 4.6). Say so if a spinner shows.

## Timed beats

| Time | Step (SPEC s2) | Click | Say |
|---|---|---|---|
| 0:00 to 0:30 | Opening | Your packs page | "This is a tender assistant for a service firm with no bid team. Two things first. Harrowmere Facilities is a fictional company. And the three tender packs you will see are synthetic: we wrote them, in the style of small council tenders, with made-up councils. Real tender sites refused our downloads, so we did not use real documents. This is a private demo and nothing has been sold or tested with a buyer." |
| 0:30 to 1:00 | 1 Upload | Open S04, Tender documents card | "The job: a first draft of every answer, in the firm's own words, within the word limit, with a source for each claim. The firm uploads the tender pack as Word or PDF. Here is the cleaning pack. Two more, security and grounds, are loaded." |
| 1:00 to 1:40 | 2 Checklist | Find the requirements, then the Questions card, Confirm the checklist | "It reads the pack and lists every question with its word limit, marks and the pass/fail items. You confirm or correct the list. It is a person's list, not the tool's. Limits and weights were checked against a hand-made key on studio-written packs, which is weaker evidence than real tenders." |
| 1:40 to 2:10 | 3 Evidence | Evidence library page, In your library card | "This is the firm's own library: policies, case studies, accreditation list, social value. Every passage has an ID like E-12. If nothing relevant is found for a question, it says so." |
| 2:10 to 3:00 | 4 Draft (the lean-in moment, part 1) | Pick one question, Draft page, Source passages card beside the answer | "The drafter is told to write each answer only from retrieved passages. Click any [E-n] and the source passage sits next to it. Where the firm has no evidence, it is told to leave a visible marker, NEEDS FIRM INPUT, rather than make something up. It does not always manage either; I will come to that in a minute." |
| 3:00 to 3:50 | 5 Claim check (the lean-in moment, part 2) | Check the claims, then the Claims card, then Coverage page, card "Sentences the check could not support" | "A separate pass splits every answer into claims and checks each against the cited evidence. Here is one it could not support: [read the sentence on screen]. Export is blocked. The firm can fix or delete it. Or the account owner can attest it: type where the fact comes from, for example 'Payroll export Nov 2026', and click Attest this sentence. The screen warns that attesting says you know it is true, and your name and note go into the exported Word file. A claim marked contradicted, or not checked, cannot be attested at all." |
| 3:50 to 4:20 | Known limits (spoken, about 30 s) | Stay on the Coverage page | Read the disclosure below, as written. |
| 4:20 to 5:00 | 6 Coverage and 7 Export | Coverage "What is answered", Sign-off card, Sign off this pack, Export Word document | "The coverage table is a checklist, not a statement that the bid is compliant. The owner signs off, and the sign-off says the firm is responsible for every statement. The Word file has the answers in question order, citations, an evidence appendix and a header saying it was drafted with AI assistance and reviewed by a named person. The tool never submits. A person reads every answer first." |

If the live blocked claim is not on screen, use the recorded S04 run and pick a sentence from the "Sentences the check could not support" card. Do not stage a claim that was not flagged.

## Spoken disclosure (about 30 seconds, read plainly)

"Before I finish, what it gets wrong. The drafter sometimes adds content the firm's evidence does not support: a purpose, a mechanism, or a wider scope. In our last scored run, 10 of 100 sampled cited claims did that. Our bar was zero, so it failed. On trick questions where the evidence only partly answers, it put a NEEDS FIRM INPUT marker 60% of the time, 18 of 30, against a bar of 90%. It never invented a fact on those, but it missed the marker. It can also silently skip part of a multi-part question. The safety net is the claim check. In testing it caught all 40 planted false claims, though it also wrongly flagged about 11% of honest ones. Anything it marks unsupported cannot be exported until a named person at the firm attests it, and contradicted or unchecked claims always block. But the check is built for wrong facts, not for added wording: in that run it let 8 of the 11 added-content sentences through as supported. So it is not zero risk. A person must read every answer before it goes in."

## Likely objections

| Objection | Answer (all from SPEC and EVAL) |
|---|---|
| "CleanTender already does this." | "Yes. CleanTender (cleantender.co.uk, re-read 2026-11-26) does extraction, drafting from your profile and a claim check, and it is live with customers. On paper we are equal on those and weaker on sector depth, fit scoring, compliance vault and maturity. We have no proven edge. Our one design choice is that export blocks until each claim is supported, removed or attested. We have not confirmed whether theirs blocks." (SPEC section 7) |
| "Can I trust the claim check?" | "No tool should be trusted blindly. It caught 40 of 40 planted wrong facts in testing, and it flags about 11% of honest ones. It is weak on added wording: in our last run it flagged only 3 of 11 sentences that added a purpose or a wider scope. It is a model checking a model, so you read the answers too." |
| "Whose name is on a bad claim?" | "Yours. The sign-off says the firm is responsible for every statement, and an attestation records the signer's name and source note in the export." (SPEC s2, DESIGN 4.5) |
| "Is this compliant with the Procurement Act?" | "We do not say a bid is compliant or will score well. An incomplete or misleading statement can be grounds for exclusion under Schedule 7 para 13, which is why unsupported claims are blocked." (SPEC s4, s10) |
| "Do buyers allow AI?" | "PPN 017 says supplier AI use is not prohibited but suggests buyers ask for disclosure. The export header says it was drafted with AI assistance and reviewed by a named person. Buyer rules may change." (SPEC s10) |
| "What does it cost?" | "Not set. Nothing has been priced or tested with a buyer." (No price is shown in this demo.) |
| "Does it work on real tenders?" | "Not tested. The packs here are synthetic. Scanned, image-only PDFs are not supported." (SPEC s4, amendment 2026-11-28) |
| "How many bids a year does it pay off on?" | "Unknown. We have no evidence on bids per firm per year." (SPEC s1) |
| "Where does my data go?" | Not covered by the sources read for this script. Say "I will check" and do not guess. |

## Sources
SPEC.md sections 0, 2, 4, 7, 10 and the 2026-11-28 amendment; EVAL.md "Results (L4)" (run 8b17, 2026-12-04); DESIGN.md 4.5; `demo-data/SOURCES.md` D1 and D2; `app/frontend/src/pages/tender.tsx` (button and card names; attestation card at about line 753).

## Known limits

- The drafter (draft:v2) sometimes adds content the firm's evidence does not support: a purpose, a mechanism or a widened scope. In the L4 scored run this was 10 of 100 sampled cited claims (qa-judged; 11 on the independent checker's reading). The bar was 0.
- On trap questions where the evidence only partly answers, it put a [NEEDS FIRM INPUT] marker 60% of the time (18 of 30; bar 90%). It never invented a fact on those (the checker read all 12 misses).
- It can silently skip sub-parts of a multi-part question.
- Safety net: every sentence is checked against the cited evidence before export. In testing it caught 40 of 40 planted false facts (false-flag rate 11.5%). A claim it marks unsupported cannot be exported until a named person at the firm attests it with a source note, which is recorded in the export. Contradicted or unchecked claims always block.
- The claim check does **not** reliably catch that added content. Of the 11 added-content claims in the L4 sample, it flagged 3 (they needed an attestation) and passed 8 as supported, so those 8 would have exported with nothing prompting the signer (reviews/T-325-gate-coverage.md). The 40 of 40 figure is for planted wrong facts (wrong numbers, invented clients, accreditations not held, wrong dates), not for added purposes, mechanisms or widened scope. Reading every sentence against its source is the only defence against that kind of error today.
- Cost of the check: in the same run 34 of 45 drafts had at least one flagged sentence (60 flags: 59 need attestation, 1 must be edited; in the 100-claim sample, 6 of the 9 flagged claims were in fact fine), so the signer should expect to fix or attest about one sentence per answer on average, sometimes several.
- A person must still read every answer before submitting. This is not zero risk.
- The tender packs are synthetic and the firm is fictional, so none of these figures show how it does on real tenders.
