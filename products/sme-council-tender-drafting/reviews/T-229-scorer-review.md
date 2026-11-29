# Review: T-229 step 1, A4 scorer amendment (branch p/sme-council-tender-drafting/T-229-scorer, head f209164)

Reviewer, 2026-11-29. Diff against origin/main: `eval/score.py`, `app/tender/draft.py`, `tests/test_tender_score_t229.py`, EVAL.md (one dated Amendments line), NEXT.md, `reviews/T-229-scorer-amendment.md`, `state/BOARD.md`.

## Verdict: CHANGES

Two required changes, both small. The multi-id parser use, the marker-only rule, the e.g. split and the amendment's rules (dated, next run only, L2 0.816 stands, no frozen row or prompt SHA touched) are correct. The heading rule lets an unpunctuated factual line drop out of A4. That is leniency creep, and it can be closed without changing the replay figure.

## Evidence

- Full backend suite on this head (fresh Postgres 16 cluster, role studio/studio, python3.13 venv, AZURE_* unset): **1629 passed, 1 skipped, 0 failed** (394 s).
- `eval.run.current_freeze_problems()` returns only `["row 'Retrieval': APP_PASSAGES=8 but the code has 6"]` (the known T-230 row), as NEXT.md says.
- Replay of the 45 L2 E2 drafts (live ids 1-32, recorded retrieved sets): 438/501 = 0.874, exempt 55. This matches `reviews/T-229-scorer-amendment.md`. Fix 1 alone gives 438/508 (exempt 20).
- Fix 1 against the amended scorer: 8 failing claims disappear. All 8 are a heading followed by a block of `[NEEDS FIRM INPUT: ...]` bullets, so nothing is a real claim and the change is intended. Pass count is unchanged (438). On L2 data, nothing that should fail now passes.
- All 131 heading lines the rule drops from L2 drafts look like real section headings when read by eye.
- The marker-only rule: no L2 marker-only line would have been a claim under the old rule, so its effect on L2 is 0. Exempting a line that holds only a marker (a statement that the draft does not know something) is sound.
- `split_sentences` change: only 2 of 136 eval texts (fixtures, E2, E3, R1, R2, T1-T3 drafts) split differently (E2 S09 1.4 and 3.1). A6a on the recorded E4 is the same with the old and the new split: 40/40, false-flag rate 0.443.

## Critical issues

### C1. Heading rule drops uncited factual lines (leniency creep). `eval/score.py:253-258` (`_is_heading`)

The rule is structural only. A line counts as a heading if it has no terminal punctuation, no bullet, no cite, no marker, has 14 words or fewer and has a non-blank line after it. That also matches an uncited factual statement written without a full stop:

```
split_claims("We employ 250 staff\n- [NEEDS FIRM INPUT: insurer]")                    -> ([], ['- [NEEDS FIRM INPUT: insurer]'])
split_claims("We hold ISO 9001 and employ 250 staff\n\nOur approach\n- [NEEDS ...]")  -> ([], [...])
split_claims("We employ 250 staff\nWe hold [NEEDS FIRM INPUT: insurer].")             -> ([], [...])
```

Before the amendment, each of these merged with the gap sentence. `carries_other_content` then made it a claim, and the claim failed A4. Now the factual line disappears and the draft scores perfectly. Prompt v2 is the next piece of work. A drafter that writes short unpunctuated label-and-fact lines (a common LLM style) would escape A4. Once this definition is frozen, the gap can only be closed by another amendment.

Fix: a line with a first-person claim shape is never a heading. It then stays in the text and merges as before. For example, add `and not _CLAIM_SHAPE.search(t)` with
`_CLAIM_SHAPE = re.compile(r"^\s*(?:we|our|all|staff|each|every)\b|\b(?:we|our)\s+(?:are|have|hold|employ|operate|use|provide|deliver|maintain|never|always|will)\b", re.I)`
or the simpler `\b(?:we|us)\b`. I replayed L2 with the regex above. The result is unchanged at 438/501 = 0.874, exempt 55. Only 2 of the 131 headings are kept: "Recruiting and onboarding overview (what we will do on this contract)" and "Non-chemical methods we will use". Both merge into a cited bullet, as before. Add a test that `"We employ 250 staff\n- [NEEDS FIRM INPUT: x]"` yields one failing claim. Add one line to the EVAL.md amendment text describing the extra condition.

Answer to the question in the brief: yes, an unpunctuated short prose line can be dropped as a heading. When the next line is cited prose, nothing changes, because block scoring already let it pass by merging. When the next line is a gap sentence or a marker line, the drop turns a failing claim into nothing. That is not acceptable for a frozen gate. The NEXT.md caveat ("LLM drafts do not hard-wrap") is about hard-wrapping. It does not cover this case, which is a full fact on its own line.

### C2. The amendment does not say that A6a's sentence definition changes too. `EVAL.md` (T-229 step 1 line), `eval/score.py:387`

`score_seeded_claims` (A6a) uses the app's `split_sentences` for its same-sentence overlap arm. The e.g./i.e. change therefore also changes A6a's definition for the next run. The impact on the recorded E4 is 0 (40/40 both ways), but EVAL.md requires every scorer-definition change to be written down. The amendment line only says "The app's `split_sentences` no longer splits ...". Fix: add "(this also feeds the A6a same-sentence arm; the recorded E4 A6a is unchanged, 40/40)".

## Suggestions (not blocking)

- S1. Multi-line marker. `"We clean [E-1].\n[NEEDS FIRM INPUT: insurer\nname and policy]"`: the first marker line has no closing `]`. `_GAP` does not match it, so it is dropped as a heading, and `"name and policy]"` becomes a failing claim. Before, it was exempt. This makes scoring stricter, not more lenient, and is rare. Fix: a line with more `[` than `]` is not a heading. Add a test.
- S2. `_EXAMPLE` joins even before a capital letter, so `"We use kit, e.g. Mops. Staff..."` stays one sentence up to "Mops." That is the intended trade-off ("e.g. PPE"), and a sentence that really ends at "e.g." does not happen in practice. Fine. App impact: in the app, `split_sentences` is used only by `fit_to_limit` (trimming at sentence ends). It does not affect `count_words` or the claim check, so word counts and A7 do not change. Trimming no longer cuts inside "(e.g. ...", which is an improvement.
- S3. `_prepare_lines` works out `followed` with `any(...)` over the rest of the lines for every line, which is O(n^2). Drafts are short, so it does not matter. Compute it once, scanning from the end, if it is touched again.
- S4. `state/BOARD.md` is edited on the product branch. CLAUDE.md section 9 says state files go to main. Drop this hunk at merge, or expect a conflict.
- S5. Tests are behavioural and cover each rule well: multi-id, unresolved id, malformed bracket, heading/bullet/marker interplay, marker-only, the e.g. split, and real sentence ends. Missing: the C1 negative case and S1.

## Rules check

- Amendment dated 2026-11-29. It applies only to the next scored run under a new freeze. The recorded L2 A4 0.816 (417/511) stands, and the 0.874 replay is clearly labelled informational: OK.
- No frozen Run-configuration row, prompt or prompt SHA changed (no prompt files in the diff). The freeze gate output is unchanged: OK.
- `draft._CITE` is removed and nothing references it (grep): OK.
