# T-341 review: full-draft eval driver, Q-24 ledger approval

Branch `p/sme-council-tender-drafting/T-341` at 5b1f7814, diff vs origin/main. Reviewer did not open `eval/t341/sealed_set.json`,
`LABEL_CHECK.md` or `WRITER_NOTES.md`. No live call, $0 spent.

**Verdict: CHANGES** (two fixes before the one-shot run; both are small and need no new spend).

## Summary
The driver follows PREREG closely: v2 only (`CLAIMCHECK_SPECS["v2"]` is the same object as the app's `CLAIMCHECK_SPEC`), one call
per draft through `check_payload -> run_task(allow_double_cap=False) -> apply_rules(kept=) -> blocking`, passages cut with
`keep_lines(Limits().passage_chars)` and flattened exactly as `live_passages` + `check_draft` do. Scoring (caught = blocked AND a
blocking claim overlaps the plant; false block = blocked), the 14/20 and 3/10 bars, the scaling (floor / ceil, integer maths),
INCOMPLETE for missing drafts, one retry and the double-failure rule are all right. The Q-24 ledger design is sound: one file, so the
$0.50 total is checked over every row of `ledger_q23.jsonl` under one lock. The weak point is the overlap test: it is more lenient
than the app's own placement of a claim (C1). The second is that errors that are not a failed model call get finalised (C2).

## Evidence
- `pytest tests/test_eval_t341_live.py tests/test_eval_ledger_q23.py tests/test_tender_claimcheck_t340.py`: 71 passed.
- Every test file that imports the ledger or the run harnesses (ledger_q23, t341_live, draft_v3/v33/v34/v35/v4, eval, l3, l4,
  run_m3, tune_v2, claimcheck_t340): 665 passed, 1 skipped in 60 s.
- `preflight` on `fixture_dry.json`: 3 calls, expected $0.0130, worst $0.0442, left $0.3640 (= min(0.364 - 0, 0.50 - 0.135676)), OK.
- `run --dry` then `report --dry`: three rows, all blocked by `rule:unchecked`, labelled "dry run: rules only, not a result".
- `state/QUESTIONS.md` line 196: `## Q-24 (status: answered A 2026-12-10T22:48Z ...`, so `load_budget_config` accepts Q-24 A.
- Overlap probe (draft `We hold ISO 9001 [E-1]. We hold ISO 9001 across all 40 sites since 2001 [E-2]. Staff are trained [E-3].`,
  plant = sentence 2): `overlap_ok(draft, plant, "ISO 9001")` True, `"[E-2]"` True, `"We"` True, whole draft True.

## Critical issues

### C1. Overlap counts any occurrence of a repeated span; the app places the claim on one occurrence
`eval/t341_live.py` lines 121-129 (`overlap_ok`), used by `score_row` line 148.
`locate` returns every occurrence of the span and `overlap_ok` returns True if any of them touches the plant. But
`claimcheck.apply_rules` (claimcheck.py about line 4693) judges a model claim at ONE occurrence: the first whose sentence carries
its own `[E-n]` marker, else the first occurrence, and that is the sentence the user sees flagged. With a short span that appears
twice (a firm name, "ISO 9001", "24/7", a citation marker), a claim the app pins to an honest sentence earlier in the draft is scored
as catching the plant. The probe above shows a 2-letter span ("We") counts. Tender drafts repeat such terms, and with 20 planted
drafts one inflated catch moves the result across the 14 bar, in a run that cannot be repeated. This is the leniency the brief asked
about; the 12-character guard protects only the fallback path, not the located path.
(The fallback path itself is dead for real claims: rule 1 of `apply_rules` drops any model span that is not an exact substring of the
draft, and rule claims are whole sentences, so every scored span is found exactly. That part is fine.)
**Fix:** score a claim against the occurrence the app judges, using the same choice:
`occ = cc._occurrences(draft, span)`; `judged = next((o for o in occ if marks_of(o)), occ[0])` with `marks_of` and `sent_of` from
`sentence_spans` and `_cite.cited_ids` as in `apply_rules`; overlap = `judged` intersects a located range of the plant. Add tests:
a repeated short span judged at an earlier honest sentence must NOT count; the same span when the planted sentence is the first
marked occurrence must count. Also list, as a diagnostic (not part of the rule), catches whose span covers more than the planted
sentence's own sentence (a whole-draft span technically overlaps, but tells Vishal nothing about where the added wording is).

### C2. Errors that are not a failed model call are retried and then written as final failed drafts
`eval/t341_live.py` lines 310-341.
`except Exception` wraps the whole of `check_item`, so (a) an exception from `apply_rules` after a successful, paid call triggers a
second paid call and then, if it repeats, a final `error_type=failed` row (counted as missed / clean), and (b) an exception raised
before any call is made (`ensure_ai_enabled` on a tripped provider, a bug in `keep_lines` / `check_payload` / `build_user` for one
draft) also finalises the draft as failed with no call made. Because `_done` treats every written row as final, two such drafts are
lost for good and then exit 9 stops the run. PREREG's "fails twice" is about the model call; a local error or a disabled provider is
not the checker's result. In the app a rules crash fails closed through `apply_rules_guarded`, so it is not a missed draft there either.
**Fix:** keep the per-attempt budgets from the factory; write a `failed` row only when at least one hold was placed (a call was
actually made) in each attempt. If no hold was placed, stop the run without writing a row (new exit code) so a rerun retries it. Call
`apply_rules` outside the retry loop (run `run_task` inside the loop, rules once on its output); if the rules raise, stop the run
without writing the row rather than paying for a second call. Tests for both.

## Suggestions (not blocking)
- S1. Record the sha256 of `--items` in every row (or a header file) and refuse to resume a results file written for a different
  items file, so the committed results can be tied to the PREREG hash `b141f9b2...`.
- S2. A failed first attempt's tokens are charged in the ledger (and in the row's `usd`) but not in the row's `input_tokens` /
  `output_tokens`; `TaskFailed` carries `task_tokens`. Add them so the report's token total matches the dollars.
- S3. If attempt 1 fails and attempt 2 hits `BudgetExceeded`, no row is written, so a rerun makes two more attempts (up to 3 calls
  for that draft). Unlikely at the expected $0.13-0.20; worth a one-line note or writing the attempt count.
- S4. `budget_q24.json` phase lists are not pinned (only caps, closed set and total are). Money is safe (total pinned at $0.50 over
  the shared file, sub-caps pinned), but pinning `{"sealed_t340": ["T10"], "sealed_t341": ["T11"]}` in `APPROVALS` closes the gap.
- S5. Assert `cc.CLAIMCHECK_SPECS[SPEC] is cc.CLAIMCHECK_SPEC` in `check_item`, so a later change of the active spec cannot make
  this driver test a spec the demo does not use.
- S6. The driver uses `apply_rules`, not `apply_rules_guarded`. Same result unless a rule exceeds the time limit, in which case the
  app would block every sentence (and the driver would score it as caught by rule). Noting it in the report is enough.

## Ledger money check (asked)
- Total: Q-23 and Q-24 share `ledger_q23.jsonl`; `Ledger.reserve` sums every row (all groups, unsettled holds at worst case) under
  `flock` and refuses any hold that would pass $0.50. Total pinned at 0.50 in `APPROVALS` for both. Cannot exceed $0.50. OK.
- Split 0.136 / 0.364: pinned, sums to 0.50 (checked by `load_budget_config`), 0.136 covers the settled $0.135676. OK.
- `sealed_t340` closed under both configs; Q-23 config has no T11 phase. OK (tests cover both).
- Approval check: header regex on `state/QUESTIONS.md` matches `answered A`. OK.
- Caps, closed set, total and model cannot be changed from the json (tests edit the file and expect refusal). OK, see S4.
- Ledger path pinned to the committed file. OK.
- Worst case for 30 drafts (~$0.44) is above $0.364, so `--accept-worst-case` is needed; per-call holds stay the guard. Accepted.

## Re-check 1 (head 327b5687)

**Verdict: PASS.** Both critical issues are fixed. The sealed set was not opened, no live call was made and nothing was spent.

- C1 fixed. `judged_range` places a span on the one occurrence `apply_rules` pins: the first occurrence whose sentence carries a
  marker, else the first. It uses claimcheck's own `_occurrences`, `sentence_spans` and `_cite.cited_ids`. `planted_range` needs
  exactly one occurrence, and `load_items` refuses a plant found 0 or 2+ times. The fallback is gone. I re-ran the earlier probe
  (plant = sentence 2): "ISO 9001" now False, "We" False, "all 40 sites" True, "[E-2]" True (it occurs only in the planted sentence,
  so the app pins it there; correct). A whole-draft span is True and flagged by `wide_span_catch`, which is listed in the report.
  When the planted sentence is the first marked occurrence of a repeated span, it is True.
- C2 fixed. Retry wraps only `call_model`. `_CountingBudget` counts placed holds: an error with no hold placed exits 10 and writes
  no row. `prepare` errors exit 10. The rules run once, outside the loop, through `apply_rules_guarded`; a rules error exits 10 with
  no row and no second paid call. A failed row is written only after paid attempts.
- S1: every row carries `items_sha256`, and a mismatch is refused with exit 11. S2: failed-attempt tokens are added to the row
  (`failed_attempt_tokens`). S5: the driver asserts the v2 spec is the app's active spec. S6: `apply_rules_guarded` is now used.
- Tests: t341_live, ledger_q23, claimcheck_t340 and run_m3 give 102 passed. On the fixture, `preflight` is OK (expected $0.0130,
  $0.3640 left), and `run --dry` / `report --dry` work and print the sha.
- Remaining notes (not blocking): S3 (attempt 1 failed, then attempt 2 refused by the cap: no row, so a rerun makes up to 2 more
  calls) and S4 (phase lists not fixed in code) are unchanged; money stays bounded by the $0.50 total. Because of
  `apply_rules_guarded`, a rules timeout now blocks every sentence and would count as caught. That matches the app, but read
  `RULES_TIMEOUT_REASON` / `RULES_CRASH_REASON` in the per-draft reasons before quoting the result.
