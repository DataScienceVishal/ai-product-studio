# T-318 security re-check (S2, S3, S4 of T-316): PASS

Branch `p/sme-council-tender-drafting/T-318`, head f4f79e01, against `main`. Offline, no model, no database.

## 1. T-316 attack rerun: PASS
`cd app/backend && PYTHONPATH=. python ../../reviews/T-316-attack.py`
- 31 probe rows, all `unchecked/rule` in the "skipped by model" column. **Newly attestable via the T-316 branch: 0** (was 23).
- No row exports without an entry. `ATTESTATION_ENABLED=False` still means not attestable and blocking.

## 2. New attacks (`reviews/T-318-attack.py`, 50 attack probes + 2 honest controls)
`cd app/backend && PYTHONPATH=. python ../../reviews/T-318-attack.py`
- **Silent (no entry, exports with no signer): 0 → nothing BLOCKING.**
- Hard `unchecked`: 31 of 50. That includes "one" narrowing (4/4), a couple of hundred, several dozen, two-thirds, handful, score, baker's dozen, a year spelled out, decades, tripled, a mid-sentence Cyrillic capital, safecontractor, chas/constructionline, health and safety executive, living wage employer, met police, public liability, own-cover verbs ("carry", "retain all"), "never", "no findings".
- Attestable via the omission route: 19 of 50. All of them are worded facts using no listed word:

| Class | Attestable probes | Covered by ADR 0002 T-318 known risk? |
|---|---|---|
| `without <gerund>` | "without losing money" | yes (deny-list, deliberate narrowing) |
| fraction or time words | "by a third", "a fortnight at most", "a quarter of the sector average" | yes ("a number phrase not listed") |
| lower-case bodies and credentials not listed | british institute of cleaning science, crown commercial service framework, disability confident leader, the local authority, eastvale council + academy trust, chartered institute | yes ("a lower-case body") |
| lower-case company names | tesco / co-op, "our work for eastvale" | yes (lower-case name) |
| possession verbs not listed | "We own ...", "We possess ...", "We maintain a QMS to the international standard" | yes (general "none of the listed words") |
| other wording | "shortlisted for the national cleaning awards" | yes (general) |
| **homoglyphs** (Cyrillic letter inside a listed word) | "certіfied", "hоld", "аccredited" | **only loosely** ("a non-English word"); see F1 |

The barrier for all of these is the same as for any `unsupported` claim: a named signer attests with a source note, and the sentence goes in the export header. Accepted risk per the brief.

## 3. No loosening: PASS
`git diff origin/main...HEAD -- app/`: rule 6 gains `and not t318_hard(sentence)` on the attestable branch (it can only turn `unsupported` into `unchecked`) and `or _hidden_fact(...)` on the "No claim covered the facts" check (it can only add `unchecked`). No other app code changed. The test edits make asserts stricter (t252/t316 now expect hard `unchecked`; the opinion test is deterministic). The over-cap test swaps number-word inputs for neutral words, which keeps its intent. The listed-uncited path is untouched.

## Follow-ups (non-blocking, board task recommended)
- F1 (low): mixed-script words. No honest English tender sentence has a Latin word with a Cyrillic or Greek letter in it, and injected document text could use one to dodge the verb and number lists. Cheap fix: in `t318_hard`, treat any non-ASCII letter inside an otherwise-Latin word (or NFKC plus a confusables skeleton before the word tests) as hard. Also name homoglyphs in the ADR known-risk list.
- F2 (low): add "own, possess, maintain, member(s) of, framework, shortlisted, award(s), authority, trust, institute, a third, a quarter, fortnight" to the deny-lists, or name them in the ADR known-risk list. Before merging any additions, re-run `eval.replay_t318` to check the honest cost.
- Note (honest cost, not security): the control "We will agree the cleaning schedule with you at the start." is hard `unchecked` (commitment clause). That is safe in direction.

Verdict: **PASS**. 0 of the earlier 23 are attestable, nothing is silent, the diff only tightens, and the remaining attestable classes are covered by the ADR known risk, with F1 as a low follow-up.
