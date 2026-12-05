# T-340 review: claimcheck v4 (inactive), Q-23 ledger path, t340_live driver

Reviewer, branch `p/sme-council-tender-drafting/T-340` at a0811d59, compared with `origin/main`. No model call was made. I did not read eval/probes/T-340 or the T-340-sealed branch.

## Verdict: PASS (with one required follow-up, M1, before or with the commit of the live ledger rows)

The money path is sound. Q-23 spend cannot pass $0.50, Q-19 checks are not weakened, and `--accept-worst-case` only skips the start-up estimate, not the per-call hold. The driver uses the exact app path with no cache and no ai_usage write. v2 is still active and its SHA is unchanged. This PASS assumes the full suite now running in /home/user/wt-t340 comes back green. Record its counts in reviews/T-340-build.md.

## What I checked (the focus list)

1. **Ledger caps (pass).** `APPROVALS` (eval/ledger.py:70-73) pins Q-23 to answer B, total 0.50, groups `{"sealed_t340": 0.50}` and no closed groups. `load_budget_config` checks the following, in order:
   - the question is in APPROVALS (ledger.py:130);
   - the answer matches (:133);
   - the question is answered with that option in state/QUESTIONS.md, reading only the header line, unchanged (:135-139);
   - the model is the approved one (:141), total equals the pinned figure (:151), group names and caps equal the pinned table (:166), groups sum to the total (:168), and the closed set matches exactly (:170).

   If a budget file is edited, it is refused; tests cover each case (test_eval_ledger_q23.py:54-61). For Q-19 nothing changes except that the L4 preflight fields are now read only when `qid == "Q-19"` (:173-182). That branch still requires them for Q-19, and loading the Q-19 config with Q-23 answered B is refused (test :102-109). Hold and settle under `flock` are unchanged (`reserve` :251-279). A failed call with zero tokens is still charged its worst case (:315-318). The Q-23 header in state/QUESTIONS.md on main reads `answered B 2026-12-05T00:22:36Z`.
2. **`--accept-worst-case` (pass).** It changes only `check_preflight` (t340_live.py:91-99), which still refuses when the expected cost is over what is left. Every call still goes through `LedgerBudget.hold`, which leads to `Ledger.reserve`, which runs the group and total cap check under the lock. I ran a scratch check (no network, fake provider, temporary ledger): 200 items x 2 specs with `check_preflight` replaced by a no-op.
   - Run 1, successful replies: stopped with exit 8 at **$0.49 spent** (56 calls), refused at the hold.
   - Run 2, every call failing with zero tokens: exit 9 after 2 calls, both settled with `charged_worst`.
3. **App path (pass).** `run` calls `M.check_with_spec` (run_m3.py:84-98). That is `cc.check_payload`, then `llm.run_task(spec, ..., sessions=no_cache_sessions, allow_double_cap=False)`, then `cc.apply_rules`, with `cc.blocking` at t340_live.py:162. `provider.cacheable = False` is set at :138. `_NoCache` returns no cache hit and writes nothing. The ledger imports nothing from `app` and never calls `reserve()` on the app budget, so no ai_usage is written. Passages are collapsed and cut exactly like `claimcheck.live_passages` (claimcheck.py:4303 matches t340_live.py:54). The live provider is the shared `R.build_live_provider` (headroom 0, checked_price), and the run refuses with exit 6 without the env.
4. **Active spec (pass).** `CLAIMCHECK_SPEC` is untouched. Its SHA, computed on the branch, is `cdfda5647c84a8b006d73920ab334cd83e627a42cdd4b68c70705320bf84299a`, which equals the pinned value. The freeze gate is clean (test_tender_claimcheck_t340.py:70-74). `check_draft` sends v2 and not v4 (:77-82).
5. **v4 prompt (pass).** It is generic: categories only, plus the six quantifier examples, with no domain word lists. It is inserted before "Do not skip a claim ...", leaving the v2 text otherwise intact. It is 1,116 characters (ASCII, so 1,116 bytes), so 1,116 + 200 < `CHECK_SYSTEM_BYTES` (2000), and the module assert holds (claimcheck.py:99-100).
6. **Tests (mostly meaningful; see M1 and S1).**

## Findings

**M1 (Medium; must fix before or in the commit that adds live rows to eval/ledger_q23.jsonl).** `tests/test_eval_ledger_q23.py:123`, `assert not T.LEDGER.read_text().strip()`, checks the real, committed ledger file. After the live run appends hold and settle rows and they are committed, this test fails permanently, and the suite goes red on main. Fix: point the dry run at a temporary ledger, or record the ledger's size or SHA before `T.main([... "--dry" ...])` and assert it is unchanged afterwards.

**L1 (Low).** A `Ledger` is not tied to the approval it was built for. Nothing stops `Ledger(LEDGER_Q23, <Q-19 cfg>)` or `Ledger(<a fresh path>, <Q-23 cfg>)`, and the second gives a new $0.50. Today every caller hard-codes the pair (t340_live.py:30-31, :121; run.py:788; run_m3.py:185; tune_v2.py:104; tune_v4.py:227), so this is not exploitable through the CLIs. Suggestion: add `"ledger": "ledger_q23.jsonl"` (and `ledger.jsonl` for Q-19) to `APPROVALS`, and refuse in `Ledger.__init__` when a non-dry ledger's file name does not match `cfg.approved_by`.

**L2 (Low).** Q-23 is approved for *one* sealed run, but `sealed_t340` is never closed. A rerun could spend whatever is left of the $0.50 (still capped). After the run, add `sealed_t340` to `APPROVALS["Q-23"]["closed"]` and set `"closed": true` in budget_q23.json, as was done for the Q-19 groups.

**L3 (Low, nit).** `scored_preflight_worst_usd` changed from required (`raw[...]`) to `raw.get(..., 0.0)` for every approval (ledger.py:188), including Q-19. No caller reads `scored_preflight_worst` today (grep found none outside ledger.py), so this is harmless. Keeping it required when `qid == "Q-19"` would make "Q-19 unchanged" literally true.

**S1 (Suggestion: test gap).** No committed test drives `t340_live.run` live with a fake provider and a real temporary ledger. My scratch check above shows the behaviour is right. A committed test would pin it: holds refuse at the cap with exit 8, `--accept-worst-case` does not bypass the hold, failed zero-token calls are charged the worst case and stop with exit 9 after 2, `provider.cacheable` is False, and a ModelMismatch propagates.

**Note (approval interpretation, not a code issue).** Option B of Q-23 named "about $0.50 more eval money later". The studio logged its reading that B approves that spend (state/DECISIONS.md and the Answer line in QUESTIONS.md). That is reasonable, since the option named the amount and Vishal chose it explicitly. The code holds the spend to exactly that figure.

**Cost decision (for the Studio Lead).** The build's preflight is 120 calls: expected $0.40, worst case $1.76. Since the holds make the cap hard, the risk is not overspend. The risk is that the run stops partway with exit 8 if v4 answers run long, which leaves an incomplete sealed set. A v4-only run (60 calls, about $0.20 expected) or v4 first then v2 would fit with margin. Note that `run` loops items first and specs second, so with v2,v4 both specs advance together.

## Test output

```
cd app/backend && PYTHONPATH=<product root>:. <scratchpad venv>/bin/python -m pytest -p no:cacheprovider tests \
   -k 't340 or ledger or run_m3 or t262p2 or tender_eval'
319 passed, 1 skipped, 9251 deselected, 1 warning in 46.95s
```
(The skip is tests/test_tender_l4.py:120, "scored_l4 has live spend", and predates this branch.)

Scratch accept-worst-case check (temporary ledger, fake provider, preflight disabled):
```
fail False rc 8 spent 0.49 settles 56 charged_worst 0
fail True  rc 9 spent 0.029 settles 2 charged_worst 2
```
Full suite: running in /home/user/wt-t340 at a0811d59 (not started by me). Its counts belong in reviews/T-340-build.md.
