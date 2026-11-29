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
