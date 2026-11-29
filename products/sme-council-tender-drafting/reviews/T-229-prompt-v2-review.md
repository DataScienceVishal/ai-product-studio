# T-229 prompt v2 review (reviewer, 2026-11-29)

Branch `p/sme-council-tender-drafting/T-229-prompt-v2`, head `7c25593`, diff against `origin/main` (merge-base `4c05ad8`, merges cleanly; main has no product changes since). Scope: `app/tender/draft.py` (draft:v2 beside v1), `tests/test_tender_draft_v2.py`, `eval/tune_v2.py`, `eval/results/t229/`, 232 ledger rows, the tuning note and NEXT.md.

**Verdict: CHANGES.** The prompt, the inactive wiring and the tests are good. The tuning record is not: the "k=8" run never ran at k=8 (it is a second v2 k=6 run), so the k6-vs-k8 conclusion is unsupported and the v2 marker and flag numbers need restating as a range. Fixing this means editing the eval driver and the docs only; the prompt text and its SHA do not change.

## Test suite (exact tree 7c25593)

Worktree `/tmp/claude-0/wt-v2`, fresh Postgres 16 (role studio/studio, db starter_test), Python 3.13 venv from `requirements-dev.txt`, Azure env vars unset, `cd app/backend && pytest -q -o addopts=""`:

**1627 passed, 1 skipped, 0 failed** (310 s). `tests/test_tender_draft_v2.py` alone: 35 passed. `git status` was clean after the run.

## Checks

| # | Check | Result |
|---|---|---|
| 1 | v2 rules per diagnosis (b),(d),(f) | OK. Rule 1: every factual sentence ends with its marker(s), one id per bracket, no uncited intro, summary or label prose. Rule 2: `[NEEDS FIRM INPUT: ...]` required for any missing part, declining in prose banned, "state the negative once, still add the marker", never "what is missing". Rule 3: no added purposes, absolutes or strengthening words, altered, rounded or inferred figures, role claims, outcomes or softeners; no frequency carried across areas. It matches the diagnosis text except for the documented changes: examples made generic, "Risk:" changed to "Approach:", marker text kept short. |
| 2 | No scored-set leakage | OK for the wording and the tuning data. 4-gram overlap of the v2 text against `eval/keys/S01/S05/S09*.json`, `reviews/E2-sheet-qa.md`, `seeded_claims.json` and `fixture_drafts.json` is 0. Against `trap_set.json` it is 2, both generic ("the firm does not", "firm does not provide"). Tuning items came from `manifest.json` "demo" (S04/S08/S12, first 3 questions each, via `R.demo_questions`) plus DT01-DT10; all 57 result rows have those ids only. See freeze caveat F1 for how the prompt was designed. |
| 3 | v2 inactive | OK. `DRAFT_SPEC = DRAFT_SPEC_V1`. Every production and harness reference (`draft.py:206,249,268`, `eval/run.py:237,495`) reads `DRAFT_SPEC`, so `run_configuration` and the freeze gate still see draft:v1 with SHA `b5ac0b81...e847` (pinned by a test). |
| 4 | Tests: v2 selection and hash | OK. They pin the v2 SHA `c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b` and the v1 SHA, check that v1 and v2 get different cache keys, and use a DB-backed draft path test to show that a monkeypatched `DRAFT_SPEC` records `prompt_version == "v2"` while the default records v1. They also check the rule fragments and a held-out wordlist. |
| 5 | Recorded numbers vs result files | Re-ran `python -m eval.tune_v2 report v1_k6 v2a_k6 v2a_k8` offline: `report.json` reproduced byte for byte. Every table cell in the tuning note matches it (0.266 (42/158), 0/115, markers 6/10, 9/10, 7/10, flags 64/164, 5/120, 13/127, multi-id brackets 4/0/0, the lists of drafts without a marker). **But the v2a_k8 row is mislabelled. See C1.** |
| 6 | Spend ledger | OK. The branch ledger is main's 926 rows unchanged, plus 232 new rows (116 T3 holds and 116 settles, gpt-5-mini, 0 open holds, 0 charged worst-case). New settled spend is $0.3493, and re-pricing the tokens with `budget.json` gives the same. Total is $2.5839 of $6.00, the tuning group $1.2655 of $2.00. By run: v2k6 $0.100, v1k6 $0.143, "v2k8" $0.106. `start.json` baseline $2.234608 = $2.5839 - $0.3493. |
| 7 | Code quality and security | `draft.py` is fine. `tune_v2.py` has the bug in C1 plus the nits below. No secrets, no new endpoints, local-DB guard and live-env guard present. |

## Critical issues

### C1. The "k=8" run used 6 passages. The k6-vs-k8 comparison is invalid.

`eval/tune_v2.py` lines 79-81:

```python
class Limits(dr.Limits):          # Limits() is built with defaults captured at import, so rebuild it for this k
    passages: int = a.k
dr.Limits = Limits
```

`dr.Limits` is a `@dataclass`. A subclass without its own `@dataclass` decorator inherits the parent's generated `__init__`, whose default is still `APP_PASSAGES` at import time (6). The instance attribute shadows the class attribute, so `Limits().passages == 6` (checked: `class L2(L): passages: int = 8` gives `L2().passages == 6`). `draft_answer` does `shown = hits[:limits.passages]`. Retrieval did fetch 8 hits (`retriever` reads `dr.APP_PASSAGES` at call time), but the drafter saw only 6.

Evidence: `len(retrieved_ids) == 6` on all 19 rows of `v2a_k8/T3.jsonl`, and the retrieved id lists are identical to `v2a_k6` on 19/19 items.

Why it matters: the tuning note ("No gain from 8 (more flags, fewer dev markers ...)"), NEXT.md ("k8 no better") and `run_summary.json` (`"k": 8`) all report a k=8 result that does not exist. T-231 item 1 would be closed on false evidence. The run is in fact a **second v2 k=6 replicate**, which matters for C2.

Fix:
- Decorate the subclass with `@dataclass`, or better, build `dataclasses.replace(dr.Limits(), passages=a.k)` and pass it explicitly. `_draft` would need to accept limits; the current monkeypatch of a module global is fragile.
- Add a hard check in `cmd_run` that every result row has `len(retrieved_ids) == min(k, hits)`.
- Relabel `v2a_k8` as "v2 k=6, replicate 2" in the tuning note, NEXT.md and `run_summary.json`/`report.json`, or add a correction note beside them. Keep the files; they are spend evidence.
- Remove the "No gain from 8" claim. APP_PASSAGES=6 still stands on the DESIGN 4.3 token-budget rule (T-230), which is enough on its own. Either say T-231 item 1 is closed by that rule, not by measurement, or leave it open.
- Re-running a true k=8 would cost about $0.11, which takes the task past its $0.45 cap ($0.349 + $0.11). Only do it under a new, logged cap decision. It is not required.

### C2. Restate the v2 results as a range from the two replicates

Two v2 k=6 runs on the same 19 items: A4 uncited share 0.000 and 0.000 (robust); dev drafts with a marker **9/10 and 7/10** (DT08 in one run; DT01, DT04, DT07 in the other); checker flag rate **0.042 and 0.102**. The note's headline "6/10 -> 9/10" is the better of two samples. Report "v1 6/10 -> v2 7-9/10 (two runs), flag rate 0.39 -> 0.04-0.10". The v1-to-v2 improvement is still clear on every measure. Only the size is overstated.

### C3. Answer length fell sharply. Record it as a freeze risk.

Demo drafts by word count, v1 vs v2 k=6 (same items): v1 median 488 words (398, 575, 439, 490/750, 581/750, 488/500, 603, 454, 176); v2 median 195 (222, 157, 128, 235/750, 195/750, 235/500, 233, 128, 94). The replicate is similar. The A4 uncited-share gain partly comes from deleting content. 158 A4 claims fell to 115, and demo claims 135 to 99. A tender answer that uses 235 of 750 words loses marks commercially. A4 and A8 do not see this.

Fix: add these numbers to the tuning note and the freeze recommendation. In the new scored run, report words used against each limit next to A4/A8 so the owner can weigh it. This is not a reason to tune v2 further on these items.

## Freeze caveats (not branch blockers; they must go into the freeze amendment)

- **F1. Design came from held-out failure analysis.** The v2 rules were written from the L2 held-out failures: E3 TR misses, E2 sheet rows, A4 categories (reviews/T-229-diagnosis.md). The wording is generic and the tuning iterations used only demo and dev data, so the tuning-data rule is met. But a re-run on the same E2/E3/E4 sets is no longer a clean out-of-sample test of v2. The pre-agreed route (EVAL.md line 69) allows it. The amendment must state that L3 numbers are optimistic for this reason.
- **F2. DT08 has no marker.** Not a freeze blocker. The draft is honest: it states the Bronze membership and its identifier with a citation, makes no Gold claim, and so meets `must_not_claim`. It only lacks a Gold marker, and in the replicate DT08 did carry one. A8 is scored on TR01-TR30, not on the dev set. Do not iterate on DT08 alone; with 10 dev items that is fitting to noise. Keep it as a noted follow-up.
- **F3. Shortening with v2 is untested.** Not a freeze blocker. 0 of 57 tuning drafts exceeded a limit, and v2 drafts sit far under their limits (C3), so `fit_to_limit` and `draft:v1-shorten` rarely trigger. Before the freeze, add a cheap offline test that `fit_to_limit` keeps a trailing `[NEEDS FIRM INPUT: ...]` line (no spend). Record in the amendment that the shorten prompt was not re-tuned.
- **F4.** The demo tenant `ai_cache` was cleared: reseed before any demo (already noted). R1/R2 fixtures must be re-recorded after the freeze (T-231 item 2).

## Suggestions (non-blocking)

- `TaskCapLedger.reserve` checks the task cap outside the ledger's file lock, then calls `super().reserve`. Two concurrent tune processes could each pass the check. The group and total caps are still enforced atomically, so the exposure is small. Fold the check into the locked section, or document single-process use.
- `_baseline` reuses `start.json` on every run. If the file is deleted or the task restarts on another clone, the baseline resets. That is acceptable, but say so in the docstring.
- `metrics()` uses inline `__import__("app.tender.draft", ...)` and `__import__("re")`. Use normal imports.
- `tune_v2.py` has no tests. It holds a spend guard, so add at least a unit test that `TaskCapLedger` refuses a hold over the cap, and one for the passage-count check from C1.
- `test_tuning_items_are_only_demo_packs_and_the_dev_trap_set` compares dev and trap questions by exact string. A normalised or near-duplicate check (lowercase, strip punctuation) would be stronger. The wordlist test is a curated blocklist; the 4-gram check above is a useful one-off complement and could become a test.
- Demo marker use fell from 8/9 (v1) to 2/9 (v2). The note says that is not a target. In the scored run, watch E2 for partly answerable questions where v2 drops the marker.

## Required changes (summary)

1. Fix the `Limits` override in `eval/tune_v2.py` and add a passage-count check (C1).
2. Correct the tuning note, NEXT.md and the k8 result labelling: v2a_k8 is a v2 k=6 replicate, there is no k=8 evidence, and APP_PASSAGES=6 rests on the DESIGN 4.3 budget rule (C1).
3. Report v2 as a two-run range: markers 7-9/10, flag rate 0.04-0.10 (C2).
4. Add the answer-length drop to the note and the freeze recommendation (C3).

The prompt text, `draft.py` and `test_tender_draft_v2.py` need no change.

## Re-review (run 2c18)

Tree `7a436b5`: the review fixes in `55ac7fa`, then main `00e01d5` (T-229 scorer amendment) merged in. Checked in a fresh worktree `/tmp/claude-0/wt-v2b`, `git status` clean before and after.

**Verdict: PASS.** The fixes for C1, C2 and C3 are correct. The `fit_to_limit` change is a real improvement and is safe. The doc nits below can go in with the freeze amendment and do not block the merge.

### Suite

Fresh Postgres 16 (studio/studio), Python 3.13, Azure env vars unset, `cd app/backend && pytest -o addopts= -q --tb=short`:

`1689 passed, 1 skipped, 1 warning in 294.46s` (0 failed). The 1689 includes the scorer tests merged from main and the new `tests/test_tender_tune_v2.py` (5).

### C1: Limits override. Fixed.

- `override_passages` rebuilds the subclass as a real `@dataclass`. Tests check that `Limits().passages == 8`, that `passage_block` shows 8 lines, that the override resets to 6, and they keep the old bug as a regression check.
- `check_passage_counts` runs after `_run_plan` and raises if any non-error row shows a passage count other than k. A retrieval that returns fewer than k hits would now raise. That is the right failure for a tuning driver: a run at less than k is not the configuration it claims to be.
- `v2a_k8` is renamed `v2a_k6_rep2`. Its `run_summary.json` has `k: 6`, `requested_k: 8` and a note. `report.json` changes only the key and the tag. Spend is unchanged.
- The note and NEXT.md say there is no k=8 evidence. APP_PASSAGES=6 rests on the DESIGN 4.3 budget rule, a Studio Lead decision that closes T-231 item 1. That is acceptable.
- A `TaskCapLedger` refusal test was added.

### C2: results as a range. Fixed.

The note and NEXT.md now report markers 7-9/10, flag rate 0.04-0.10, uncited 0.000 in both replicates, and call the difference between replicates noise.

### C3: answer length. Recorded.

On the median word counts the coordinator raised, both are correct; they measure different things:

| Basis | v1 | v2 run 1 | v2 run 2 |
|---|---|---|---|
| Review: the 9 demo drafts, app `count_words` (the A7 count, citation markers excluded) | 488 | 195 | 159 |
| Builder: all 19 drafts (demo + 10 dev traps), `str.split()` (raw tokens, markers included) | 108 | 73 | 66 |
| For reference: all 19, `count_words` | 104 | 67 | 62 |

The note should use the demo-only `count_words` basis. Dev traps are short by design (median 41, 20 and 18 words), so including them hides the drop on real answers, and `count_words` is the count the product checks against limits. The note already uses 488/195 but does not name the basis, and "the replicate is similar" hides 159.

Nit, to fix with the freeze amendment: change the sentence to "Demo drafts (9 items, app `count_words`): median 488 words for v1, 195 and 159 for the two v2 replicates". This is a wording fix, not a blocker.

### fit_to_limit (production code; v1 behaviour on main changes too)

This was read and tested beyond the single unit test.

- **Logic.** If there are 2 or more sentences and the last one holds a gap marker, it is held aside. If the marker alone is longer than the limit, the function falls back to the old behaviour. Otherwise leading sentences are dropped until the cited sentences plus the marker fit. Order is kept, the result never exceeds the limit, and the word-cut fallback with `_balance` is unchanged.
- **Replay on the 35 recorded tuning drafts that carry a marker** (v1 and both v2 runs), each trimmed to 90%, 70% and 50% of its length: the marker survives in **90/105 cases with the new code against 15/105 with the old**, and 0 results exceed the limit.
- **The 15 remaining losses:**
  - (a) The marker alone is longer than the limit (only at 50%). This cannot be helped.
  - (b) v2 wrote `certification.[E-13]\n[NEEDS ...]` with no space after the full stop. `split_sentences` splits only on `[.!?]\s+`, so the whole draft is one sentence and no trailing marker is detected. This happens in 2 of 21 v2 drafts with a marker (DT01 run 1, DT09 run 2). It is a pre-existing splitter gap, not a regression.
  - (c) The v1 `what is missing` style.
- **Edge cases checked:**
  - Two markers on separate lines without full stops merge into one sentence and are both kept.
  - A marker in the middle of the text is dropped with its sentence, as before.
  - A marker containing full stops (`cert. no.`) is kept whole.
  - A lone oversize marker gives `""` through `_balance`, the same as before.
- **Behaviour change.** The function is shared, so the active v1 path on main changes too, only on the `trimmed` path (after shortening fails). Removing a marker silently was a data-integrity bug: the user would never see the gap. Changing v1 here is therefore acceptable, but the freeze amendment should list it beside the prompt switch.

### Merge with main

- `eval/score.py` and `EVAL.md` are identical to `origin/main`.
- The NEXT.md resolution keeps both STATUS sections, with the scorer section marked MERGED 00e01d5.
- The branch's only differences from main are the T-229 v2 files listed in `git diff --stat origin/main`.

### Follow-ups for the freeze amendment (non-blocking)

1. **Scorer basis of the tuning table.** It was computed with the pre-amendment A4 scorer. Re-scoring the same result files with the merged scorer (run `eval.tune_v2 report`, then the change was reverted) gives:
   - v1 uncited share **0.231 (36/156)** instead of 0.266 (42/158); demo 0.218, dev 0.304.
   - v2 stays 0.000 (0/115) in both runs. Markers and flag rates are unchanged.
   - The note's line "current scorer eval/score.py A4, unchanged" is now stale. State which scorer was used and add the amended baseline. Do not re-commit `report.json` without saying so. The conclusion does not change.
2. **Splitter gap (b).** Add an offline-tested `split_sentences` rule that splits after `.[E-n]` when a newline follows, or have `fit_to_limit` detect a trailing marker line before splitting. No spend.
3. **Several trailing markers.** If they each end with a full stop (`[NEEDS ...: a].\n[NEEDS ...: b].`), only the last survives a trim. Keep every trailing marker sentence.
4. **Earlier freeze caveats.** F1 (held-out-informed design disclosure), F2 (DT08) and F3 (shorten prompt not re-tuned) are listed in NEXT.md and the note. That is fine.
5. **Suggestions still open.** The `TaskCapLedger` task-cap check is still outside the file lock, and `metrics()` still uses inline `__import__` calls.
