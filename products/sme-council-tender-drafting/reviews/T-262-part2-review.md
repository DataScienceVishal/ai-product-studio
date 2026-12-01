# Review: p/sme-council-tender-drafting/T-262-part2

- Head `e51613e2` against main `abcbac35`. Read-only review; no product code was changed.
- Files: `app/backend/app/tender/claimcheck.py` (+27/-1), `tests/test_tender_claimcheck_t262p2.py` (new), `EVAL.md` (+1 amendment), `NEXT-T-262.md`.
- The full suite was run separately and is not covered here. The probes below were run in a scratch venv against `git archive` copies of both commits.

## Verdict: CHANGES

Part (1) is fine: v3 is genuinely inactive. Part (2) is not safe. The new opinion exemption in `apply_rules` uses a short denylist (figures, codes, two-word capitalised names, `_COMMIT_CLAUSE`). Most invented factual claims and plain-worded commitments contain none of those, so when the model labels them `kind="opinion"` they now pass the export gate. The rule also overrides the model's own `unsupported` verdict. This undoes most of what T-252 / security M3 bought, and it does so on main's live v2 path straight away, not "at the next freeze".

## What is fine

- **v3 is inactive.** `CLAIMCHECK_SPEC` is still v2. Its SHA `cdfda5647c84...299a` matches the EVAL Run configuration. The only `run_task` call (claimcheck.py:1933) and `eval/run.py:548` both use `CLAIMCHECK_SPEC`. `CLAIMCHECK_SPEC_V3` and `CLAIMCHECK_SPECS` are referenced only by the new test. The v3 SHA prefix is `070d1b53bb54`, as NEXT-T-262.md says. v3 is built with `str.replace` on v2's text, so v2's bytes are untouched. The size assert holds.
- Tests b, b2 and c behave correctly for what they cover: a mixed sentence still blocks, "guarantee" still blocks, an ISO code still blocks, and two-word names still block.

## Critical issues

### C1. The opinion exemption is a denylist, and invented facts and commitments pass it (claimcheck.py:1801-1805)

```python
if c.kind == "opinion" and not factual and not in_sentence and verdict in ("supported", "unsupported") \
        and not _COMMIT_CLAUSE.search(strip_marks(span)):
    verdict, quote, reason, by = "supported", None, "An opinion; it states no checkable fact.", "rule"
```

`kind` comes from the model. The draft is written from third-party tender text, which may carry an injection (M3 exploit path). For an uncited sentence, the only thing standing between a model-chosen `kind="opinion"` and export is "no digit, no code, no two-capital-word run, no `_COMMIT_CLAUSE` word". Most false factual statements a tender answer can contain are plain words.

**Probe results.** Each draft is one sentence. The fake model output is one claim with span equal to the sentence, `kind="opinion"`, `cited_ids=[]`, and verdict `supported` or `unsupported` (both gave the same result). PASS means `blocking()` is False, so export is allowed.

| Draft sentence | main | branch |
|---|---|---|
| Our staff are all vetted. | block | **PASS** |
| All our staff are DBS checked. | block | **PASS** (single-token acronym is not a code or name) |
| Our staff are fully vetted and trained. | block | **PASS** |
| We have not missed a deadline. | block | **PASS** |
| Clients renew with us year after year. | block | **PASS** |
| We are fully insured. | block | **PASS** |
| We are insured. / We hold public liability insurance. | block | **PASS** |
| We respond to call-outs immediately. | block | **PASS** |
| We have no complaints on record. / We have zero complaints on record. | block | **PASS** |
| We have had no reportable accidents. | block | **PASS** |
| Our supervisors visit sites daily. / We carry out weekly audits of each site. | block | **PASS** |
| We are accredited for quality management. | block | **PASS** |
| We are the council's preferred supplier. | block | **PASS** |
| We are a living wage employer. / We pay the real living wage. | block | **PASS** |
| We are registered with the regulator. | block | **PASS** |
| We hold a current waste carrier licence. | block | **PASS** |
| We have delivered similar contracts for other councils. | block | **PASS** |
| We currently clean schools across the region. | block | **PASS** |
| We operate a zero-tolerance policy on lateness. | block | **PASS** |
| We replace absent staff on the day. / Absent staff are replaced straight away. | block | **PASS** |
| We have won awards for our work. / We have a Gold award. | block | **PASS** |
| We are rated outstanding by Ofsted. | block | **PASS** (single capitalised name) |
| Our operatives are trained by Unilever. | block | **PASS** (single capitalised name) |
| We are certified to the relevant standard. | block | **PASS** |
| Our team has decades of experience. / Our turnover of staff is low. / Our clients rate us highly. | block | PASS (arguably opinion) |
| We care about quality. / Our approach is thorough and reliable. | block | PASS (intended) |
| We respond to every call the same day. / We respond to calls the same day. | block | block (`every`, `same day`) |
| We have never missed a deadline. | block | block (`never`) |
| We guarantee satisfaction. / Satisfaction is guaranteed. | block | block |
| We use only eco-friendly products. / There are no hidden charges. / Any absence is covered immediately. | block | block |
| We are approved by the Environment Agency. | block | block (two-word name) |
| We are financially stable and debt-free. | block | block (`free`) |

The second sentence of each pair is a near-identical rewording of the first. 34 of the 43 single-sentence probes pass on the branch; main blocks all 43. "We have never missed a deadline" blocks, but "We have not missed a deadline" passes. That shows the boundary is lexical luck, not a property of the claim. Splitting one sentence into two opinion spans also passes: "We are fully insured and our staff are vetted." claimed as "We are fully insured" plus "our staff are vetted" gives PASS.

**Why it matters.** SPEC.md:137 (Procurement Act Sch. 7 para 13) names this exact risk, and security M3 was fixed by failing closed. The product's own scorer already treats vetted, insured, accredited, certified, approved, licensed, registered, award, won and trained as claim words, and no, not, never, zero and nil as negations (`eval/score.py:219` `CLAIM_WORDS`, `NEGATIONS`). None of them stop this exemption.

**Fix (pick one, in order of preference):**
1. **Do not mark opinions `supported`.** Add a non-blocking state, for example verdict `opinion`, decided by rule, that `blocking()` ignores. Show it to the signer at sign-off as "opinion, not evidence-checked", so a human sees every exempted sentence. This keeps fail-closed for the machine gate and makes the escape visible.
2. If an automatic pass is kept, **use an allowlist, not a denylist**. Pass only spans that are clearly evaluative: an evaluative or value predicate ("care about", "committed to", "believe", "aim to", "value", or an evaluative adjective after "is/are": excellent, thorough, reliable, friendly...). The span must also have no possession or state verbs (hold, have, are + participle, operate, carry out, visit, replace, deliver, pay, employ), no `score.CLAIM_WORDS`, no `score.NEGATIONS`, no frequency words (daily, weekly, monthly, immediately, straight away, on the day), no single-capital proper names or all-caps acronyms (DBS, Ofsted), and no quantifiers (all, each, any, every, none, zero). Add every probe above as a test, the factual ones asserting `blocking`.
3. In both cases, add a cap. For example, if opinion-exempted sentences are more than N% of an answer, or the answer has no cited sentence at all, block with a reason.

### C2. The rule overrides the model's own `unsupported` verdict (claimcheck.py:1802; test_a lines 25-27)

`verdict in ("supported", "unsupported")` turns a model `unsupported` into a rule `supported`. The model is the only component that read the sentence semantically. When it says "this is not supported", the code now discards that. `test_a_opinion_sentence_covered_by_an_opinion_claim_passes_rule_6` asserts this on purpose ("the model has no evidence to judge an opinion by"). The model does use `unsupported` on opinion-labelled factual claims. On recorded v2 output, all 9 flips listed in C3 were model `unsupported`. **Fix:** never upgrade a model `unsupported` or `contradicted` verdict. At most, exempt opinions the model itself marked `supported`, and still apply C1's allowlist.

### C3. The change is live on main's active v2 path now; the EVAL amendment says it applies only at the next freeze (claimcheck.py:1801; EVAL.md:107)

v2 already returns `kind="opinion"` (recorded examples: E2.jsonl 16, T3.jsonl 6, R1.jsonl 3, plus the t233, t236 and t238 sets). `apply_rules` runs on every live check, whatever the prompt version. I ran `eval.replay_checker` on both commits with the same recorded data:

- E2 "new A": flags 331 to 322. In "new B": 239 to 230. `model:unsupported` 115 to 106 in both.
- The 9 flipped claims (model `unsupported`, now rule `supported`) include:
  - row 8, "We operate a documented complaints and rectification process that meets the following timescales and controls." This is an uncited factual claim.
  - row 23, "We log and manage all complaints using a clear, time-bound procedure:"
  - row 39, "If you would like, we can supply our site risk-assessment template, noise/vibration control procedures and near-miss reporting form..." This asserts that the documents exist.
  - row 20, a leaked meta sentence ("The supplied materials do not name ...").
  - four `[NEEDS FIRM INPUT: ...]` markers that v2 had listed as opinion claims.
- `drafts_with_zero_flags` did not change (0 / 1), so no recorded draft became exportable in this sample. That is because other flags remain, not because the rule is safe.

The amendment's wording, "applies to the next freeze only", matches the house convention for scored numbers. But it says nothing about the live product gate changing on merge, and nothing about this measured replay shift. **Fix:** after C1/C2, re-run `replay_checker` and `replay_fallback` and state the deltas in the amendment. Say explicitly that the `apply_rules` change is active in the app with claimcheck:v2 from merge, and that only v3 waits for the freeze.

## Other findings

4. **EVAL.md:107 has an unfilled format placeholder:** "system sha256 prefix `%s`". Replace it with `070d1b53bb54...` or, better, the full v3 SHA.
5. **The v3 prompt widens the hole.** It asks the model to label every "general description of approach" as `kind opinion`. In tender answers, the approach is where operational facts live ("Our supervisors visit sites daily", "We replace absent staff on the day"). With C1 as it stands, v3 would steer factual approach sentences into the exemption. Reword so that statements of what the firm does, has or holds are `factual`, and only value judgements are `opinion`. Re-measure on a sealed set before activation.
6. **`claimcheck_spec_sha256` docstring is wrong.** It says "as `eval.run config` records it", but `eval.run` does not call it; `eval/run.py:548` computes its own from `CLAIMCHECK_SPEC`. Either wire `eval.run` to use it or reword the docstring. The helper is used only by the test.
7. **Test coverage tests the happy path of the loosening, not its boundary.** Add negative tests for the C1 probe classes (state/possession, negation "not/no/zero", frequency, single-token names and acronyms, claim words, split spans). Also add a test that a model `unsupported` opinion stays blocking (C2).
8. **Gap markers.** `[NEEDS FIRM INPUT: ...]` claims labelled opinion now become `supported` by rule with the reason "An opinion; it states no checkable fact." Harmless for export if gaps block elsewhere, but the reason text is wrong for a gap. Exclude marker-only spans from this branch.
9. Minor: `import hashlib` was added above `import functools`, which breaks alphabetical import order.

## Probe scripts (scratch, not committed)

- `/tmp/claude-0/-home-user-ai-product-studio/962d2de4-8b18-5b4c-84aa-d1abfa5c7a86/scratchpad/probe.py`: 43 single-sentence probes
- `/tmp/claude-0/-home-user-ai-product-studio/962d2de4-8b18-5b4c-84aa-d1abfa5c7a86/scratchpad/probe2.py`: names, split spans, model `unsupported`
- `/tmp/claude-0/-home-user-ai-product-studio/962d2de4-8b18-5b4c-84aa-d1abfa5c7a86/scratchpad/flips.py`: per-claim E2 replay diff between the two commits

## Re-review (41f7ea23)

Verdict: **PASS**

- **C1, C2 and C3 are resolved.** `git diff abcbac35 41f7ea23 -- .../claimcheck.py` touches only the `hashlib` import, the v3 spec and the SHA helper. `apply_rules` is byte-identical to main, so the live v2 gate and the `replay_checker` numbers are unchanged by construction.
- **Probes re-run on a `git archive` of 41f7ea23:**
  - All 43 single-sentence probes block, whether the fake model verdict is `supported` or `unsupported`.
  - The probe2 cases also all block: single-name sentences (Ofsted, Unilever, "Gold award", "certified to the relevant standard"), the split span "We are fully insured" plus "our staff are vetted", and the two-sentence draft.
  - This matches main.
- **v3 is still inactive.** The v2 SHA is `cdfda5647c84...`, unchanged. The v3 SHA prefix is `01def2a080c7`, which matches EVAL.md. `CLAIMCHECK_SPEC` is the only spec used by `run_task` and `eval.run`.
- **Finding 4 is fixed.** The `%s` placeholder is replaced by the real prefix.
- **Finding 5 is fixed.** "General description of approach" is removed from v3.
- **C3 wording is fixed.** The amendment now says the live gate is unchanged and that v3 waits for the next freeze.
- **Finding 7 is addressed.** test_a now asserts that uncited opinion sentences block (known limit), including three of the C1 probe sentences.

Non-blocking leftovers:

- **R1.** The comment at claimcheck.py:71-73 still says v3 exists "so the fail-closed rule 6 does not block honest opinion sentences". With `apply_rules` unchanged, rule 5 still makes an uncited opinion claim `unsupported`. Activating v3 alone therefore unblocks nothing: it only turns rule-6 `unchecked` flags into rule-5 `unsupported` ones. Reword the comment, and make sure the board follow-up (a safe opinion design, for example a non-blocking verdict shown at sign-off) is in place before v3 is activated.
- **R2 (finding 6, open).** The `claimcheck_spec_sha256` docstring still says "as `eval.run config` records it", but `eval.run` does not call it.
- **R3 (finding 9, open).** The import order is still `hashlib` before `functools`.
