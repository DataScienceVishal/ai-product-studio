# T-460 review: T-459 review lows (fake AI sentence split, test rename)

Branch `p/sme-council-tender-drafting/T-460`, head 19e7f710, against origin/main (d1fddf29). Reviewer: reviewer agent, 2026-12-13.

**Verdict: PASS**

## Summary
The change touches only tests, the fake and a comment. All four T-459 lows are handled (three fixed, one accepted with a reason). The new draft test fails when the fake draft's sentence split reverts to a naive split; mutation results are below. No test was lost in the rename. On the same machine the branch has exactly one more passing test than main, with an identical skip set.

## Evidence

1. **No production path change.** Product files in `git diff origin/main...19e7f710`: `app/tender/scripted_ai.py` (one comment line, line 35), the renamed test file, and `reviews/T-460-build.md`. Nothing else under `app/` changed.
   `ScriptedFakeAI` is used only by tests, the e2e/record scripts and the `eval/run.py` dry run (`eval/run.py:786,821`; live runs use `build_live_provider()`). `llm.py:244` (getattr `recorded_answer`) and `draft.py:376` (docstring) only mention it.
   The new comment is accurate. `draft.py` does not import `scripted_ai`, and it imports `..billing`/`..deps`/`runner`. A cold `import app.tender.scripted_ai` loads only `app.ai, aicost, config, db, dbauth, errors, logs, models, tender.cite, tender_models, textsafe`, with no draft or billing.
2. **`llm.build_user` is used correctly.** `build_user({"passages": ..., "draft": ...}, "ab12cd34")` emits sorted `name:\n<<<DATA-nonce>>>\n...\n<<<END-nonce>>>` blocks joined by blank lines. That is the exact shape `scripted_ai._BLOCK` parses (named group, hex nonce, `re.M` line anchor). The claim-check tests therefore now go through the real prompt builder. The old tests hand-built the blocks.
3. **Renamed file runs green.** `pytest -o addopts="" -q -p no:cacheprovider tests/test_scripted_ai_claimcheck.py` gives `8 passed, 1 warning in 1.12s`.
4. **Mutation check** (scratch copies outside the repo, nothing committed; each test function called directly):
   - M1, `_sentences` naive (the `_joins_abbrev` merge disabled): 3 tests fail. These are `test_fake_draft_uses_same_sentence_split_and_keeps_abbreviations_intact` (new), `test_abbreviations_do_not_split_a_cited_sentence` and `test_more_abbreviations_stay_in_one_sentence`. The other 5 pass.
   - M2, `_draft` alone switched to `re.split(r"(?<=[.!?])\s+", ...)[0]` with `_sentences` intact: **only the new test fails**. It is the only guard on the draft path, so it adds coverage that did not exist before.
   - Unmutated branch: 8/8 pass.
5. **Count puzzle, explained.**
   - `pytest --collect-only -q tests/`: origin/main has **13849** tests and the branch has **13850**. The sorted test-id diff shows the 7 `test_scripted_claimcheck_t458.py::*` ids renamed one-for-one to `test_scripted_ai_claimcheck.py::*`, plus one new id (`test_fake_draft_uses_same_sentence_split_and_keeps_abbreviations_intact`). **No test was lost.**
   - Full backend on this machine, same venv and DB, `-n 4 -rsx`. origin/main: `13745 passed, 73 skipped, 31 xfailed` (515s). Branch: `13746 passed, 73 skipped, 31 xfailed` (540s). 0 failed, 0 errors. The skip lists (location and count) are identical.
   - So the branch is main + 1 passed, as expected. The T-459 figure "13746 passed / 72 skipped" was counted from progress dots in a different environment. It sums to 13849 as well, so one test that skips here passed or was miscounted there. The likely candidate is `tests/test_spa.py:166` (`test_the_real_vite_build_has_no_inline_script`), which skips only when `frontend/dist/index.html` is absent. T-459 had built the frontend. The skips depend on the environment: frontend build, root/setpriv for the parse broker, and deliberate xfail-style skips in the claimcheck files. They do not mean a test is missing.
6. **Merge check.** `git merge-tree --write-tree origin/main 19e7f710` merges cleanly.

## Critical issues
None.

## Suggestions (low, non-blocking)
1. **State commits on a product branch.** The branch carries T-461 state commits (c2a6f090, 65909df4: `state/BOARD.md`, `DECISIONS.md`, `DIGEST_NOTES.md`, `ideas/RANKING.md`, `ideas/T-461-*.md`, 3 `ideas/killed/*.md`). CLAUDE.md section 9 says state files go straight to main. They merge cleanly and will land with the merge, but until then the T-461 outcome is invisible to other runs reading main. Push state to main directly next time.
2. **Build-note counts.** `T-460-build.md` says "I did not investigate the difference". Point 5 above resolves it. A future build note should compare against a same-environment main run, or against `--collect-only` ids, rather than another run's progress-dot count.
3. **`eval/run.py` dry run also uses the fake.** The `_sentences` behaviour (merged in T-459) changes the fake's draft output in eval dry runs whenever evidence holds "e.g."/"approx. 40". That matters only for dry-run ledgers and not for scored live runs. Worth one line if eval dry-run baselines are ever compared across T-459.
