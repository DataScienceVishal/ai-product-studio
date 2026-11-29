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

## Re-review 2026-11-29 (run 2c18), head 93650f4

Reviewer, 2026-11-29. Scope: commit 93650f4 (C1, C2 fixes) plus a regression check of the whole scorer diff against main. f52dd66 (board state) ignored.

### Verdict: CHANGES

C2 is fixed. C1 is only partly fixed: the exact example from the first review now fails A4 as it should, but the class it stood for (an uncited fact on its own unpunctuated line, directly above a marker line) still drops out of A4 whenever the line does not use one of a short list of verbs. The EVAL.md amendment text also says more than the code does. One small change and one test are needed. Neither changes the replay figure.

### Evidence

- Worktree `/tmp/claude-0/wt-scorer` at `origin/p/sme-council-tender-drafting/T-229-scorer` (93650f4).
- Full backend suite on that tree (Postgres 16 on localhost, role studio, python3.13 venv from `requirements-dev.txt`, `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_API_KEY` unset):
  `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/t229rr python -m pytest -q -p no:cacheprovider` in `app/backend`, exit 0: **1638 passed, 1 skipped, 0 failed**. That is the earlier 1629 plus the 9 new tests. `tests/test_tender_score_t229.py` alone: 46 passed.
- `eval.run.current_freeze_problems()` returns `["row 'Retrieval': APP_PASSAGES=8 but the code has 6"]` (the known T-230 row only). There are no prompt files in the diff.
- Replay of the 45 L2 E2 drafts (`eval/results/E2.drafts.jsonl`, live ids 1-32, recorded retrieved sets) through the 93650f4 scorer: **438/501 = 0.874, exempt 55**, unchanged. The 16 lines dropped as headings right above an uncited gap line are all real section headings ("Gaps", "Day porter service", "Control of noise and vibration", ...).

### C2: fixed

The EVAL.md T-229 step 1 line now says: "This also feeds the A6a same-sentence arm; the recorded E4 A6a is unchanged (40/40, false-flag rate 0.443 either way)." The amendment is dated 2026-11-29. It applies ONLY to the next scored run under a NEW freeze. The recorded L2 A4 0.816 (417/511) stands and is not restated. The 0.874 is labelled informational and "must not be reported as one". Frozen rows and prompt SHAs are untouched. OK.

### C1: partly fixed. Still required: `eval/score.py:253-263` (`_FIRST_PERSON`, `_claim_shaped`)

Adversarial cases, each shaped `"<line>\n- [NEEDS FIRM INPUT: x]"`, run through `SC.split_claims` on 93650f4:

| Line | Result | Before the amendment |
|---|---|---|
| We employ 250 staff | claim (fails A4) | claim |
| Our cleaners hold DBS clearance | claim | claim |
| Fully insured with Zurich | claim | claim |
| ISO accredited cleaning contractor | claim | claim |
| **Our team cleans schools daily** | **dropped, 0 claims** | claim (residual has more than 2 words) |
| **Staff wear full PPE on every site** | **dropped, 0 claims** | claim |
| **Cyber Essentials Plus holder** | **dropped, 0 claims** | claim (fact_triggers, capitalised run) |
| Our approach / Health and safety / Social value commitments / Contact us | dropped (correct) | merged with the marker |
| Method statement for Lot 2 | claim (stricter, because of the digit; acceptable) | claim |

Why it matters: these are the same leniency creep that C1 was about. Before the amendment, each of these lines merged with the marker and `carries_other_content` kept it a failing claim. Now the draft scores as clean. The cause is that `_FIRST_PERSON` matches `our <noun> <verb>` only for a closed list of 13 verbs (are, is, have, hold, ...), so "Our team cleans" or "Our staff deliver" is not caught. "Staff ..." and "All ..." are also not caught, although the first review's suggested pattern included them. The EVAL.md amendment line says that "a line with `we`/`I`, `our <noun> <verb>` ... is never a heading". That describes any verb, so the frozen text and the code disagree. Prompt v2 is the next piece of work, and short label-and-fact lines are a common LLM style.

Fix (checked offline, replay unchanged):
1. In `_claim_shaped`, also return True for `re.compile(r"^\s*(?:we|our|us|all|staff|each|every)\b|\b(?:we|us)\b", re.I)`. "Our approach" then stays a claim line, but it merges with the next line exactly as it did before the amendment, so nothing is lost.
2. Also return True when `fact_triggers(t, 0, len(t))` fires. That is the same trigger `carries_other_content` already uses, and it catches "Cyber Essentials Plus holder", ISO and pound/percent lines.

With 1 and 2 applied as a monkeypatch, the L2 replay is still **438/501 = 0.874, exempt 55**, so the informational figure and the amendment note need no change.
3. Make the EVAL.md bracket describe the rule the code actually applies (for example "a line that starts with we/our/us/all/staff/each/every or contains we/us/I, a digit, a number word, a negation, a claim word, an app fact trigger or an unclosed `[`").
4. Add the three bold lines above to `test_claim_shaped_line_is_not_a_heading` and/or `test_unpunctuated_fact_before_a_marker_still_fails_a4`.

### Other checks (no change needed)

- Marker-only lines: `[NEEDS FIRM INPUT: x]` and `- [NEEDS FIRM INPUT: x].` are exempt, 0 claims. OK.
- S1 (multi-line open marker): `"We clean schools [E-1].\n[NEEDS FIRM INPUT: insurer\nname and policy]"` gives 1 cited claim and 1 exempt (unclosed `[` guard plus test). Fixed.
- e.g.: `"We use kit (e.g. PPE) on site [E-1]."` stays one sentence. `"..., e.g. Mops. Staff are vetted [E-2]."` splits after "Mops." as intended (S2 trade-off).
- Multi-id: `[E-17,E-4]` resolves when both ids are live and retrieved. With only 17 retrieved it does not resolve (0/1). `[E-17, E-4]` parses. OK.
- A heading above cited prose (`"Key personnel\nOur manager has 20 years experience [E-3]."`) gives 1 cited claim. OK.

### Suggestions (carried, not blocking)

- S3 (the O(n^2) `followed`) and S4 (the `state/BOARD.md` hunk on a product branch; drop it at merge) still apply.
- The `_is_heading` docstring does not mention the claim-shape and unclosed-bracket conditions. Update it with the fix.

## Re-review 2 (run 2c18), 2026-11-29, head 6653dc0

### Verdict: PASS

The C1 fix from re-review 1 is applied as recommended. Commit 6653dc0 adds `_LEAD_WORD` (`^\s*(?:we|our|us|all|staff|each|every)\b|\b(?:we|us)\b`) and `fact_triggers` to `_claim_shaped`. The EVAL.md bracket now describes what the code does, the docstrings are updated, and tests are added. C2 stays fixed. No regressions found.

### Evidence

- Full backend suite on the exact tree (`git checkout --detach origin/p/sme-council-tender-drafting/T-229-scorer` = 6653dc0, Postgres 16 localhost, python3.13 venv, `AZURE_OPENAI_ENDPOINT`/`AZURE_OPENAI_API_KEY` unset):
  `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/t229rr3 python -m pytest -o addopts= -q --tb=short -p no:cacheprovider` in `app/backend`:
  **`1648 passed, 1 skipped, 1 warning in 270.87s`**, exit 0. The warning is the starlette/httpx deprecation.
- L2 E2 replay (45 drafts, live ids 1-32, recorded retrieved sets): **438/501 = 0.874, exempt 55**, unchanged. The heading rule now drops 104 lines, down from 131. The 27 lines now kept merge with cited bullets, so the pass count does not move.
- `eval.run.current_freeze_problems()` returns `["row 'Retrieval': APP_PASSAGES=8 but the code has 6"]` (the known T-230 row only).
- The re-review 1 adversarial lines, each above `- [NEEDS FIRM INPUT: x]`: "Our team cleans schools daily", "Staff wear full PPE on every site" and "Cyber Essentials Plus holder" are now each 1 failing claim. "Health and safety", "Quality assurance and monitoring" and "Social value commitments" are still dropped as headings. Marker-only lines, the unclosed multi-line marker, e.g., and `[E-17,E-4]` all behave as in re-review 1.

### Side effect: Title-case and we/us/our headings now count as claims. Accepted.

Compared with the recorded L2 scorer (main):
- "Key Personnel" or "Social Value Commitments" above a marker line now gives one failing claim. On main the heading merged with the marker, and `carries_other_content` (capitalised-run fact trigger) also made it a failing claim. **Same outcome as L2, no new leniency.**
- A Title-case or "Our approach" heading above cited prose merges into the cited sentence and passes, as on main.
- "Our approach" or "Contact us" above a marker line is now a failing claim. On main it was exempt (`carries_other_content` False). This is **stricter** than L2: a real heading can cost one claim.

On L2 data this has no measurable effect (the replay is unchanged), and erring strict is the safe side for a frozen traceability gate. Prompt v2 can avoid it by punctuating headings with ":" or by not putting a heading directly above a bare marker. Acceptable as is.

### Suggestions (not blocking)

- S5. If the next scored run shows false failures from "Our ..." headings above markers, the narrowing has to be its own dated amendment backed by evidence from that run. Do not adjust it quietly.
- S3 (O(n^2) check for a following line) and S4 (drop the `state/BOARD.md` hunk at merge, since state goes to main) still apply.
