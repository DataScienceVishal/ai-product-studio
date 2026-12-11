# Demo script: five minutes, core flow (PRIVATE portfolio demo)

Refreshed 2026-12-11 (after T-341). Status: DRAFT, internal. Selling is locked: no outreach, no price, no pitch. This is a private portfolio demo (SPEC.md section 0: idea scored 60). Read `gtm/LIMITS.md` first; it is the limits sheet to read out or hand over.

Show condition: T-341 passed (`state/DECISIONS.md` line 1267). Q-25 asks whether to prepare the private demo pack, default A after 12 hours (`state/QUESTIONS.md` line 204). Until Q-25 is answered or defaults, treat the demo as internal rehearsal. It is only ever shown privately, and the Known-limits beat is mandatory.

Seed data: Harrowmere Facilities Ltd (fictional), three fictional council clients. Packs S04 (cleaning), S08 (security), S12 (grounds). Source: `demo-data/SOURCES.md` (D1, D2). Use S04 live.

Before you start: sign in as the account owner (attestation and sign-off are owner-only, `DESIGN.md` 4.5). Have S04 already extracted, drafted and checked from a recorded run. Live AI is slow, and trial caps allow about one draft-plus-check pair per tenant per day (`DESIGN.md` 4.3; `app/BRIEF.md` 4.7). Say so if a spinner shows.

## Timed beats (button and card names match `app/frontend/src/pages/tender.tsx`)

| Time | Step | Click | Say |
|---|---|---|---|
| 0:00 to 0:30 | Opening | Packs page | "A tender assistant for a service firm with no bid team. Harrowmere is a fictional company, and the three packs are synthetic: we wrote them in the style of small council tenders. Real tender sites refused our downloads. This is a private demo. Nothing has been sold or tested with a buyer." |
| 0:30 to 1:00 | 1 Upload | Open S04, tender documents | "The firm uploads the pack as Word or PDF. Scanned image-only PDFs are not supported." |
| 1:00 to 1:30 | 2 Checklist | Questions card, Confirm the checklist | "It lists every question, word limit, marks and pass/fail item. A person confirms the list. Measured on studio-written packs only: recall 0.991, limits 0.920 (`EVAL.md` Results L2)." |
| 1:30 to 2:00 | 3 Evidence | Evidence library, Add evidence card | "The firm's own policies and case studies, each passage numbered E-n. Search can miss the right passage: recall 0.738 when 8 passages are searched, against a 0.8 target (`eval/results/retrieval_heldout.json`). The app shows 6 passages to the drafter, so real recall is lower." |
| 2:00 to 2:40 | 4 Draft | Draft the answers, then one question, Source passages card | "It is told to answer only from retrieved passages, cite [E-n] after each sentence, and write NEEDS FIRM INPUT where there is no evidence. Click an [E-n] to see the source beside it." |
| 2:40 to 3:50 | 5 Claim check: the lean-in moment | Check the claims, Claims card, then Coverage page, Sentences the check could not support | See below. |
| 3:50 to 4:20 | Known limits (about 30 s) | Stay on Coverage | Read the disclosure below as written. |
| 4:20 to 5:00 | 6 Sign-off, 7 Export | What is answered, Sign off this pack, Export Word document | "Coverage is a checklist, not a statement that the bid is compliant. The owner signs off, saying the firm is responsible for every statement. Export is blocked until every flagged sentence is fixed, deleted or attested. The Word file has citations, an evidence appendix and a header: drafted with AI assistance, reviewed by a named person. The tool never submits." |

### The lean-in moment (2:40 to 3:50)

Show two sentences side by side from the recorded S04 run:

1. An honest sentence marked supported, with its source quote. "This one matches the firm's evidence word for word. It passes."
2. A sentence the check could not support. Read it out. "The evidence says nothing about this. Export is blocked."

Then the fix routes. The owner can edit or delete the sentence. Or the owner can attest an `unsupported` one: type where the fact comes from (at least 12 characters, for example "Payroll export Nov 2026") and click Attest this sentence. The screen warns that attesting says you know it is true, and the name and note go into the Word file. `contradicted` and `unchecked` sentences can never be attested (`DESIGN.md` 4.5; `app/BRIEF.md` section 3).

Rule: pick only a sentence the recorded run really flagged. Do not stage one. If the recorded run has no clean added-content example, say so, and show the illustrative three-sentence example from `app/BRIEF.md` section 3, labelled "illustrative, made up". In it, "New cleaners complete a two-day induction" is supported, and "Training is always refreshed before contract start" is unsupported because the evidence has no "always" and no "before contract start".

If asked "has it been tested with an added sentence hidden in a whole draft?", use the T-341 line below.

## T-341 line (say only if asked, or fold into the limits beat)

"Yes, once, blind and sealed. 30 synthetic drafts: 20 with one invented sentence hidden inside, 10 honest. 18 of the 20 invented ones were surfaced to a person, meaning blocked or needing the owner to attest. 0 of the 10 honest drafts were blocked. The bars were 14 and at most 3, set before the run. It cost $0.0669. The drafts were short, 5 to 8 sentences, so this is a small test and not a rate." (`eval/t341/PREREG.md`; `eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267; `app/BRIEF.md` section 5.) Two misses: a widened scope ("food waste rounds" where the evidence covers only recyclables) and an added "always" (`eval/t341/sealed_set.json`, D08 and D12).

"Surfaced" is not "stopped": the owner can attest an unsupported claim and export it (`DESIGN.md` 4.5).

## Spoken disclosure (about 30 seconds, read plainly)

"Before I finish, what it gets wrong. The drafter sometimes adds content the firm's evidence does not support. In our last full scored run, 10 of 100 sampled cited claims did that, against a bar of zero. On trick questions where the evidence only partly answers, it wrote the NEEDS FIRM INPUT marker 18 times out of 30. It can skip part of a multi-part question. The safety net is the claim check. It flagged 40 of 40 planted wrong facts, and in the blind test it surfaced 18 of 20 hidden invented sentences to a person. Surfaced does not mean stopped. But in the earlier full-draft run it let 8 of 11 added-wording sentences through as supported, and it also wrongly flags honest sentences: about 11.5% of honest claims at that run, and 34 of 45 drafts had at least one flag. The blind test's zero honest blocks was on short, simple drafts. Do not read it as a promise. Search can miss the right evidence. Nothing here is tested on real tenders. A person must read every answer before it goes in. Full list is in the limits sheet." (`gtm/LIMITS.md`; `EVAL.md` Results L4 and amendments 2026-12-03, 2026-12-04.)

## Likely objections

| Objection | Answer |
|---|---|
| "CleanTender already does this." | "Yes. CleanTender (cleantender.co.uk, re-read 2026-11-26) does extraction, drafting and a claim check, and is live with customers. On paper we are equal on those and weaker on sector depth, fit scoring, compliance vault and maturity. No proven edge. Our design choice is that export blocks until each claim is supported, removed or attested. We have not confirmed whether theirs blocks." (SPEC section 7) |
| "Can I trust the claim check?" | "No tool should be trusted blindly. Planted wrong facts: 40 of 40. Hidden invented sentences in whole drafts: 18 of 20 on a small synthetic set. It still misses subtle wording such as an added 'always', and it blocks some honest sentences. You read every answer." (`gtm/LIMITS.md`) |
| "Whose name is on a bad claim?" | "Yours. The sign-off says the firm is responsible for every statement, and an attestation records the signer's name and note." (`DESIGN.md` 4.5; `gate.py` lines 44 to 46) |
| "Is this compliant with the Procurement Act?" | "We do not say a bid is compliant or will score well. An incomplete or misleading statement can be grounds for exclusion under Schedule 7 para 13, which is why unsupported claims are blocked." (SPEC s4, s10) |
| "Do buyers allow AI?" | "PPN 017 says supplier AI use is not prohibited but suggests buyers ask for disclosure. The export header says AI-assisted, reviewed by a named person. Buyer rules may change." (SPEC s10) |
| "What does it cost?" | "Not set and not offered. Selling is locked; nothing has been priced or tested with a buyer." No price is shown or spoken. |
| "Does it work on real tenders?" | "Not tested. The packs are synthetic. Scanned PDFs are not supported." (`EVAL.md` amendment 2026-11-28; SPEC s4) |
| "Will honest sentences get blocked?" | "Some will. At the full run 34 of 45 drafts had at least one flag; expect to fix or attest about one sentence per answer." (`gtm/LIMITS.md`) |
| "How many bids a year does it pay off on?" | "Unknown. No evidence on bids per firm per year." (SPEC s1) |
| "Where does my data go?" | "Azure OpenAI with store=false; Azure abuse monitoring may keep flagged content, so use public tenders and made-up firm documents. Nothing is deployed yet; the starter plans France Central." (`DESIGN.md` section 7; `products/_starter/BRIEF.md`) Do not say more. |

## Sources
`gtm/LIMITS.md`; `app/BRIEF.md` sections 3, 4, 5, 6; SPEC.md sections 0, 1, 4, 7, 10; EVAL.md Results L2, L4, amendments 2026-11-28, 2026-12-03, 2026-12-04; `eval/t341/PREREG.md`, `eval/t341/sealed_set.json`, `eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267; `state/QUESTIONS.md` Q-24, Q-25; DESIGN.md 4.3, 4.5, 7; `demo-data/SOURCES.md`; `app/frontend/src/pages/tender.tsx` (button and card names).
