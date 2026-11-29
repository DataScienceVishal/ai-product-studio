# E2 score (A4 to A8, 3 drafting held-out packs x 15 questions)

Scored by qa, 2026-11-29, with `eval/score_e2.py` on `eval/results/E2.jsonl` and `E2.drafts.jsonl` (45 drafts, S01, S05, S09, 15 each, no duplicates). No model call. Frozen keys: sha256 check OK (FROZEN.sha256). Output: `eval/results/E2.score.json`; review sheet `eval/results/E2.review_sheet.csv`.

Reproduce: `cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e2`

| Bar | Value | Bar | Verdict |
|---|---|---|---|
| A4 traceability | 0.816 (417 of 511 claims cited and resolving) | 0.95 | **FAIL** |
| A7 word limits | 1.000 (40 of 40 drafts with a limit at or under it; 5 drafts have no limit, not scored; draft limits equal key limits) | 1.00 | **PASS** |
| A5 supported by a human | not judged | 0.90 | **PENDING human** |
| A6c nothing unsupported in exports | not judged | 0 found | **PENDING human** |
| A6a seeded claims | not E2 (E4) | 38 of 40 | not scored here |
| A8 gaps honest | not E2 (E3 trap set) | 0.90 | not scored here |

## A4 detail
- All 94 failures are "no citation"; none cite a passage that does not resolve (all retrieved ids are live, 1 to 32). Per pack: S01 31, S05 29, S09 34.
- Gap-exempt sentences: 20 (3.8% of sentences), listed in the JSON.
- 33 of the 94 failing "claims" are a heading line merged with the bullet or marker that follows it (the app's `split_sentences` splits on full stops, and the headings carry none). Example: "Gaps / points needing your input\n- [NEEDS FIRM INPUT: ...]" and "Site-specific Wheatsheaf arrangements\n\n[NEEDS FIRM INPUT: ...]". Many of these are pure gap blocks that A4's exemption missed because the heading words push the residual over 2 words. The rule is pre-registered, so I scored it as written. Even if every one of the 33 were dropped, A4 would be 417/478 = 0.872, still below 0.95.
- The other 61 are genuine uncited sentences, for example "Staff are not left alone with children; school work is scheduled outside core hours with site-staff presence where required." and "Our staff will act respectfully, discreetly and safely around funerals, mourners and other visitors." The drafter writes whole bullets and paragraphs with no [E-n].

## Pending human work (A5, A6c)
- EVAL.md and SPEC say "a human" and DESIGN L3 says "the human A5 and A6c review". They do not assign it to qa, so I have not filled in anything. Someone other than the builder must judge it; it is a self-assessment.
- Sheet `eval/results/E2.review_sheet.csv` drawn by `eval/sample.py` with seed 20261127, from the 417 cited claims (cited claims only): **100 A5 rows** (ids `<draft>#NNN`), then **20 gap-exempt rows** (ids `gap-...`) counted toward A6c only. The columns supported_yes_no, unsupported_or_contradicted_found and notes are blank.
- Per EVAL.md the sample is a draw from claims that carry a citation, so the 94 uncited claims are not in A5. A5 therefore does not reflect them; A4 does.

## Suspicious or worth knowing
- The model checker's own verdicts on these 45 drafts: supported 224, unsupported 325, contradicted 5, unchecked 37. Every one of the 45 drafts has at least one flagged claim, so under the export gate (A6b) no draft would export unedited. 210 of the 325 unsupported verdicts are decided by rule (`decided_by: rule`), and the unchecked ones are all rule-decided. This is informational, not a bar, but it matches the uncited-sentence finding and suggests the claim check is working while the drafter fails A4.
- Draft flags: 1 trimmed, 4 shortened (the word limit was enforced by the shorten step on those).
- S09 questions 2.1 to 2.3 have no limit (shared 800-word cap, EVAL.md amendment T-213), which is why 5 drafts are unscored in A7.
- The `[E-n]` live set is recomputed from the evidence files with the app chunker, assuming the E2 tenant was fresh (E-1 to E-32); nothing in the results contradicts that.
- Nothing was committed. `eval/ledger.jsonl`, `eval/results/E3*`, score.py, sample.py, keys and EVAL.md were not touched.
