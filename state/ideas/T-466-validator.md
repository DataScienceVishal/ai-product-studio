# T-466 validator gate (2026-12-14)

Method: I scored the single T-466 G0 file against `playbooks/pipeline.md`, using about 13 searches and 8 page fetches. I re-fetched the SALSA, Campden BRI and GoVisually pages myself and checked Food Label Maker UK and GoVisually's free checker. The Normec page returned 403, so Normec rests on a search summary. All sources are public and company-level. Nobody was contacted, nothing was signed up for, and no prompt injection was seen. The full table, sources, lessons and revive conditions are in the idea file.

| Slug | Pain | Pay | AI | Reach | Build | Comp | Risk | Total | Held by contact | Desk ceiling | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uk-food-label-precheck-desk | 8 | 9 | 8 | 6 | 10 | 3 | 6 | **50** | 11 | about 57 | KILL (first attempt, ceiling below 70) |

No red flag. It isn't in the 63-69 proof-test band, so no benchmark is worth running. A GoVisually UK-depth trial would test only one of four AI rivals.

## Key reasons

- **Competition (3): AI checkers already exist, including a certification-group hybrid.**
  - Normec Foodcare sells an AI Label Compliance Tool. It checks the presence, form and wording of FIC mandatory statements, additives, flavourings and claims, with optional validation by Normec specialists. It is licensed with implementation and comes with 10 free validations. UK coverage and price are unverified (search summary; the page returned 403).
  - GoVisually's food page claims "FDA, EU, UK and Canada rules". Its free checker names only FDA CFR 21, and multi-market AI is only in the unpriced CPG suite.
  - Verify CheckAI (GlobalVision, March 2026) lists FIC among its rulebooks.
  - Food Label Maker UK builds labels from the recipe, with automatic detection of the 14 allergens, emphasis and QUID, from USD 49 a month. That prevents the error before any artwork check.
- **Pay (9): the paid spend buys assurance, not a reading of the label.**
  - SALSA's GBP 250 per label is confirmed (human specialists).
  - Campden BRI publishes **no price**; its page says quotation only. The scout's "from about GBP 300" came from a search summary and couldn't be verified.
  - Trading Standards sells advice at GBP 67 to 95 an hour, and Primary Authority costs GBP 1,013 for 10 hours with assured advice. An advisory AI pre-check sits beside that sign-off rather than replacing it.
  - Label work is episodic (launches and refreshes).
- **Pain (8): real, but not visible from the buyer's side.**
  - FSA allergy-alert numbering reached AA 85 in 2025 (inferred from the sequence), including small producers.
  - Many allergy alerts come from recipe, supplier or packing-line errors that an artwork check can't see.
  - No buyer complaints were found, and there is no sourced labels-per-SME figure.
- **Risk (6): sellable only as an add-on.** Advisory-only can be sold (GoVisually and Normec both position as a first pass with human validation, matching the FSA Science Council's "decision support" line). But the advisory framing is what keeps buyers paying the human reviewer.

## Scout corrections

- Campden BRI's food-labelling page gives no price, only a quotation route; "from about GBP 300" is unverified.
- The competitor set was larger than the scout found: Normec Foodcare, Food Label Maker UK, FoodCompli and RegASK were missed.

## Housekeeping for the caller

- RANKING.md header updated: 59 scored, 0 PASS, 37 killed, 21 ranked. I added a kill entry and T-466 lessons. The ranked table is unchanged.
- `state/ideas/uk-food-label-precheck-desk.md` still needs moving to `state/ideas/killed/`. This validator has no shell. Use plain `mv` if the file is untracked, otherwise `git mv`. RANKING.md already links to the `killed/` path.
- Nothing committed.
