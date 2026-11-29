# T-230 replay: claim-checker rule changes, old rules against new rules (offline, no model call, no spend)

Script: `eval/replay_checker.py` (`cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_checker --md out.md`). Passages: `eval/replay_data/library_passages.json`, the full whitespace-collapsed text of the 32 seeded demo evidence items (longest 1,682 characters). Old = the recorded rows in `eval/results/E2.jsonl` and `E4.jsonl` (what the old rules decided). New = `app.tender.claimcheck.apply_rules` as of this branch, run on the model claims reconstructed from those rows.

## What is and is not replayable (read first)

1. **The model's verdicts were produced with passages cut at 1,000 characters.** A replay cannot change what the model saw. Model-decided flags (E4: 49 unsupported + 21 contradicted, all kept) are therefore unchanged by construction. The raise to 1,700 characters can only help them in a live rerun; this replay does not measure that.
2. **The raw model claims are not stored in E2/E4.** The old `apply_rules` set `evidence_quote = None` on any downgrade and kept no model verdict. For a claim the old rules downgraded, the model's original verdict is known (it was `supported`, since rules only downgrade `supported`), and so is the rule that fired, but **the quote it gave is lost**. Item 7 of the task (store `model_verdict` and `model_quote`) fixes this for future runs; the replay reads those fields when present.
3. So the replay brackets the truth with two scenarios for the lost quotes:
   - **A (rule-2 flags kept):** a claim the old code flagged as "quote not in passage" stays flagged, because its quote cannot be re-tested. Claims the old code flagged by a later rule (figure, name, no-citation, too short) are assumed to have had a valid quote, since they passed rule 2. A is the pessimistic bound for false flags and the safe bound for seeded catches.
   - **B (rule-2 flags rescued):** every old rule-2 flag is assumed to pass rule 2 (a formatting mismatch only) and the later rules decide. B is the optimistic bound for false flags and the **worst case for seeded catches**.
4. For a claim the old no-citation rule downgraded, the model's `cited_ids` are lost too; the replay takes the ids of the draft sentence (the model had cited them; the old parser did not see multi-id brackets).
5. The only place the raw quotes survive is the 15 recorded demo claim-check fixtures (`app/backend/fixtures/recorded/claimcheck`, 178 claims on the R1 demo drafts). There rule 2 is replayed for real, old rules on passages cut at 1,000 characters against new rules on full passages. Small sample, demo drafts, not E2/E4.
6. The "old" rules in the fixture comparison are a copy of the old logic kept inside the replay script (`_legacy`); the E2/E4 "old" columns are the recorded results, not a re-run.

## E4 (A6a: the checker alone on 20 fixture drafts with 40 seeded false claims)

| Rules | Seeded caught | Non-seeded flagged / non-seeded claims | False-flag rate |
|---|---|---|---|
| old (recorded) | 40/40 | 58/131 | 0.443 |
| new A (rule-2 flags kept) | 40/40 | 49/130 | 0.377 |
| new B (rule-2 flags rescued) | 40/40 | 30/130 | 0.231 |

Seeded misses: old (recorded): none; new A (rule-2 flags kept): none; new B (rule-2 flags rescued): none

E4 flags by reason:

| Reason | old (recorded) | new A (rule-2 flags kept) | new B (rule-2 flags rescued) |
|---|---|---|---|
| model:contradicted | 21 | 21 | 21 |
| model:unsupported | 49 | 49 | 49 |
| rule2 quote not in passage | 20 | 20 | 0 |
| rule3 figure | 10 | 0 | 0 |
| rule3 name | 2 | 1 | 1 |
| rule6 unchecked | 1 | 0 | 0 |

Reading it:

- **Seeded catches: 40/40 old, 40/40 new in both scenarios** (bar: at least 38). Scenario B is the stress case: even if every rule-2 flag turned out to be a formatting mismatch, the figure and name rules against the cited passages, plus the model's own verdicts, still catch all 40 (10 number, 10 date, 10 accreditation, 10 client). Altered figures, codes and invented names are not in any cited passage, so they stay flagged. What the replay cannot show is a seeded claim whose altered figure also appears elsewhere in the same cited passage (the diagnosis' 94.6% vs 93.1% worry); none of the 40 is of that kind.
- **Non-seeded false-flag rate: 0.443 (58/131) old, between 0.377 (A) and 0.231 (B) new.** The rules rescue all 10 figure and 2 name flags and the 1 unchecked flag for certain (they do not depend on the lost quote). The 20 rule-2 flags decide how much further it goes: 0 rescued in A, all 20 in B. The remaining flags are model-decided (the model saw 1,000 characters): the T-229 sample found all 6 sampled model-decided non-seeded E4 flags false, so a live rerun with 1,700-character passages is the only way to reduce those.
- The target (below 0.15) is **not shown by this replay**. It needs the model's verdicts on full passages.

## E2 (45 drafts, 591 recorded claims)

| Rules | Claims | Flags | Drafts with zero flags |
|---|---|---|---|
| old (recorded) | 591 | 367 | 0/45 |
| new A (rule-2 flags kept) | 580 | 299 | 0/45 |
| new B (rule-2 flags rescued) | 580 | 190 | 1/45 |

E2 flags by reason:


| Reason | old (recorded) | new A (rule-2 flags kept) | new B (rule-2 flags rescued) |
|---|---|---|---|
| model:contradicted | 5 | 5 | 5 |
| model:unsupported | 115 | 115 | 115 |
| rule2 quote not in passage | 115 | 115 | 0 |
| rule3 figure | 28 | 2 | 4 |
| rule3 name | 24 | 4 | 8 |
| rule3 quote too short | 4 | 4 | 4 |
| rule5 no citation | 39 | 28 | 28 |
| rule6 unchecked | 37 | 26 | 26 |

Reading it:

- Flags fall from 367 to between 299 (A) and 190 (B). Certain effects (independent of the lost quotes): figure 28 -> 2 to 4, name 24 -> 4 to 8, no-citation 39 -> 28 (the 11 multi-id brackets), unchecked 37 -> 26. The size of the rule-2 effect (115 flags) is the open number; the fixtures below suggest most are formatting.
- The 28 remaining rule-5 flags are sentences with no bracket at all (a true uncited factual sentence), not parser misses.
- Drafts with zero flags: 0/45 old, 0/45 (A), 1/45 (B). Model-decided flags (120) alone keep nearly every E2 draft blocked, so the "majority of drafts with zero flags" expectation in the diagnosis depends on the model verdicts changing with full passages and the v2 prompt, not on rules.
- E2 claim counts differ (591 vs 574) because the old "unchecked" claims are not model claims and were dropped before replay.

## Recorded demo fixtures (raw quotes, rule 2 replayed for real)

Claims replayed: 178. Old flags: {'model:contradicted': 2, 'model:unsupported': 35, 'rule2 quote not in passage': 49, 'rule3 figure': 13, 'rule3 name': 18, 'rule3 quote too short': 4, 'rule5 no citation': 7, 'rule6 unchecked': 18}. New flags: {'model:contradicted': 2, 'model:unsupported': 35, 'rule2 quote not in passage': 10, 'rule3 figure': 6, 'rule3 name': 1, 'rule3 quote too short': 12, 'rule5 no citation': 7, 'rule6 unchecked': 14}.

Flags the new rules rescued:

- rule2 quote not in passage: (For reference, a similar school contract in our case studies was staffed by 10 operatives
- rule2 quote not in passage: Operational supervision is provided at site level by working supervisors, at a ratio of on
- rule3 figure: Supervisors perform weekly inspections using a 20-point sheet; the Contracts Manager audit
- rule2 quote not in passage: We record and report staff attendance as part of our contract reporting; attendance is inc
- rule2 quote not in passage: Key‑holders attend alarm activations within a 30‑minute SLA in the Fenborough area; our 20
- rule2 quote not in passage: Officers use electronic checkpoint tags for patrols; patrol logs are made available to the
- rule2 quote not in passage: We provide a named Contracts Manager and on‑site supervisor, a 24‑hour duty manager and re
- rule2 quote not in passage: Monthly performance reports (audit scores, complaints, attendance, incidents, stock) are i
- rule2 quote not in passage: Our organisation holds relevant supplier and cyber reassurance (Cyber Essentials basic) an
- rule3 name: Each contract has a named Contracts Manager (organisation role) and a supervisor on site d
- rule2 quote not in passage: Business continuity plans target restoration of critical services (security posts and scho
- rule3 figure: Each client is provided with a 24‑hour duty manager mobile number for immediate contact; a
- rule3 figure: Each client is provided with a 24‑hour duty manager mobile number for immediate contact; a
- rule2 quote not in passage: patrol logs and attendance records are available to the client within 24 hours and missed 
- rule3 figure: Our contract performance records demonstrate 100% staffing of shifts and consistently high
- rule2 quote not in passage: hourly welfare checks by phone to the duty manager for lone working key‑holders are in pla
- rule2 quote not in passage: we provide a 24‑hour duty manager mobile number to clients, hold four weeks of consumables
- rule2 quote not in passage: patrol logs and attendance reports are available to the client within 24 hours; site‑speci
- rule3 figure: Our company services include static security guarding, mobile key-holding and related offi
- rule2 quote not in passage: We provide a 24-hour duty manager contact for clients and a 24-hour alarm response arrange
- rule2 quote not in passage: A 24-hour duty manager mobile number is provided to each client to support call-out and in
- rule2 quote not in passage: Night security carries an enhanced pay rate for those shifts (reflecting our staffing poli
- rule2 quote not in passage: Where site patrols are in place, electronic checkpoint tags and patrol logs (available to 
- rule3 figure: Each contract is managed by a named Contracts Manager and supervised on site; we provide a
- rule3 name: Provide a 24-hour duty manager mobile number to the client for direct escalation, ensuring
- rule3 name: Before any subcontracting (such as alarm receiving services) begins we will notify the cli
- rule3 name: Use our partner ARC for alarm receiving while ensuring agreed attendance standards and ver
- rule3 name: On our depot/key-holding contract for Marlowe Fen District Council we managed 64 alarm cal
- rule2 quote not in passage: We will apply our standard commercial-cleaning methods: colour-coded equipment, microfibre
- rule2 quote not in passage: Supervision and quality checks: one working supervisor is provided per seven operatives an
- rule2 quote not in passage: Colour coding: kitchen areas will be cleaned with the green-coded cloths/equipment to avoi
- rule2 quote not in passage: Periodic tasks: hard-floor machine scrub and seal is carried out quarterly and high-level 
- rule2 quote not in passage: Routine cleaning: we will apply daily vacuuming, damp-dusting and wipe-down of touch point
- rule2 quote not in passage: Chemicals and SDS: safety data sheets are held on site for every product we use and 92% of
- rule2 quote not in passage: Plastics and liners: bin liners in our service are 100% recycled content since 2025 [E-27]
- rule2 quote not in passage: We will use the weekly 20‑point inspection sheet and on-site supervision (one supervisor p
- rule2 quote not in passage: The Operations Director is on site for the first 3 days of service start, with weekly revi
- rule2 quote not in passage: Weeks 0 to +4 (start and immediate review): Operations Director on site for first 3 days; 
- rule3 name: We operate under the TUPE principles set out in our TUPE approach: we honour the Regulatio
- rule3 name: Our TUPE process includes requesting Employee Liability Information at least 28 days befor
- rule2 quote not in passage: Grass cutting frequencies and programme are set by the annual schedule agreed with the cli
- rule3 name: We have demonstrated delivery of scheduled cuts previously (100% of scheduled cuts on a Ta
- rule2 quote not in passage: Hedgerow works: we cut hedges twice a year, only outside the bird‑nesting season (we do no
- rule2 quote not in passage: hand tools are part of our listed equipment
- rule2 quote not in passage: Daily tasks: vacuum/damp-dust where applicable, empty bins, clean washrooms, refill consum
- rule2 quote not in passage: Colour coding: use the yellow-coded kit for sanitary fittings to prevent cross-contaminati
- rule2 quote not in passage: Supervision and quality checks: each site will be covered by our supervisory regime (one w
- rule2 quote not in passage: We carry public liability insurance of £5,000,000 (we do not hold £10m public liability co
- rule3 name: Harrowmere Facilities Ltd is an established cleaning, security and grounds company with ex
- rule2 quote not in passage: The Finance and HR Manager will confirm pensions, holiday and sickness records and any dis
- rule3 name: Our published pay and benefits (hourly floor and employer pension contribution) will apply
- rule3 name: The Operations Director and Finance and HR Manager will run weekly review meetings during 
- rule3 name: Our retention record for transferred staff demonstrates our ability to retain TUPE transfe
- rule2 quote not in passage: Response standard and target: critical services (security posts, school cleaning) are targ
- rule2 quote not in passage: Business continuity support: we hold four weeks of consumables at the depot, a duplicate s
Reading it: with the model's own quotes, rule 2 flags fall from 49 to 10 of 178 claims, so normalisation (markdown, `|` table rows, bullets, curly quotes, non-breaking hyphens, ellipsis) explains about four fifths of the old rule-2 flags in this sample. Figure flags fall from 13 to 6 and name flags from 18 to 1. "Quote too short" rises from 4 to 12: claims whose quote used to fail rule 2 now reach the size rule, and a claim that joins several facts with a one-fact quote is still blocked there. That is a real remaining flag type (compound claims), not fixed by this task.

## Honest summary

- Seeded recall holds in the worst case this replay can build (40/40, bar 38).
- The false-flag rate on E4 falls from 0.443 to somewhere in 0.23-0.38 on rule changes alone; the real figure depends on how many of the 20 lost-quote rule-2 flags were formatting (the fixtures suggest most). Not claimed: below 0.15.
- What is not replayable: the model's verdicts with 1,700-character passages, and the quotes of E2/E4 rule-2 flags. A live E4 rerun (about $0.08, owned by T-229's refreeze plan) with the new fields stored gives the real number.
- Rule 6's earlier loosening was reverted after review (see the update below).


## Update after the review (T-230-review.md C1 to C3)

Changes: figures are checked against the quote first and fall back to the cited passages only when the quote holds no figure the claim lacks (a drift to another figure of the same passage is blocked); a sentence with a supported claim still gets `unchecked` for an uncovered figure, code or name that no cited passage holds; a multi-word name must be whole in the evidence (or all generic words), never assembled word by word, and `council`, `city`, `borough`, `trust`, `group`, `ltd`, `limited`, `plc` pass only as single words. The tables above are the re-run after these changes.

- Seeded catches stay 40/40 in all scenarios. The new bounds are 0.377 (A) to 0.231 (B), slightly worse than before the review (0.369 to 0.223); E2 rule-6 flags 20 -> 26, fixtures figure flags 3 -> 6.
- **The replay cannot exercise C1 for lost-quote claims** (their quote is unknown, so the conflict test finds no conflicting figure and behaves as before). The E2/E4 figure numbers are therefore optimistic; the fixtures (raw quotes) are the honest signal. Unit tests carry the reviewer's drift probes.
- GENERIC_CAPS provenance: general tender vocabulary plus acronyms read off the R1 demo-fixture flags; nothing was read off E2 or the held-out packs.
- Known limit: an ellipsis quote may splice two cited passages (rule 2 was never a semantic check). The T-229 E4 rerun should count rule-2 passes that came through an ellipsis. Re-recording the fixtures (about $0.48) needs its own board task.
