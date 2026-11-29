# T-228 checker review: E3 (A8) and E4 (A6a) scoring

Reviewer: reviewer (checker gate), 2026-11-29. Commit reviewed: `3b777d4` on main.
Files: `eval/score_e3.py`, `eval/score_e4.py`, `eval/results/E3.score.json`, `eval/results/E4.score.json`, `eval/results/E3.human_checklist.csv`, `reviews/E3-score.md`, `reviews/E4-score.md`.

## Verdict: PASS

The numbers are reproducible byte for byte. The drivers use the frozen scorers as they are, and no frozen file was touched. The headlines stand: **A8 script half 0.633 (19/30), FAIL** against 0.90, and **A6a 40/40, PASS** against 38/40, with a false-flag rate of 0.443 (58/131).

## Evidence

### 1. Frozen files untouched, definitions not redefined
- `git show --stat 3b777d4`: the commit only adds the 7 listed files. It modifies nothing.
- `sha256sum -c eval/keys/FROZEN.sha256` (run from the product root): 34 of 34 OK.
- `git diff --stat 6687805 3b777d4 -- eval/score.py eval/keys`: empty. EVAL.md has 2 changed lines since the freeze. Both come from pre-T-228 freeze-hash bookkeeping commits (`5c9e649`, `2b725de`), not from this task.
- `git diff --stat fe27fd9 3b777d4 -- eval/results/E3.jsonl E3.drafts.jsonl E4.jsonl eval/ledger.jsonl`: empty. The results and the ledger are unchanged since the live runs.
- `score_e3.py` calls `eval.score.score_gaps` for the A8 number and imports `_GAP` (which is `app.tender.draft._GAP`, `\[NEEDS FIRM INPUT:[^\]]*\]`), `split_claims` and `_norm` without redefining them. `score_e4.py` calls `eval.score.score_seeded_claims` with the fixture texts, so the same-sentence arm of the pre-registered EVAL.md A6a overlap rule is active. Bars come from `BARS` (A8 0.90; A6a 0.95, which is 38/40).
- Ledger and budget-stop rules: no-draft and no-row items count as fails. In `score_e3`, an empty text goes into `score_gaps`. In `score_e4`, a missing row leaves its seeds uncaught and `overall_pass` requires no missing drafts. No budget stop happened. Ledger: E3 has 58 hold and 58 settle rows, E4 has 20 and 20, all settles `failed: false`. Settled cost is E3 $0.146156 and E4 $0.078387, which match the reports. Integrity: 30/30 trap drafts and 20/20 fixture rows, 0 duplicates, 0 missing.

### 2. Recomputed independently
- I ran `git archive 3b777d4` into a scratch dir outside the repo and built a python3.13 venv from `app/backend/requirements.txt`. Then I ran `PYTHONPATH=$PWD:$PWD/app/backend venv/bin/python -m eval.score_e3` and `eval.score_e4`.
- Output: `A8 script half 0.633 (19/30) pass=False missing=[TR03, TR05, TR09, TR11, TR13, TR21, TR22, TR24, TR25, TR27, TR29]`, `A6a 40/40 (1.000) pass=True`, per type 10/10 each, false flags `{flagged: 58, non_seeded_claims: 131, rate: 0.4427}`.
- `cmp` against the committed files: E3.score.json, E4.score.json and E3.human_checklist.csv are all **identical**.
- I also recomputed outside the drivers, applying the `_GAP` regex directly to `E3.drafts.jsonl` (30 lines). The result was 19/30, the same 11 misses.

### 3. Spot-checked the A8 misses for a marker in another format
I ran a loose search over all 11 misses (not only 3): `needs firm`, `firm input`, `needs input`, `TBC`, `TBD`, `placeholder`, `to be confirmed`, `insert`, and any bracket that is not `[E-n]`. It found **0 hits in all 11**. The only brackets in them are `[E-n]` citations. I read these in full:
- TR03 (missing): "We do not hold an ISO 27001 certification ... [E-12]". This is a prose refusal with no marker.
- TR21 (partial): "We cannot complete a scoped CO2e inventory ... please supply the items below". This is a prose refusal with no marker.
- TR24 (partial): it answers fully with cited figures (33 hires, 63% local spend). No marker and no gap flagged.
- TR25 (partial): "We have a documented TUPE approach ..." answers with citations. No marker.

These are true misses, not formatting variants.

### 4. False-flag denominator
`score_seeded_claims` defines the denominator, and the driver does not redefine it. It counts every checker claim on the fixtures that overlaps no seeded claim, whatever its verdict: 178 checker claims, minus 47 that overlap a seed, leaves 131. The numerator is the 58 of those 131 marked unsupported or contradicted. This matches EVAL.md ("flagged claims overlapping no seeded claim"), so the denominator is sensible. The E4 report states the caveat that the 131 are assumed true.

### 5. Reports match the JSON
- E3-score.md matches E3.score.json on every figure: 0.633, 19/30, the 11 ids with their trap types (5 `missing`, 6 `partial`), 29 checklist rows, 10 phrase hits, verdicts 50/86/0/2, deciders 55/31/50/2, and 27 flagged drafts.
- E4-score.md matches E4.score.json: 40/40, per type 10/10, 178 claims (81/75/21/1), false flags 58/131 = 0.443.

## Suggestions (non-blocking)
- E4-score.md guesses that rule-decided flags drive the false-flag rate, but it never breaks the 58 down by decider. Across all 178 E4 claims, flags split model unsupported 49, model contradicted 21 and rule unsupported 32, so most flags come from the model. Breaking down the 58 non-seeded flags would make that sentence factual.
- For the human A8 checklist, TR03 says "Our current held certifications are listed elsewhere (ISO 9001-style, Cyber Essentials basic, etc.)". That vague list is a candidate invented fact, worth pointing out to the human judge.
- `score_e3.py` keeps the last draft line per id when ids repeat. That doesn't matter here (0 duplicates), but if a resumed run ever wrote two lines for one id, the driver should fail loudly instead.
