# T-318 review (branch p/sme-council-tender-drafting/T-318, head f4f79e01)

Reviewer: code review gate. Scope: `git diff main...HEAD` (claimcheck.py `t318_hard`, `_hidden_fact`, rule 6 call sites; tests t318/t316/t252; ADR 0002 amendment; eval/replay_t318.py; attack result).

## Verdict: CHANGES (one small blocking item)

## Evidence
- Tests (py3.13 venv from requirements-dev.txt, no Postgres needed): `python -m pytest -q -o addopts="" tests/test_tender_claimcheck*.py tests/test_*attest*.py` -> **6752 passed, 46 xfailed, 0 failed** (560 s).
- Replay: `PYTHONPATH=app/backend python -m eval.replay_t318 --stage t316` and `--stage t318` give identical results: honest hard 0, 8 drafts need 0, 14 need <=2, BAR1 PASS 15/15, BAR2 PASS median 0. Matches the build note.
- Attack: `PYTHONPATH=. python ../../reviews/T-316-attack.py` -> "newly attestable via T-316 branch: 0" (was 23). Switch off still blocks.
- Only tightens: `t318_hard` is an extra `and not ...` on the single branch that emits attestable `unsupported`; `_hidden_fact` is OR-ed into the `missing` condition that emits `unchecked`. Neither path can turn a hard verdict into a softer one. Confirmed by reading claimcheck.py rule 6 (diff lines around 3226 and 3265).
- Changed existing tests are justified: t252 M3 and t316 "We guarantee ... one hour" now expect hard `unchecked` (the intended S2 effect, ADR known-risk example closed); the over-cap test swapped "number one..six" for non-number words so it still tests the cap; the opinion test was made deterministic (exact verdict). No assertion was loosened.
- Performance: timed `t318_hard` and `_hidden_fact` on 30 KB adversarial spans (repeated words, `without ` x4000, 30 KB whitespace, capitals, `*_` runs, `- ` runs, `A. ` runs, `I ` runs, repeated unclosed `[NEEDS FIRM INPUT: `): worst 0.20 s (unclosed gap markers, of which 0.04 s is the pre-existing `fact_triggers`), all others <= 0.08 s. `apply_rules` on a 30 KB, 1000-sentence draft: 0.21 s. No catastrophic patterns; `_t318_capital` slices the prefix per capitalised word (O(n*k)) but measured cost is small.

## Critical issues

### B1. The "without <gerund>" exemption reopens the attack row it was meant to keep closed (claimcheck.py, `t318_hard`, the `re.sub(r"(?i)\bwithout\s+(?=\w+ing\b)", ...)` line)
Attack row "We have served the council for ten years without a complaint." is hard, but a one-word rewording of the same claim is attestable again (each returns `t318_hard == False`, so it reaches the T-316 attestable branch when the model skips it):
- "Our team finished the last contract without receiving a complaint."
- "We clean schools without causing complaints."
- "Our contracts run without incurring penalties."
- "We complete jobs without exceeding the agreed budget."
- "We work without breaching data protection rules."
- "Our staff work without needing supervision."
(They are only caught when another listed word happens to be present, e.g. "have", "ten", "every".)
Why it matters: a clean track record ("no complaints", "no penalties", "never breached") is exactly the kind of worded fact S2 is about, and a model is likely to phrase it with a gerund. The exemption is wider than its only justification: the single honest sentence in the T-315 replay using "without" is S315-13 "...without having to chase us." (`grep -o '"span": "[^"]*without[^"]*"' eval/results/t315/v2.jsonl` returns only that one).
Fix: narrow the exemption to the intent frame, e.g. `\bwithout\s+(?:having|needing)\s+to\b` (optionally `being\s+asked\s+to`), keep every other "without" in `OPINION_NEVER`. Add two of the rows above to `HARD` in tests/test_tender_claimcheck_t318.py and keep `test_without_a_gerund_is_let_through...` asserting "without having to chase us" stays attestable. Re-run the replay (expect unchanged: honest hard 0).

## Follow-ups (non-blocking)
1. "one" narrowing misses some counts: "We reply by one o'clock.", "We aim for one response per call." are attestable. Consider adding `o'clock`, `response`, `call`, `per` after a noun, or treat "one" as a number unless followed by `of|thing|team|another|day\s+we` style idioms (an allow-list of honest idioms is safer than a deny-list of units).
2. Other worded facts still attestable, worth adding to the ADR 0002 known-risk list as examples: superlatives/rankings ("We are the largest cleaner in the region.", "We were the first local firm...", "We came top of the regional league table."), outcomes ("We passed our last audit.", "Our turnover doubled last year."), lower-case bodies not ending in a listed word ("members of the british cleaning council", "the chartered institute"), lower-case codes ("bs en standards"), "a couple of / a few". Candidates for the word lists: `largest|biggest|first|top|passed|doubled|tripled|halved|couple|few`, bare `council|institute|association|federation` after "the ... " (measure honest cost first: "the council" is common in honest prose).
3. Honest-cost note: any `_COMMIT_CLAUSE` hit is hard, so honest intent like "We will work with the council to agree a mobilisation plan." and "No one on our team will be left unsupported." are now hard `unchecked` if the model skips them (they were attestable under T-316). The T-315 replay does not contain such skipped rows, so the 0 honest-hard figure does not cover this. Record it in the ADR amendment and watch it in the next sealed eval.
4. `_t318_capital`: the `rstrip` set includes `.`, so a sentence stop is stripped before the `]!?.:;` test and a capital after "x." counts as mid-sentence. Harmless (tightens only, and spans are single sentences), but the comment says "or sentence stop"; either drop `.` from the rstrip set and strip only `\d+\.` bullets, or fix the comment.
5. `_hidden_fact` compares trigger counts; a Cf split that merges two triggers into one would not be reported. Low risk (t318_hard already makes any Cf hard on the uncovered branch); could use "any trigger span in norm not present in raw" instead.
6. Running the tests needed a fresh venv (`uv venv` + `requirements-dev.txt`); the build note's command assumes one exists. A one-line setup hint in T-318-build.md would help the next reviewer.

## Re-check 1 (code b1c83fab, head abe69ed3): PASS
- B1 fixed: the exemption is now `\bwithout\s+(?=(?:having|needing)\s+to\b)`, so every other "without ..." keeps `without` in the `OPINION_NEVER` test. The three B1 rows are in `HARD`.
- Tests: `pytest -q -o addopts="" tests/test_tender_claimcheck_t318.py tests/test_tender_claimcheck_t316.py tests/test_tender_claimcheck_t252.py` -> 223 passed, 0 failed. `eval.replay_t318 --stage t318`: honest hard 0, BAR1 PASS 15/15, BAR2 PASS median 0 (unchanged). T-316-attack.py: newly attestable via T-316 branch 0.
- New rewordings that are now hard: "We work without incurring penalties.", "Our staff work without needing supervision.", "We clean WITHOUT causing complaints.", and a soft hyphen inside "with­out" (caught by the Cf rule).
- Follow-up (non-blocking, deny-list residual): a past-tense track record inside the allowed frame is still attestable ("We completed the contract without having to rework anything."), and so is a synonym ("We clean sans causing complaints."). Possible tighten: only exempt "without having/needing to" when the main clause is intent or modal (want/aim/would/will/so that). Add these to the ADR 0002 known-risk examples. Follow-ups 1 to 6 above still stand.
