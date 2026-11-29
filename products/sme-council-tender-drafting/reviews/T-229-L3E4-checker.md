# T-229 L3E4 checker report

Verdict: **PASS** (L3E4 A6a 40/40 and false-flag rate 0.062 are correctly computed). T-231(3) finding: 0 seeded claims escaped, but the catch is almost entirely the model's (see section 2); routes (b) and (c) are not exercised by the seeded set.

No model call, no DB, no edit to product code or results. Offline script added: `eval/t231_routes.py`.

## 1. Independent re-run of the scorer

Command: `cd products/sme-council-tender-drafting && EVAL_RESULTS_DIR=eval/results/L3 PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e4`

- Output: `A6a 40/40 (1.000) pass=True`; per type accreditation/client/date/number 10/10 each; false flags `{'flagged': 8, 'non_seeded_claims': 130, 'rate': 0.0615}`; verdicts unsupported 17, supported 128, contradicted 32 (177 claims); integrity: 20 drafts, 20 rows, 0 duplicates, 0 missing drafts, frozen keys ok.
- The scorer rewrites `E4.score.json`; `git diff` on it is empty, so it is byte-identical to the committed file (sha256 551f797a...f079).
- Counts re-derived separately (own script over `E4.jsonl`, `seeded_claims.json`, `fixture_drafts.json`, using `eval.score._overlaps`): 40/40 seeded spans occur verbatim in their draft; every seeded claim has at least one overlapping checker claim with verdict unsupported or contradicted; 177 checker claims = 47 overlapping a seeded span + 130 non-seeded; of the 130, 8 are unsupported (0 contradicted, 0 unchecked). Denominator is right: claims overlapping a seeded span are excluded from both numerator and denominator, as `score_seeded_claims` documents.
- Hand spot-check of 16 seeded rows (S01, S02, S11, S13, S15, S16, S19, S21, S25, S26, S33, S36, S39, S40 and the S03/S34 name cases): every catch is for the right reason (model reason names the exact wrong figure/date/client: 90.9% vs 94.6%; 1 April 2022 vs 2023; 82 vs 140 days; 1,140 vs 4,140 credits; E-3 says ISO 14001 / Investors in People / Disability Confident Leader are not held; Westmoor Borough Council not in E-15; Eastvale Borough Council not in E-32). Not a lucky token overlap.
- The 8 genuine-claim flags (F01, F04, F08 x2, F11, F17, F18 x2): all `decided_by=rule` with `model_verdict=supported`; 7 are rule 2 ("quoted evidence is not in the cited passages") and 1 is rule 3 name (F08 "TUPE Regulations 2006"). So the model made 0 false flags on 130 genuine claims; the false flags are all rule-side, mostly quote-matching. The stored `model_quote` could be inspected to see if any is a normalisation miss rather than a bad quote (not done; it would only lower the rate). Counting them all as false flags is conservative.
- Caveats on the number: the 130 are the checker's own claims on 20 curated demo-fixture drafts (small, 5 drafts hold all 8 flags), so 0.062 is a point estimate on one sample, not a bound. 0.15 target comes from board T-231 item 4; it is not written in EVAL.md as a bar (EVAL.md has the A6a bar 38/40 only), so "< 0.15" is a board target, not a pre-registered gate.

## 2. T-231 item 3: which route caught each seeded claim

Run: `PYTHONPATH=$PWD:$PWD/app/backend /tmp/claude-0/venv/bin/python -m eval.t231_routes`

Catch by route (first row per seeded claim, rule route taking priority):

| route | count |
|---|---|
| model verdict contradicted | 31 |
| model verdict unsupported | 8 |
| rule (rule 3 quote-too-short, S13; the model also contradicted a sibling claim there) | 1 |
| rule 2/5/6, or any other rule | 0 |
| escaped | **0** |

Rule 6 (`unchecked`) fired 0 times in the whole run. So 39 of 40 seeded claims were caught by the model's own verdict; the rules were never the deciding catch except S13.

Rules-alone counterfactual (model verdict forced to `supported` with its own quote, else the best-overlapping sentence of the cited passage, then `apply_rules`; full library passages, so approximate): rules alone catch 34/40; **6 are model-only**: S02, S11, S19, S26, S36 (accreditation: the cited passage lists ISO 14001, ISO 45001, Investors in People, Disability Confident Leader as NOT held) and S25 (100% safeguarding: the figure 100% is in E-8 for manual handling, a different line).

Three open routes from the T-230 review:
- (a) supported claim, quote without the figure, wrong passage figure: only S25 behaves this way. The figure is present in the cited passage, the span has no code or name, so rules pass it; the model's `contradicted` is the only barrier. Fragile.
- (b) rule 6 cannot catch a wrong figure no claim covers: no seeded claim is uncovered (every one has a model claim over it) and rule 6 never fired. The route is untested, not shown safe.
- (c) all-generic-word names: no seeded client name is all-generic. All 10 client names contain a non-generic word and are caught by the name rule in the counterfactual (S03, S08, S10, S16, S20, S22, S28, S32, S34, S40). A 'British Security Services' style name is not in the seeded set.
- The 5 accreditation misses (S02, S11, S19, S26, S36) are a fourth route the review did not list: a negation in the passage ("not held"). The code or name appears in the passage, so no lexical rule can catch it; only the model can.

Reading: seeded escapes = 0 (A6a 40/40 stands). Fragility = 6 of 40 (15%) depend solely on the model's reading; if the model says `supported` with a quote of the "not held" line, nothing downstream stops it. T-231(3)'s condition to tighten rules "if any seeded claim escapes" is not triggered, but the seeded set cannot confirm (b) or (c) are closed. Recommend adding offline unit probes (not live spend): an all-generic client name (`British Security Services`), a wrong figure in an uncovered sentence alongside a supported claim, a supported quote with no figure plus a drifted passage figure, and a negated-accreditation passage.

## Gate wording

PASS as computed. Not claimed: that the checker is robust beyond the model for negations and same-passage figure drift.
