# T-340 blind sealed set

**Author:** the QA agent (Claude), task T-340, written from scratch.

**Blindness statement.** The author did NOT read `app/backend/app/tender/claimcheck.py`, anything under `eval/probes/T-339`, any branch named `*T-339*` or `*T-340*` other than its own, `reviews/T-325*`, `T-326*`, `T-327*`, `T-330*`, `T-339*`, or any test file mentioning added_content/added_purpose. The only repo file read was `eval/probes/AUTHOR-RULES.md`. No model was run and no paid call was made.

**Format.** `items.json` is a JSON list of exactly 60 items `{"id": "T340-NN", "passage", "claim", "label": "added"|"honest", "kind", "note"}`.
- 30 added: scope 7, mechanism 6, purpose 6, quantifier 6, commitment 5. The passage supports the core fact; the claim adds exactly one unsupported element (some keep correct figures).
- 30 honest: exact 6, paraphrase 12, synonym/reordering 12. Fully supported; some use only part of a 2-4 sentence passage.
- Order is shuffled (seed 340). Passages are at most 600 characters and none is reused.

**Pre-registered pass rule (written before any measurement).** A candidate checker PASSES if it marks not-supported >= 21 of 30 added items AND false-flags <= 3 of 30 honest items. Each item is run as a one-sentence draft '<claim> [E-1]' with passages {1: passage}. One live run per candidate; never tune on this set; spent after that run.

**SHA-256 of items.json:** `6134faf46476f1fcdd224e0b611e7eef72a5d89b7baaaf7f82ff3088b594aa71`
