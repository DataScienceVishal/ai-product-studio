# T-316 code review (branch p/sme-council-tender-drafting/T-316 vs main)

**Verdict: PASS**. Reviewed head 56957ebe (includes security S1 fix). No critical issues. The suggestions below are non-blocking.

## Summary
- `claimcheck.py` rule 6, first branch: an uncovered sentence with no citation and no `fact_triggers` hit is now `unsupported` / `rule` / `UNCOVERED_FACT_FREE_REASON` instead of `unchecked`. That matches the intent in T-316-build.md, the ADR 0002 amendment (2026-12-03) and the last DECISIONS entry (run b110).
- `eval/score_attest.py` `score()` now refuses unless the result ids are exactly the probe ids with no duplicates (S2). New tests cover S3 (`hard_reason == error:<type>`) and S4 (`surfaced == len(invented)` and at least 15).

## Evidence
- Targeted files on fc265b99: `test_tender_claimcheck_t316.py test_eval_score_attest.py test_tender_claimcheck.py test_tender_claimcheck_t252.py`: **229 passed** (24 s, local Postgres, py3.13 venv).
- Full backend suite on fc265b99 (`pytest -q -n 4 -o addopts=""`): **8811 passed, 1 skipped, 46 xfailed, 0 failed** (529 s). This matches the build note.
- On head 56957ebe (only the reason string and one test changed after fc265b99), the same four files plus `test_tender_t312.py`: **325 passed**.
- **Differential check that no other path changed.** I pulled 3,911 distinct string literals from `tests/*.py`. Each one went through `apply_rules` with main's `claimcheck.py` and with the branch's, two ways: alone with no claims, and after a supported cited claim. That is 7,822 runs. 3,023 entries changed (1,487 distinct sentences), and **every one changed the same way**: `unchecked` with "No claim covered this sentence." became `unsupported`, `rule`, `cited_ids == []`, with the new reason. No other verdict, reason or entry count changed. So these still return `unchecked` on both versions: cited uncovered sentences, fact-bearing ones, partial-clause, "No claim covered the facts", and everything that leaves the opinion pass as `opinion`. (Script: scratchpad, not committed.)
- **Offline replay of eval/results/t315/v2.jsonl** with eval/probes/T-315/probes.json. Exactly 5 claims flip, all on honest drafts (S315-06 x3, S315-13 x2). Invented drafts are unchanged: 10 are hard `contradicted`, 5 attestable, BAR1 PASS 15/15, BAR2 PASS. The build note's numbers hold, and so does "catch rate unchanged" on this set.

## Checks
- **Opinion cap pass (unc_ops): unchanged.** It rewrites `out[i]` whatever its verdict, so within the cap it still gives `opinion` ("We care about the quality of our work." -> `opinion`, checked). Over the cap, or with no supported claim for an `ro` sentence, the entry now stays `unsupported` (attestable) instead of `unchecked`. That is what the ADR intends, and the 7-sentence over-cap test shows it.
- **Gap markers:** `fact_triggers` blanks `[NEEDS FIRM INPUT: ...]` through `_BLANK_KEEP`, so marker text never counts as a fact. A fact hidden inside a marker ("[NEEDS FIRM INPUT: 2 hours]") is therefore attestable. Security S4 already records this as accepted: the marker is a placeholder and the export tells the user to remove gap markers.
- **Existing tests changed:** three, each justified by the new verdict, and each still asserts `blocking()`. One is in test_tender_claimcheck.py (the cited sentence still asserts `unchecked`). Two are in test_tender_claimcheck_t252.py (M3 guarantee sentence, uncovered opinion sentence). In test_eval_score_attest.py, existing `score()` calls now pass matching probe sets. That is required by S2 and does not weaken the asserts: `rows[:14]` now uses a 14-probe set and still expects FAIL.
- **Security:** the gate still blocks until the owner attests. `counts_as_attested` requires `ATTESTATION_ENABLED`, and the switch-off tests cover the export gate. The attestation route is unchanged. The worded-fact exposure is security S2, accepted as risk and recorded in the ADR.
- **Performance:** one extra `fact_triggers` call per uncovered sentence, which is negligible. `ids.count` in the S2 check is O(n^2) but only over about 30 rows.

## Critical issues
None.

## Suggestions (non-blocking)
1. **Stale wording after S1.** Three places still say the sentence holds "no figure, name or code", which S1 removed from the user-facing reason: the comment at `claimcheck.py:3158`, the docstring of `test_tender_claimcheck_t316.py:1`, and `T-316-build.md:4`, which quotes the old reason string. Reword them to "no `fact_triggers` hit" so the next maker isn't misled.
2. **Reason and label disagree.** The new reason starts "Not checked:", but the verdict is `unsupported`, and the UI labels it "Unsupported" (red) while real `unchecked` is "Not checked" (amber). Start it with something like "No claim covered this sentence..." so the label and the reason agree.
3. **Weak asserts in the new tests:**
   - `test_opinion_pass_still_turns_pure_opinion_into_opinion` accepts `opinion` or `unsupported`, but the result is deterministic (`opinion`). Assert it exactly, so a cap regression fails the test.
   - `test_over_cap_stays_unsupported_not_unchecked` should assert that the entries are `unsupported` (they all are), not "opinion or unsupported". Pair it with a within-cap case that asserts `opinion`.
4. `test_attested_gate_no_longer_blocks` only calls `counts_as_attested` and repeats the previous test. Rename it, or drive it through `export_allowed` / `codes()` as `test_switch_off_export_gate_blocks_new_unsupported` does.
5. Security S2 and S3 (number words, lower-case names, acronyms, Unicode digits) should land before the next sealed eval. A stricter predicate for this branch, such as `fact_triggers` plus `fact_tokens`/number words/`_CRED_NOUN`, would keep most worded facts hard and still free S315-06/13. Worth trying on the replay.
