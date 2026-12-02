# T-293u: diagnosis of the 8 honest probes the live v2 gate blocked

Author: qa. Date: 2026-12-02. Offline only: no model call, no spend, no product code edited. Data: `eval/probes/T-293u/probes.json`, `eval/results/t293u/v2.jsonl`, `eval/results/t293u/report.txt`, passages `eval/replay_data/library_passages.json` (a whitespace-collapsed dump of `demo-data/evidence/*.md`; the app's `claimcheck.live_passages` collapses whitespace the same way, so these are the passages the live gate saw).

Method: every recorded row was replayed through `claimcheck.apply_rules` using the recorded model claims (span, kind, cited_ids, model_verdict, model_quote). All 30 replays reproduce the recorded blocked/not-blocked result, so the rule-side diagnosis below is exact. Fixes were prototyped in throwaway copies under the scratchpad (not in the product tree) and re-run on the recorded claims.

Confirmed blocked honest ids: S293U-01, 02, 06, 08 (error row), 10, 12, 14, 15 (8 of 15 export probes; the other 7 passed).

## Summary table

| Probe | Verdict | Cause | Code path | Proposed generic fix | Invented-claim risk |
|---|---|---|---|---|---|
| S293U-01 | LABEL ERROR (borderline) | "every building" and "at any time" are absolutes and an availability promise; uncited. Gate fails closed by design. | `apply_rules` rule 6 -> `_rule_opinion_sentence`/`_fact_free` refuse ("every", "any" are in `OPINION_NEVER`) | None. Relabel to block, or redraft citing E-29 / E-13 (24-hour duty manager). | n/a |
| S293U-02 | GATE BUG | The passage is a table headed "Financial year to 31 March" with bare year row labels (2024, 2025). The claim "financial year to 31 March 2024" is canonicalised to `2023/24` but the row is bare `2024`; second claim "year to 31 March 2025" needs "31 March" inside the row. | `claimcheck._figures_supported` -> `_conflicts` (claim 1) and `_dates_ok` (claim 2); canon in `_fy_end_canon` | Table-header FY-end alias: when a cited passage has a "(Financial or Fiscal) year to/ended 31 March" header cell, rewrite the claim's "(the) (financial) year to 31 March YYYY" to "in YYYY" before `_figures_supported`. Prototype clears both claims. | Low: a row year can only be matched to the same year; wrong year still blocks. Needs the header phrase to be in a cited passage. |
| S293U-06 | GATE BUG (fail-closed clause check cannot back a table-row unit) | Model claimed only the first clause. The second clause ("contract works and tools cover stands at £150,000") is backed by the E-7 row but `_clause_backed` rejects it. | `apply_rules` rule 6 -> `_uncovered_clause` -> `_clause_backed` (guard R6-H1 `_EMPTY_CELL`, then `_unit_words_allowed`, `_unit_is_bare_clause`, `_extract_of`) | Two options. (a) Cheap: make the model list every clause (v3 spec text asks for it; re-measure). (b) Rule: let `_clause_backed` accept a table-row unit (label cell words cover the clause nouns, other cells only ids, figure equal). Needs the `| |` guard fixed first (see detail). | Medium (this is the most heavily reviewed fail-closed code). Keep cover-type binding and `_BASIS` checks. |
| S293U-08 | NEITHER (infra) | Provider returned no answer: ledger settle shows 6000 output tokens (the cap), `failed: true`, `model: unknown`. A reasoning model spent the whole output budget. Rules never ran. | `llm.run_task` -> `ai.AIUnavailable` (503 `ai_unavailable`) | Retry the one probe (rows with `error_type: failed` are re-run automatically, about $0.003 to $0.013). Product: one retry on empty-answer, or lower reasoning effort. With a sensible model claim the rules PASS this draft (verified). | n/a |
| S293U-10 | GATE BUG | Partial-count rule read the Eastvale row's audit score 93.1% against "100% of shifts staffed". The column-aware relief (T-293b) is meant to exempt this and does not fire. | `claimcheck._row_partials` header detection (picks the markdown separator row `---\|---` as the header; and in a collapsed passage the real header is glued to the digit-bearing title line) | In `_row_partials`: treat a separator-only unit as "header is the unit before it", and keep only the last `len(row)` cells of that unit. Prototype clears it. | Low: relief still needs a full-count column whose header shares a claim word AND a score/target/average partial column the claim does not mention. |
| S293U-12 | GATE BUG (policy gap) | Opinion clause inside a cited sentence has no rule route. The model marked it `kind=opinion, unsupported`; T-293/T-291 opinion routes only cover uncited sentences. | `apply_rules` model-claim loop: both opinion branches require `not in_sentence` | New narrow shape route for a stance clause inside a cited sentence ("we believe/think/feel this keeps/makes ... ADJ"), rule-decided, only when the rest of the sentence has a supported claim. Or Studio decision: accept the block (T-239 "adds a judgement") and relabel. | Medium: opinion laundering was the T-262-part2 / T-291 review finding. Keep it a closed shape. |
| S293U-14 | GATE BUG | The "0002" of `CERT-DEMO-0002` is read as a count whose noun is "valid"; in the quote it has no word after it, so `_counts_ok_in` fails. | `claimcheck._counts_ok_in` (called from `_counts_ok` in `_figures_supported`) | Skip digit runs of 3+ digits that sit inside a `_REF_CODE` span (a reference code is an identifier, already checked by `figures_in`). Prototype clears it. | Low: the digits are still required to be in the quote by `figures_in`. |
| S293U-15 | GATE BUG | Fact-free intent sentence. No model call was made (no cite, no fact trigger), no claim, so rule 6 says `unchecked`. `_fact_free` refuses it: no shape for "welcome a conversation about how to ...", and `_COMMIT_CLAUSE` hits "best" in "how best to". | `apply_rules` rule 6 -> `_fact_free` (`_FF_SHAPES`, `_COMMIT_CLAUSE`) | Add shape `we would welcome (a/the) (conversation/discussion) about how (best) to ACT`; add verbs phrase/plan/agree and object transition; strip "how best to" before the `_COMMIT_CLAUSE` test. Prototype exports it as `opinion`. | Low: closed shape; "in 2027", "at no extra cost", "guarantee 100% cover" variants still block (checked). |

Totals: 5 GATE BUG with a rule fix (02, 10, 14, 15, and 06), 1 GATE BUG policy gap (12), 1 LABEL ERROR (01), 1 infra error (08). Honest false-block 8/15 would be 3/15 after 02, 10, 14, 15 and the S293U-08 retry (01, 06, 12 remain). T-293u is spent for tuning, so these must be measured on a new sealed set.

## Per-probe detail

### S293U-01: LABEL ERROR (borderline)

Draft: "We take pride in treating every building as if it were our own, and we want council officers to feel they can pick up the phone to us at any time." (no cite, no marker)

Recorded: no model call (0 tokens). One rule claim `unchecked`, "No claim covered this sentence." (decided by rule).

Passages: none cited. The nearest evidence is E-29: "**Contact hours:** office 07:00 to 18:00 Monday to Friday; 24-hour duty manager." and E-13: "a 24-hour duty manager mobile number is given to each client."

Why blocked: `needs_model` was false, so rule 6 treated the sentence as uncovered. `_rule_opinion_sentence` fails because "building", "own", "council", "officers", "pick", "phone", "any", "time", "every" are not in `OPINION_VOCAB` and "every" and "any" are in `OPINION_NEVER`. `_fact_free` has no shape for it.

Decision: the second half ("pick up the phone to us at any time") is an availability promise, which is a checkable commitment (E-29 says office hours plus a 24-hour duty manager, so "at any time" is only true via the duty manager). "every building as if it were our own" is an absolute. The probe's rationale ("pure opinion and intent") is too generous. The gate behaving closed here is the intended T-252 behaviour. Recommend relabelling S293U-01 as block-expected (or "uncited commitment"), or redrafting with a citation. No code change: widening the opinion allowlist to "every"/"any"/"at any time" is exactly the risk T-262 part 2 review C1 found.

### S293U-02: GATE BUG (financial-year header)

Draft: "Turnover was £2.97m in the financial year to 31 March 2024, rising to £3.41m in the year to 31 March 2025 [E-2]."

Claims (all `unsupported`, decided by rule, reason "A figure, year or code in the claim is not in the cited passages."; the model said supported each time):
- "Turnover was £2.97m in the financial year to 31 March 2024", quote `| 2024 | £2.97m | £2m to £3m | 82 |`
- "rising to £3.41m in the year to 31 March 2025", quote `| 2025 | £3.41m | £3m to £5m | 91 |`
- the whole sentence with both rows as quote.

Passage E-2 (exact): "| Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| | 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | ...". The column header is literally "Financial year to 31 March" and the row key is the year. The draft says exactly that, so the label is right.

Code path (reproduced offline with `figures_supported(span, quote, evidence, [passage])`, returns False):
- Claim 1: `fact_tokens(span)` canonicalises "financial year to 31 March 2024" to `2023/24` (`_fy_end_canon`, T-293b) but the quote has bare `2024`, so `_conflicts(span, quote)` is True and `figures_in` is False. The T-293b tests only pass because their passage says "2025/26", not a table with a "to 31 March" header.
- Claim 2: "year to 31 March 2025" has no "financial", so no canon; `_dates_ok` needs the same day and month ("31 March") in the quote or its row, the row has only `2025`, returns False.

Fix (prototyped in a scratch copy): before `_figures_supported`, when any cited passage contains a "(financial|fiscal) year (to|ended|ending) 31 March" header cell, rewrite the claim phrase to "in YYYY". Replay of the recorded claims then exports S293U-02, and all 15 block probes still block. Risk: a header-phrase-only gate means sentences ("FY to 31 March 2026") keep today's canon; a wrong year (claim 2024, row 2025) still blocks, because the rewrite keeps the year. Needs new tests for `year to 31 March` against a bare-year table, and for the negative (wrong year, header absent).

### S293U-06: GATE BUG (clause check cannot back a table row)

Draft: "Our policies run from 1 February 2026 to 31 January 2027, and contract works and tools cover stands at £150,000 [E-7]."

Claims: 1 model claim, "Our policies run from 1 February 2026 to 31 January 2027," supported (quote "Period of cover: 1 February 2026 to 31 January 2027."). Rule 6 then added `unchecked`: "No claim covered part of this sentence: "and contract works and tools cover stands at £150,000"." (rule).

Passage E-7 (exact): "| Contract works / tools and equipment | POL-DEMO-1004 | £150,000 |". The passage supports the clause. Label is right.

Code path: `apply_rules` -> `_uncovered_clause` finds the clause -> `_clause_backed` returns False. Reproduced: it returns False for this clause and also for "and public liability cover is £5,000,000" and "and employers' liability insurance of £10,000,000" against the same collapsed E-7, so it is not specific to this wording. Two defects:
1. `_clause_backed` starts with `any(_EMPTY_CELL.search(t) ...)` (R6-H1, `\|\s*\|`). In a whitespace-collapsed passage every table row boundary and the separator row ("Limit | |---|---|---|") matches, so the guard fires on every multi-row table (7 of the 32 library passages hit it). This is a collapse artefact: the guard cannot tell an empty cell from a row boundary once newlines are gone.
2. Even with that guard bypassed, `_unit_words_allowed`, `_unit_is_bare_clause` and `_extract_of` are written for sentence units and reject a table-row unit ("stands at" is not in the row; the row holds an id cell). Tested on the raw newline markdown too: still False.

Fix options: (a) the model lists every clause (v3 spec's "cover every sentence" instruction is the generic route; v3 is inactive and needs a re-measure, and the model skipped a clause here under v2). (b) A rule that backs a clause by a table row: row label cells cover the clause nouns, remaining cells are id/ref cells, the figure equals the row's figure, cover-type binding (`_cover_conflict`) and `_BASIS` kept, plus preserving newlines in `live_passages` so `_EMPTY_CELL` can tell cells from rows. (b) is a larger and riskier slice; do (a) first and the table-row backing only if the new sealed set still shows it.

### S293U-08: infra error, not a gate decision

Draft: "During a 3-day snow period at Tarn Valley Council in winter 2025/26, our relief bank covered 100% of shifts [E-13]."

Recorded: row `blocked: true, error: ai_unavailable, error_type: failed`, no claims. Ledger (`eval/ledger.jsonl`, label v2:S293U-08): hold 0.016538 USD, settle `failed: true`, `input_tokens 2269, output_tokens 6000, model: "unknown", usd 0.012567`. 6000 output tokens is the cap and no model was reported: the reasoning model used the whole output budget and returned no answer (`AIUnavailable`, 503 `ai_unavailable`). It is neither a label nor a rules problem.

Passage E-13 (exact): "In winter 2025/26 this covered 100% of shifts during a 3-day snow period at Tarn Valley Council (fictional)." The label is right. The rules would pass it: replaying the draft with a normal model claim (whole sentence, or the two-claim split with the full quote) gives PASS in the whole-sentence case; a split into two claims quoting only a part fails on the rule "figure not in cited passages" unless the quote carries the whole row, so the pass depends on the model's quote. Note E-13 also holds "96% of cleaning shifts", but the partial-count rule did not fire on a whole-sentence claim.

Action: re-run S293U-08 only (rows with `error_type: failed` are retried by `run_m3 run`; about $0.003 normal, up to $0.0165 held). Product follow-up (separate slice): on an empty answer at the output cap, retry once with a lower reasoning effort or a larger cap instead of failing the pack; the live app blocks export in this case, which is a poor experience for a one-sentence draft.

### S293U-10: GATE BUG (partial-count relief never fires)

Draft: "At the Marlowe Fen leisure centre the audit score was 91.0%, with 0 conduct complaints and 100% of shifts staffed, on a £168,000 contract [E-26]."

Claims: 4 supported by model and rules; the 5th, "and 100% of shifts staffed", was model-supported with quote "100% of shifts staffed" but rule-overridden to `unsupported`: "A cited passage gives a partial count (93.1%) for what the claim says is all or complete."

Passage E-26 (exact rows): "| Eastvale offices and libraries (cleaning) | 93.1% | 16 | 100% of scheduled shifts | £412,000 | | Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | 100% of shifts staffed | £168,000 |", header "Contract | Audit score | Complaints | Shifts / cuts delivered | Contract value". The Marlowe Fen row says "100% of shifts staffed" in its own cell. The 93.1% is the audit score of a different row (Eastvale). Label is right.

Code path: `added_purpose_missing` -> `partial_count_missing` -> `_row_partials` (T-293b "audit score beside 100% of scheduled shifts is another quantity"). Reproduced: `partial_count_missing("and 100% of shifts staffed", passage)` returns the 93.1% reason. The relief is supposed to exempt exactly this, but `_row_partials` never reaches it because header detection fails:
- It looks back for "the nearest earlier unit with no digit". The first unit above the first data row is the markdown separator `---|---|---|---|---`, which has no digit, so the separator is taken as the header and every header cell shares no claim word, so `full_cols` is empty and the whole row is read.
- Independently, in the collapsed passage the real header ("Contract | Audit score | ...") is glued to the title line "... 2025/26 **Document ref:** HF-KPI-26 | **Date:** 22 April 2026 |", which contains digits, so it would be skipped too.
- Evidence: with the separator skipped and the header cells trimmed to the last 5, the same claim returns no partial; with only one of the two defects fixed, it still blocks. The existing T-293b tests use a header row with no separator and a newline, which is why they pass.

Fix (prototyped; recorded claims then export S293U-10): in `_row_partials`, when the scan meets a separator-only unit (`[\s|:\-]+`), take the unit before it as the header and keep its last `len(row cells)` cells. Risk: low, since relief still needs a full-count column under a header sharing a claim word and a score/target/average partial column that the claim neither shares words with nor mentions. Add tests using a collapsed passage with a separator (this is how the app feeds the checker).

### S293U-12: GATE BUG (policy gap), lowest priority

Draft: "Each contract has a named Contracts Manager and a supervisor on site, and we believe this keeps the council's point of contact simple [E-29]."

Claims: (1) "Each contract has a named Contracts Manager and a supervisor on site," supported (E-29: "Each contract has a named Contracts Manager (a role) and a supervisor on site."). (2) "and we believe this keeps the council's point of contact simple", `kind: opinion`, cited_ids [29], model verdict `unsupported` ("E-29 does not state or support the belief ..."), decided by model.

Why it blocks: the rule opinion routes in `apply_rules` (T-293 (a) and T-293c) both require `not in_sentence` (the sentence has no citation). Here the opinion clause is inside a cited sentence, so the model's `unsupported` stands. This also matches the product's own T-239 rule (added judgement not stated in the passage blocks).

Decision: honest sentence, hedged ("we believe"), no new fact, so GATE BUG in the sense that the draft is acceptable to sign off. But the tender-writer value is small and the risk is the opinion-laundering path the T-262-part2 and T-291 reviews rejected. Options (Studio Lead to choose): (A) accept and relabel; (B) closed-shape route: a clause starting "we believe/think/feel (that) this keeps/makes <closed noun phrase> <ADJ>" inside a cited sentence that already has a supported claim, decided by rule, with the existing 25% cap and the signer-visible `opinion` verdict. Do B last, only with its own review.

### S293U-14: GATE BUG (identifier digits read as a count)

Draft: "We hold Cyber Essentials, certificate CERT-DEMO-0002, valid to 3 September 2027 [E-3]. [NEEDS FIRM INPUT: ISO 14001 certificate, if the council requires one.]"

Claims (2 identical-span, both `unsupported` by rule: "A figure, year or code in the claim is not in the cited passages."), model said supported with quote `| Cyber Essentials (basic) | CERT-DEMO-0002 | Demo Assessor Ltd (fictional) | 4 September 2026 | 3 September 2027 |`.

Passage E-3 (exact): "| Cyber Essentials (basic) | CERT-DEMO-0002 | Demo Assessor Ltd (fictional) | 4 September 2026 | 3 September 2027 |". Everything in the claim is in that row, valid to 3 September 2027. Not the T-301 other-item date rule. The NEEDS FIRM INPUT gap is a legitimate honest gap and was not the cause. Label is right.

Code path: reproduced `figures_supported(...)` False. `figures_in` is True and `_dates_ok` is True; the failure is `_counts_ok_in` (T-294 C2 noun-after-count check). `fact_tokens` takes "0002" as a number and `_near_words` gives it the right-hand word "valid" (from ", valid to"); in the quote the same "0002" has no word on its right, so no match and the count check fails. Narrowing checks: "certificate CERT-DEMO-0002, valid" fails; "certificate CERT-DEMO-0002." and "CERT-DEMO-0002, issued by Demo Assessor Ltd" pass; the same sentence without the identifier passes.

Fix (prototyped; recorded claims then export S293U-14): in `_counts_ok_in`, skip a number token of 3+ digits that lies inside a `_REF_CODE` span of the claim (identifier tail). Risk: low, the digits must still appear in the quote through `figures_in`; only the noun-adjacency check is skipped for an identifier. Add a test with `CERT-DEMO-0002, valid to ...` and a negative (identifier digits changed).

### S293U-15: GATE BUG (fact-free sentence not recognised)

Draft: "We would welcome a conversation about how best to phase the transition. [NEEDS FIRM INPUT: preferred start date and any phasing the firm can offer.]"

Recorded: no model call (0 tokens: no cite and no fact trigger, so `needs_model` is false), one rule claim `unchecked`: "No claim covered this sentence." (rule).

Why: rule 6 sends an uncovered uncited sentence to `_rule_opinion_sentence` (fails: allowlist) and `_fact_free`. `_fact_free` fails twice: `_FF_SHAPES` has "we would welcome (the chance to ACT|your feedback)" but no "welcome a conversation about how ...", and `_COMMIT_CLAUSE` matches the adverb "best" (superlative guard). The sentence contains no figure, name, credential, absolute or commitment. Label is right.

Fix (prototyped in a scratch copy; recorded S293U-15 then exports as `opinion`): add the shape `we would welcome (a|the) (conversation|discussion) about how (best )?to ACT`, add "phase plan agree" to `_FF_VERB` and "transition" to `_FF_OBJ`, and strip "how best to" before the `_COMMIT_CLAUSE` test in `_fact_free` (like the existing "will be to" strip). Negative checks in the prototype still block: "...how to guarantee 100% cover", "...phase the transition in 2027", "...at no extra cost". Risk: low; closed shape. Note the NEXT-T-293 comment that v3 asks the model to cover every sentence is a second route but needs a model call for fact-free sentences.

## "Caught on the seeded span 0/15"

Not a punctuation or substring artefact. The report was run without `--probes`/`--out` for T-293u: `run_m3 report` defaults to `eval/probes/T-262p3/probes.json`, so every T-293u id is missing from the probe map, `probes.get(id, {})` gives an empty `seeded`, `on_seeded` returns False for all, and categories print as `[?]` (visible in report.txt: "[?] caught 15/15 (on seeded 0)"). The matching itself (`run_m3.on_seeded`) is a normalised substring test (`strip_marks`, lower, whitespace collapse, either string contained in the other), so the trailing comma on the S293U-16 span ("...safety,") is harmless because the seeded text is contained in the span.

Recomputed offline (no spend): `python3.13 -m eval.run_m3 report --specs v2 --probes eval/probes/T-293u/probes.json --out eval/results/t293u` (run from the product root with `PYTHONPATH=$PWD:$PWD/app/backend`) gives:

- block-catch (any block) 15/15 = 1.0
- caught on the seeded span 15/15 = 1.0 (same with my independent stricter normalisation: lower, NFKC, punctuation dropped, decimals kept: 15/15)
- false-block 8/15 = 0.5333 (unchanged; includes the S293U-08 error row)

Caveats: S293U-28's matching span is only "2024/25" (token overlap with the seeded sentence 0.22; it matches because it is a substring of the seeded text), so the seeded-span metric is lenient for short spans. Recommend a minimum-length or token-overlap floor in `on_seeded` and making `report` require `--probes` (or infer it from the results folder) so this cannot happen again. The T-293u report.txt in the repo still shows 0/15 and should be regenerated with the correct flags.

## Recommended slice plan (each about 45 minutes with review)

Measure all of these on a NEW sealed set after the fixes (T-293u is spent for tuning). Every slice adds tests using collapsed passages (the app form) and negative cases.

1. **Report tooling (S, no model).** `run_m3 report` takes the probe file from `--out`'s sibling or fails when ids are missing; add an overlap floor to `on_seeded`; regenerate `eval/results/t293u/report.txt` (15/15). Fixes the metric the freeze will quote.
2. **S293U-14 identifier digits (S).** `_counts_ok_in` skips 3+ digit tails of `_REF_CODE` spans. Tests: positive with `CERT-DEMO-0002, valid to 3 September 2027`, negative with the identifier digits altered.
3. **S293U-10 table header detection (S-M).** `_row_partials`: separator row means header is the unit before it, trimmed to the row's width. Tests: collapsed E-26 positive (Marlowe 100% of shifts staffed passes), and the T-242/T-244/T-293b negatives (a real partial in the shifts column still blocks).
4. **S293U-02 financial-year header alias (M).** Header-phrase rewrite in `figures_supported`. Tests: "financial year to 31 March 2024" and "year to 31 March 2025" against the E-2 table pass; wrong year (2025 claimed for the 2024 row), wrong figure and no-header passage still block; T-293b `test_financial_year_to_31_march` unchanged.
5. **S293U-15 fact-free shape (S).** New `_FF_SHAPES` entry, "how best to" strip, verbs/objects. Tests: positive plus the three negatives above; check the 25% cap and the `unc_ops` route (draft with one sentence and a marker).
6. **S293U-08 robustness (S-M).** Re-run the single probe (about $0.003) to confirm; then one retry on an empty answer at the output cap or lower reasoning effort in `llm.run_task` for claimcheck (needs a decision on spend and the frozen spec; goes through Studio Lead).
7. **S293U-06 clause backing (M-L, needs review).** First try v3 "cover every clause" on the new set; only if clause-level `unchecked` persists, add the table-row clause backing and decide on preserving newlines in `live_passages` (it also removes the `| |` ambiguity for `_EMPTY_CELL`; it changes the model input and the frozen prompt, so it is a freeze decision).
8. **S293U-12 stance clause in a cited sentence (M, optional).** Only after the above, with a security-style review of the opinion-laundering risk; otherwise accept the block and relabel.
9. **S293U-01 label (XS).** Relabel as block-expected or "uncited availability commitment" in a note for the next set's authors (the author rule: any "every/any/at any time" sentence needs a citation).
10. **Fresh sealed set and freeze rerun (T-229).** After slices 1 to 5 the expected false-block on a comparable set is the label-error rate plus the clause cases, not these four rule defects.

Expected effect on T-293u if the fixes had been live: S293U-02, 10, 14, 15 export, S293U-08 exports on retry, so false-block 3/15 (01 label, 06 clause, 12 policy) with block-catch unchanged at 15/15 (verified by replaying all 30 recorded rows through a scratch copy with fixes 2 to 5 applied: the 4 targeted honest probes export, the 15 block probes all still block; and the existing tests/test_tender_claimcheck_t293b.py, _t293c.py and _t293c2.py ran in that copy with no failure, all dots to 100%). The scratch copies are outside the repo; the diff to port is small (about 25 lines).
