# Review: p/sme-council-tender-drafting/T-291 (rule-set `opinion` verdict)

- Head `34d51063` against `origin/main`. This was a read-only review and no product code was changed. Probes ran in the read-only worktree with `python3.13`, using scratch scripts outside the repo.
- The bar is reviews/T-262-part2-review.md (C1-C3, findings 7-9).

## Verdict: CHANGES

The design is right, and almost all of it holds:
- The verdict is an allowlist.
- A model `unsupported` or `contradicted` verdict is never upgraded.
- The span must cover the whole sentence.
- There is a cap.
- The signer sees the opinion sentences.
- No verdict consumer was missed.

All 43 probes from the earlier review still block, alone and inside a cited draft, with model verdict `supported` and `unsupported`. I confirmed this by re-running them myself. The targeted tests pass (t291, t262p2, t252).

Two gaps still let content that cannot be checked reach the exported Word file without being marked. Both are cheap to fix.

## Critical issues

### C1. "Span covers the whole sentence" compares words only, so symbols outside the span are exported and the signer never sees them (claimcheck.py, T-291 candidate test; routes/tender.py coverage `opinions`)

`_words_of(span) == _words_of(draft[sx:sy])` compares only `\w+` tokens. `_opinion_words_ok` runs on the span alone, so any non-word character in the sentence but outside the span is never inspected.

Each probe below is a draft of 4 cited supported sentences plus the probe sentence. The model claim is `kind=opinion`, verdict `supported`, and its span is "We care about quality" or "We care about quality.".

| Sentence in the draft | Result |
|---|---|
| `We care about quality ★★★★★.` | **EXPORTS** (opinion) |
| `★★★★★ We care about quality.` | **EXPORTS** |
| `We care about quality 🏆.` | **EXPORTS** |
| `We care about quality ✓.` / `®.` / `™.` / `→ 💯.` | **EXPORTS** |
| `We care about quality £££.` / `– £/hr.` | blocks (rule 6 fact trigger) |
| `№ ½`, `⅝`, `①`, `²` | blocks (these characters count as word characters) |

A five-star rating, a trophy, ® or a tick is an implied factual claim: a rating, an award, a registered mark. This is the class C1 of the earlier review was about.

The coverage route makes it worse. It lists `oc.span`, not the sentence, so the signer reads "We care about quality" while the Word file says "★★★★★ We care about quality.".

**Fix:**
1. Run the allowlist on the whole sentence, not only the span. Add `_opinion_words_ok(draft[sx:sy])` to the candidate condition, or compare `strip_marks(span)` with the sentence after removing only whitespace and a final `.!`.
2. In `coverage`, return the sentence text (or both the sentence and the span).
3. Add the probes above as tests.

### C2. The allowlist lets through claims about what clients and customers think, which the branch's own test says must block (claimcheck.py `OPINION_VOCAB`)

`test_arguably_opinion_rows_block` asserts that "Our clients rate us highly." blocks. These sentences all export as `opinion` in a cited draft:
- "Our clients value our work."
- "Our clients are very proud of our work."
- "Our customers believe in our service."
- "Our customers value our high standards."

Each one states a fact about a third party's view. That is a testimonial claim, which an evaluator can score and which can be checked against feedback evidence. It is not the firm's own value statement.

Some lesser cases from the same vocabulary also export. They are weakly factual and noted for completeness: "Our team work with the clients.", "Our people work in the service of our clients.", "We are the team.".

**Fix:** only the firm may be the subject. Either:
- drop `clients`, `customers` and `people` from `OPINION_VOCAB`, or
- require the first word to be `we`/`our`, and when it is `our`, require the next word to be one of approach/work/service/team/standards/quality.

Add the four sentences above as blocking tests. A cheap extra guard: refuse any sentence where `clients` or `customers` comes before a value predicate.

## Suggestions (non-blocking)

1. **Repeated sentences game the cap.** `sentences` counts each opinion sentence once, at its first occurrence, but `n_sent` counts every occurrence.
   - Example: 1 cited sentence, "We care about quality." eight times, and one other opinion sentence. That gives n_sent 10 and a limit of 2, so 9 of the 10 sentences are opinions and the draft exports.
   - Impact is low because only allowlisted text gets through, but the "≤25%" in EVAL.md is not what the code does.
   - Fix: count every covered occurrence of a candidate sentence in the numerator, or leave verbatim repeats out of `n_sent`.
2. **The gate trusts a stored `opinion` verdict.** Risk is low today. `claims.verdict` is written only by `claimcheck.store_check` from `apply_rules` output, no route writes or patches claims, and every query is tenant-scoped.
   - For defence in depth, add `decided_by` to `GateClaim` (export.py:93 already has the row) and accept `opinion` only when `decided_by == "rule"`.
   - Also consider a DB check constraint on the verdict values.
3. **Missing backend tests.**
   - `test_gate_does_not_block_opinion_but_blocks_unknown_verdicts` tests only `cc.blocking`, despite its name. Add a `gate.export_allowed` test where an `opinion` claim passes and `bogus` blocks.
   - Add a route test that `/packs/{id}/coverage` returns `opinions` and that store_check sets `checked_ok`.
   - Frontend tests cover only rendering.
4. **The EVAL amendment is accurate except for one word.**
   - It says the `eval.replay_checker` JSON is "byte-identical to main". It is not, because the branch adds an `opinion_verdicts` key to each E2 row. Everything except that key is identical. I re-ran this: E2 flags 367/331/239, zero-flag drafts 0/0/1, opinion_verdicts 0/0/0.
   - `replay_fallback --show` output is byte-identical.
   - Suggested wording: "identical apart from the new `opinion_verdicts` key".
   - Note: the `br_out.checker.json` in the scratchpad has no `opinion_verdicts` key, so it was not produced by head `34d51063`.
5. **Sign-off and the Word file** (NEXT item 2, agreed): the coverage copy says "You confirm them when you sign off", but nothing asks for that. A tick per opinion, or naming them in the sign-off statement, would make it real. An opinion list in the export audit appendix (if there is one) would help too.
6. **Coverage route:** it adds one query per requirement to a loop that already runs two per requirement. One grouped query per pack would remove the N+1. Minor at tender sizes.
7. `eval/t231_routes.py:68` still treats `opinion` as a flag (`!= "supported"`). It is a historical script, so this is harmless, but it is worth a comment.
8. `eval/score.py` A6a counts only unsupported and contradicted as caught, so an invented seeded claim that is turned into `opinion` scores as a miss. That is the right direction.

## Pre-existing, not caused by this branch (log as a hurdle)

On main too, "We hold ISO 9001 [E-1] and we are insured." with a supported claim on "We hold ISO 9001 [E-1]" only exports, with no partial-clause flag. A longer tail ("...and we are fully insured for all sites") is flagged. The partial-clause check (T-262 part 1) misses short clauses. This is a separate task.

## What held (evidence)

- The 43 probes block in every combination (test file plus my re-run).
- C2: a model `unsupported` or `contradicted` opinion stays blocking.
- Split spans do not launder. Gap markers and cited sentences are never opinions.
- `kind=factual` never becomes `opinion`.
- Homoglyphs are refused: Cyrillic `а`, fullwidth letters, ZWSP, soft hyphen and a trailing ZWSP all block.
- "We are proud of our 24/7 cover." blocks.
- Multi-sentence spans, sentences split by headings and "We are proud. We are insured." all block.
- The cap blocks 3 opinions in 5 sentences.
- The has-cited rule blocks a draft that is only opinions.
- With 8 headings or 8 gap markers as padding, the cap still blocks, because headings merge into one rule-6 `unchecked` sentence and gap markers block.
- Every verdict consumer handles `opinion`:
  - backend: gate.py:117, `blocking()`, store_check, pack_checked, export via the gate
  - frontend: the VERDICT label, `BLOCKING` for the unresolved count, the row and mark colours, the coverage list
  - eval: the replay_checker and replay_sheet scorers, score_probes
- Earlier findings R1, R2 and R3 (comment, docstring, import order) are fixed.
- `NBSP` between words is fine.

## Probe scripts (scratch, not committed)

- `/tmp/claude-0/-home-user-ai-product-studio/1ba5be1b-e378-5329-ab15-b01725384fda/scratchpad/rv291/probe.py`
- `/tmp/claude-0/-home-user-ai-product-studio/1ba5be1b-e378-5329-ab15-b01725384fda/scratchpad/rv291/probe2.py`
- Run each as `python3.13 <script> <backend dir>`.
