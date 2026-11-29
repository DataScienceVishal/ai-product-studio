# Review: p/sme-council-tender-drafting/T-219-freeze (head bd9a25c)

Reviewer: reviewer agent, 2026-11-29. Diff: `git diff origin/main...bd9a25c`, product commits fe091a2 and bd9a25c only (a8c9e53 and d32b335 ignored, as asked).

## Verdict: CHANGES

The design is sound. The gate is shared by `main` and `run_phase`, a missing row fails closed, the T1-T3 paths and the plain `retrieval` path are unchanged, and nothing makes a model call. But the gate **lets the placeholder through when it is not in upper case**, and it settles duplicate keys silently. Two of the new PRF tests also pass against broken code. All of these are small fixes.

## Evidence

- Targeted suite in a detached worktree at bd9a25c (Python 3.13, own Postgres DB `review_t219`, Azure env unset): `tests/test_tender_eval.py tests/test_tender_retrieval_eval.py tests/test_tender_eval_keys.py`: **248 passed in 33.18s**.
- Probe of `freeze_problems` against the test's own `_filled_eval_md()` (baseline `[]`), one change per case:

| Change to the filled EVAL.md | Problems returned | Expected |
|---|---|---|
| `PRF_ENABLED=tbd` | `[]` | fail |
| `extract:v3=Tbd` (no hash recorded) | `[]` | fail |
| `CHUNK_PAGES=9 CHUNK_PAGES=5` in one cell | `[]` | fail (ambiguous) |
| a second `Chunk size and overlap` row with `CHUNK_PAGES=9` before the real one | `[]` | fail (ambiguous) |
| `Retrieval` row deleted | 2 "not recorded" problems | fail (correct) |
| `PRF_ENABLED=1` | mismatch | fail (correct) |
| upper-case hash, `RETRIEVAL_FLOOR=0` vs `0.0` | `[]` | pass (fine) |

- Mutation checks (each change reverted after its run):
  - In `retrieval_by_prf`, `ev.PRF_ENABLED = flag` replaced by `pass`: the 3 PRF tests **still pass**.
  - The `finally` restore replaced by a restore after the loop (no restore on exception): the 3 PRF tests **still pass**.
  - `run_phase` made to always refuse: `test_run_phase_defence_consults_the_same_gate` fails (good).
  - `main` made to skip the gate: `test_live_gated_phases_list_the_problems_when_the_freeze_is_missing` fails (good).

## Critical issues

1. **The gate fails open on a TBD placeholder in lower or mixed case.** `eval/run.py:485`: `elif got[key].upper() != "TBD" and not eq(...)` skips the comparison for any casing of TBD. It relies on the row-level scan at `eval/run.py:470` (`re.search(r"\bTBD\b", v)`) to catch it, but that scan is case-sensitive. So `extract:v3=tbd` or `PRF_ENABLED=Tbd` gives `[]`, and live E1-E4/R1/R2 are allowed with no prompt hash or flag recorded. This is the one thing the gate exists to stop. **Fix:** remove the `upper() != "TBD"` exemption, so a TBD value is reported as a mismatch ("tbd but the code has ..."). Also add `re.I` to the row scan at line 470. Add a parametrised case with `=tbd` to `test_each_freeze_mismatch_is_reported`.

2. **Duplicate keys and duplicate rows are settled silently, last one wins.** In `eval/run.py:478` the dict comprehension `{m.group(1): ...}` keeps the last token for a repeated key. `_config_rows` at `eval/run.py:460` keeps the last row for a repeated label. A record such as `CHUNK_PAGES=9 ... CHUNK_PAGES=5` passes, yet a reader of EVAL.md sees two values. For a pre-registration record, ambiguity should fail closed. **Fix:** report a problem when a key appears more than once in a checked cell, or when a row label repeats in the section. Add a test for each.

3. **Two new tests pass even when the behaviour they name is broken.** Both are in `app/backend/tests/test_tender_retrieval_eval.py`.
   - `test_retrieval_by_prf_both_scores_each_setting_and_restores_the_flag` (line 212): on a 2-document tenant, PRF on and off rank the same. So the assertion that "the off block equals a plain run with the flag off" holds even if the flag is never toggled (mutation 1 survives). **Fix:** monkeypatch `R.retrieval_diagnostic` with a stub that records `ev.PRF_ENABLED` on each call. Assert `[True, False]` for `both`, `[False]` for `off`, `[True]` for `on`, and that the flag is restored. Or use a corpus where PRF changes the ranking.
   - `test_retrieval_by_prf_restores_the_flag_when_scoring_raises` (line 235): the stub raises in the first (`prf_on`) block, while the flag is True, which is also the saved value. So the test cannot tell restore from no restore (mutation 2 survives). **Fix:** raise during the `prf_off` block (call with `"off"`, or raise on the second call) and assert the flag is True afterwards.

## Suggestions (not blocking)

- **The gate does not check "committed".** It compares the working-tree EVAL.md with the working-tree code. Both could be edited and left uncommitted, yet the refusal message says "and committed". Consider requiring `git status --porcelain -- EVAL.md app/backend/app/tender/` to be empty for live gated phases. Or change the message so it does not promise this.
- **Settings outside the gate's scope:** `APP_PASSAGES`, `TOP_K`/`PER_DOC`, the RM3 parameters (`PRF_FB_DOCS`, `PRF_FB_TERMS`, `PRF_ORIG_WEIGHT`), `TOKEN_BOOST`/`CODE_BOOST`, and `CHECK_CAP`. The claimcheck cap is gated through `CLAIMCHECK_SPEC.max_output_tokens`, which today is `CHECK_CAP`. All of these change E-phase results. The brief scoped the listed tokens only, so this is a judgement for the Studio Lead. Adding them as tokens costs little.
- **Row lookup by prefix** (`k.startswith(label)`, `eval/run.py:474`): today `Retrieval` resolves to the right row because of dict order. Matching on the exact label (or the label followed by " (") would be less fragile.
- **`--prf both` without `--labels` writes `retrieval.json`** with a different shape ({labels_sha256, prf_on, prf_off}), replacing the documented tuning diagnostic. Consider defaulting to a separate file name whenever `--prf` is not `current`.
- **Silently ignored flags:** `--labels`, `--prf` and `--out` do nothing on non-retrieval phases. A usage error would be clearer.

## What is correct

- A missing row or token fails closed. Lookups use `config["prompts"]` plus `config["claimcheck_prompt"]`, so every spec the harness calls (extract, draft, shorten, claimcheck) must be listed. A prompt left out of the row gives "not recorded".
- `main` and `run_phase` call the same `current_freeze_problems()`, and an unreadable EVAL.md returns a problem, not `[]`. Non-gated, non-live phases (`config`, `retrieval` with `--live`) still exit 3, as before.
- T1-T3 (live and dry) and the default `retrieval` path (`--prf current` calls `retrieval_diagnostic` exactly as before, and still writes `retrieval.json`) are unchanged. The existing tests all pass.
- `PRF_ENABLED` is read only at `app/tender/evidence.py:170`, at call time, and nothing caches it. Toggling the module global inside `try/finally` in a single CLI process affects only the retrieval scoring. No model call is made.

---

# Re-review: head 452c8db (code in 3805b9e), 2026-11-29

## Verdict: PASS

I checked out 452c8db in its own worktree, used my own Postgres DB `review_t219b`, and ran with the Azure env unset. The main checkout was not touched.

## Evidence

- **Full backend suite** (`tests/`, Python 3.13): **1497 passed, 1 skipped, 0 failed, exit 0.** This matches the builder's report.
- **The gate on the branch's EVAL.md:** `freeze_problems(EVAL_MD.read_text())` returns `[]`, and so does `current_freeze_problems()`. Every token matches `run_configuration()` (the same data as `python -m eval.run config`):
  - prompt hashes: extract:v3 e67f2d11..., draft:v1 b5ac0b81..., draft:v1-shorten cfbf44c2..., claimcheck:v2 cdfda564...
  - efforts and caps: low/6000, low/4000, low/1500, low/6000
  - TOP_K 8, PER_DOC 3, APP_PASSAGES 8, RETRIEVAL_FLOOR 0.0, PRF_ENABLED False, RM3 10/10/0.5
  - CHUNK_PAGES 5, OVERLAP_PAGES 1
- **The PRF decision is supported by the data.** `eval/heldout_retrieval_labels.json` has sha256 3d004fc3..., which equals `labels_sha256` in `eval/results/retrieval_heldout.json`. In that file:
  - PRF on: recall 0.748, primary hit 0.942, all-primaries 0.808
  - PRF off: recall 0.738, primary hit 0.962, all-primaries 0.885
  - 52 questions scored.

  The pre-agreed rule switches PRF off if held-out recall or primary hit is lower with it on. Primary hit is lower, so `False` is correct. EVAL.md, the DESIGN 4.2 decision and the amendment line all quote the same numbers.

## Each earlier item, with a mutation test

I made each change to the code below, ran `test_tender_eval.py` and `test_tender_retrieval_eval.py`, and reverted.

| Item | Mutation | Result |
|---|---|---|
| 1. TBD in lower or mixed case | `upper() != "TBD"` exemption put back and the row scan made case-sensitive | killed: `...mismatch_is_reported[PRF_ENABLED1]` and `[extract:v3_1]` fail |
| 2a. Duplicate row label | duplicate-row problem dropped | killed: `[more than once1]` |
| 2b. Duplicate key in a cell | duplicate-token problem dropped | killed: `[more than once0]` |
| 3a. PRF flag not toggled | `ev.PRF_ENABLED = flag` replaced by `pass` | killed: 3 tests fail |
| 3b. Flag not restored on exception | `finally` replaced by a restore after the loop | killed: `...off_block_raises[True]` fails |
| Real gate | `current_freeze_problems` always returns `[]` | killed: `test_main_refuses_live_e1_against_an_unfrozen_eval_md_with_the_real_gate` fails |
| `--prf` without `--labels` | `--out` check removed | killed: `test_main_prf_without_labels_needs_out...` fails |

Other fixes:
- Row lookup now uses the exact label (`rows.get(label)`), so the prefix issue is gone.
- The gate now also covers TOP_K, PER_DOC, APP_PASSAGES and the three RM3 parameters, each with a mismatch test.
- The refusal message no longer claims "committed". It now says "commit it before a scored run".

## Does the autouse fixture mask a real failure? No.

`_gate_closed_by_default` applies to the whole of `test_tender_eval.py`. It replaces `current_freeze_problems` with a gate that refuses, so it can only make tests stricter.

The real gate is still tested in three ways:
1. `test_the_committed_eval_md_passes_the_freeze_gate` calls `freeze_problems` on the real file and calls `_REAL_GATE()`, the function saved at import before any patching. It is also a tripwire: any later change to a prompt, cap or retrieval constant without a dated EVAL.md amendment makes it fail.
2. `test_main_refuses_live_e1_against_an_unfrozen_eval_md_with_the_real_gate` runs the real gate against an unfrozen copy of EVAL.md. The mutation that forces the real gate open is caught by this test (row "Real gate" above).
3. `test_an_unfrozen_eval_md_fails_the_freeze_gate` checks the unfrozen copy directly.

## Notes (not blocking)

- **Merging this to main opens the live gate for E1-E4, R1 and R2.** After that, the only remaining stops are the env vars, the ledger and the budget preflight. That is the intended effect of the freeze, but the Studio Lead should merge knowing it, and should record the freeze commit hash in EVAL.md as the status line promises.
- **Stale history text:** the long "Retrieval diagnostic" row still ends its slice 4 history with "so `PRF_ENABLED` is True". The Retrieval row, the DESIGN decision and the amendment are the current record, but one dated line in that row would remove the ambiguity.
- **Copy of my review committed:** `reviews/T-219-freeze-review.md` on the branch holds the first review. Consider adding this re-review to it when merging.
