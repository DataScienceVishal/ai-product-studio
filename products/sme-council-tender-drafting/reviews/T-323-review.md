# Review: p/sme-council-tender-drafting/T-323 at 1a3faad9 (slice 1, offline)

Reviewer: reviewer agent, 2026-12-04. Scope: `git diff main...1a3faad9 -- products/sme-council-tender-drafting` (draft:v4 inactive, eval/tune_v4.py driver and scorer, tuning_v4 budget group, test updates, T-323-build.md). Sealed set eval/probes/T-323/ was not read; it was only loaded through `tune_v4.load_items` and checked with booleans/counts.

## Verdict: CHANGES

Two blockers: the v4 prompt's worked example is taken from a held-out scored sheet and is present in the sealed set, and the funded $0.15 cannot run the documented experiment (v2 k3 + v4 k3), so v4 would get nothing. Both need fixing before the live run because the set is sealed: once v4 is run on it, a fix or a scorer change cannot be measured blind on that set again.

## Evidence

- Targeted tests on an exported snapshot of 1a3faad9 (git archive, no checkout):
  `PYTHONPATH=../.. python3.13 -m pytest -q -o addopts="" -p no:cacheprovider tests/test_tender_draft_v4.py tests/test_tender_l4.py tests/test_tender_l3.py tests/test_tender_eval.py`
  -> `326 passed, 1 skipped in 43.76s` (the skip is `test_l4e2_preflight_passes_on_the_real_budget_and_ledger`: "scored_l4 has live spend", which predates T-323).
- SHAs: v1..v3.5 unchanged (diff to draft.py only adds lines after v3.5; `R.current_freeze_problems() == []` is pinned in the new test); v2 = c87c456a...; v4 = 8868802c...; DRAFT_SPEC is still v2.
- Budget, real ledger (per group cap / spent): scored_l4 0.82 / 0.572, tuning_v4 0.15 / 0.000, sealed_m3 0.45 / 0.3995, closed groups all within the cent; sum of caps = 6.00 exactly (1.27+0.85+0.48+0.59+0.82+0.21+0.44+0.23+0.13+0.38+0.45+0.15); total spent 5.4963. budget.json, ledger.APPROVED_GROUPS and the notes agree.
- Refusals: `run` without --live -> exit 2; without --items -> 2; missing file / TR07 id -> 3, and no results dir is created (tests cover this). `S01:q1` (the drafting held-out id form `{stem}:{ref}`) is refused; `tr07` (lower case) and `S01_q1` are not (minor, below).
- Live path: `cmd_run` hands over to `tune_v2.cmd_run` with the patched module globals (OUT t323, PHASE T9, TaskCapLedger.task_cap 0.15, plan replaced, PROBE_FILE None), which keeps missing-env refusal, local-DB check, per-call ledger holds under lock, the tuning_v4 group cap and the closed-group check. The task baseline (eval/results/t323/start.json) is shared by both spec runs, so 0.15 is the cap for v2 + v4 together.

## Critical issues

### C1. v4 example is held-out/scored-sheet text and appears in the sealed set
`app/backend/app/tender/draft.py` (new `_V4_SELFCHECK`, step (b)): `a passage about "any subcontractor" is not "contractors", "one site" is not "our sites"`.
- `reviews/L4E2-spot-check-20.md:173` (the L4 E2 scored sheet): "Checker's note: borderline yes: E-6 says 'any subcontractor'; claim says 'contractors'". The example is that exact sheet failure.
- `demo-data/evidence/06-health-and-safety-policy.md:15` (the firm evidence that is retrieved): "any subcontractor must show insurance..."; "any subcontractors" also occurs in `demo-data/pack-sources/S01-...md:269`, "one site" in S01:84.
- Loaded through the loader only: `"any subcontractor" in json.dumps(load_items(sealed)).lower()` -> True; `"contractors"` -> True.
Why it matters: the brief requires v4 to be generic with no E2 sheet sentences. The example coaches the model on the exact substitution the held-out sheet and the sealed items test, so a v4 win on T-323 would be partly leakage, and the sealed set can't be re-used blind afterwards.
Fix: use an invented, out-of-domain example whose words are not in demo-data/, eval/keys, the reviews/*spot-check* and E2/L3/L4 sheets, or the sealed items (for example "'any visitor' is not 'guests'; 'one depot' is not 'our depots'", after checking it with grep). Add a test that fails if any quoted example phrase in `_V4_SELFCHECK` occurs in demo-data/evidence, demo-data/pack-sources, or the review sheets. The current fixed-word test (`test_v4_has_no_held_out_wording`) cannot catch this.

### C2. The $0.15 group cannot run the documented v2 k3 + v4 k3 comparison; v4 would get nothing
`eval/tune_v4.py` preflight on the sealed file (loader only): `items 18, calls 108, worst_per_call 0.00931, worst_total 1.005, expected_total 0.465, cap 0.15, expected_within_cap False`. Measured from the ledger, past drafting tuning calls cost on average $0.0027 (T3 to T7: 0.00263 to 0.00289 per call), so 108 calls are about $0.29. TaskCapLedger refuses a hold once used + 0.0093 > 0.15, so about 50 calls complete in total. T-323-build.md says to run `--spec v2 --k 3` (54 calls, about $0.146) and then `--spec v4 --k 3`: the v2 run uses up nearly all of the cap and stops near its end, and the v4 run is refused almost at once. That is $0.15 spent with no comparison. `cmd_run` ignores its own preflight result (`expected_within_cap`).
Fix (Studio Lead decision): either (a) use k=1 for both specs (36 calls, about $0.10 at the measured rate, which fits), or (b) fund about $0.35 (scored_l4 has 0.248 free, and L4 is done). Whichever you choose, make `run` refuse (exit code, no call) when the expected cost of the run, at a measured per-call rate (EXPECTED_OUT_TOKENS of about 1100, not 1500), exceeds the task cap still free. Preferably also interleave v2 and v4 per item, or reserve half the cap per spec, so a stop never leaves one prompt unmeasured. Update T-323-build.md to match.

## Suggestions (fix before the live run where cheap: the scorer should be frozen before anyone sees sealed outputs)

S1. Scorer false negatives on cited sentences (`tune_v4._sentences` / `score_draft`). Hand-made checks:
- `"We audit any subcontractor yearly [E-1, E-2]."`: A4 counts it as resolved (uncited 0), but `subparts_covered` is 0 because `[E-\d+\]` does not match a multi-id bracket. Use `cite.cited_ids(s)` (the shared parser) for "is cited".
- `"Audit pass rate 99.5% for any subcontractor [E-1]."`: `subparts_covered` is 0 because the decimal splits the sentence and "Audit" ends up in an uncited fragment. These are exactly the figure sentences that v4 step (c) targets. Reuse `draft.SENT_BREAK` or `split_claims` instead of a new splitter.
S2. Markers count as content. `must_not_claim` matches inside a marker (`[NEEDS FIRM INPUT: confirm whether every site is covered]` gives the hit `['every site']`), which penalises the prompt that writes more and better markers, i.e. v4. `scope_terms` are satisfied by a marker alone (`"...contractors [E-1]. [NEEDS FIRM INPUT: any subcontractor list]"` gives no violation). Score both on marker-stripped text and, for scope, on cited sentences only.
S3. Non-answerable sub-parts: one marker anywhere covers all of them (the test case with 2 non-answerable sub-parts and 1 marker gives covered 3/3). The sealed items currently have at most one non-answerable sub-part each (0 items with more than one, checked by count), so there is no effect today. Still, count markers >= non-answerable sub-parts so the metric matches v4 rule (a).
S4. `test_tender_l4.py` shadows the shared `cfg` fixture with a 0.97 variant. The logic tests it feeds (reserve arithmetic on tmp ledgers) are synthetic, so this does not hide a defect in the mechanism. It does hide a real behaviour change: on the real budget and ledger, `preflight_scored(ledger, "L4E2", ...)` now raises `BudgetExceeded: scored_l4 reserve $0.25 is below the reserve still needed from L4E2: $0.30` (it passed at 0.97), and a fresh ledger now refuses ($0.82 < $0.87). This is acceptable because L4 is finished (BOARD 06:00Z) and no rerun is planned. Rename the fixture (for example `cfg_l4_097`) so the override is explicit, and add one test that pins the new refusal on the real config, so a future L4 rerun fails loudly with a pointer to the decision.
S5. `HELD_OUT` is case-sensitive and anchored on `S0[159]\b`: `tr07` and `S01_q1` pass. Use `re.I` and `S0[159](?!\d)`.
S6. Prompt wording: (a) says "a cited sentence, or exactly one marker", while (c) and v2 rule 2 require a cited figure AND a marker for partial figures. Write "(and, if only partly covered, exactly one marker)" so the self-check does not tell the model to drop the marker it added under (c).
S7. `score_tag` drops rows whose id is not in the items file without counting them. Report `unknown_rows` so a wrong `--items` file can't produce a quietly small report.

## What is fine
- v4 = v2 rules 1-4 byte-for-byte, with the check inserted before the JSON line (asserted); no new numbered rules; inactive; SHAs distinct.
- No spend path without `--live` and `--items`; per-call holds, group cap, task cap and closed groups are all inherited unchanged from the reviewed tune_v2/ledger code.
- Budget arithmetic is exact, and no group is over its cap on the real ledger.

## Re-check 1 (5d2e858a, diff 1a3faad9..5d2e858a): CHANGES

Reviewer, 2026-12-04. Studio Lead decisions taken as given (tuning_v4 0.30, scored_l4 0.67, total 6.00; k=2 per prompt; DS14 out of the verdict). Sealed set read only through `tune_v4.load_items`.

### Evidence
- Targeted tests on an exported snapshot (git archive of the product and state/): `335 passed, 1 skipped in 52.63s` (skip = the pre-existing real-ledger L4E2 one).
- C1 resolved. New example "any visiting surveyor"/"surveyors"/"one yard"/"our yards": 0 hits under demo-data, eval/keys, eval/replay_data, eval/results, reviews (grep -ril). `test_v4_example_phrases_are_not_in_demo_data_or_library` added. DS14 excluded via `EXCLUDE_FROM_VERDICT` and reported separately (test present).
- C2 resolved. Preflight on the sealed file (loader): `items 18, k 2, specs 2, calls 72, expected_total 0.1944, cap 0.30, expected_within_cap true`. `run` now refuses with exit 4 before any call when items x k x 0.0027 exceeds the cap still free in tuning_v4 (test present). v2 k2 needs 0.097, then v4 k2 needs 0.097 of the ~0.20 left: both complete.
- S2-S7 resolved: markers stripped for must_not_claim and scope (marker-only scope now counts as dropped; marker text no longer gives a hit), coverage = min(1, markers/non-answerable) (1 marker with 2 non-answerable sub-parts gives 2.0 of 3, 2 markers give 3.0), `unknown_rows` reported, HELD_OUT matches `tr07`, `S01_q1`, `S01:q1`, not `S010`/`S02`/`DS01`; S4 fixture renamed to `cfg_l4_historical_caps` and `test_l4e2_preflight_refuses_on_the_real_budget_and_ledger` added; S6 wording fixed.
- S1 partly resolved: `[E-1, E-2]` and `99.5%` now score as covered.

### Critical issue

C3. Scorer misattributes citations placed after the full stop, which is how the current v2 drafter usually cites.
`eval/tune_v4.py` `_sentences`: `re.split(SENT_BREAK, ...)` uses the raw regex, but SENT_BREAK deliberately splits *before* a cite that follows a stop; the reattachment is done in `draft.split_sentences` (the `_cite.LEAD` branch), which the scorer does not call. Its docstring ("a glued citation stays with its sentence") is wrong.
Hand-made check:
`score_draft({"scope_terms":["twice daily"],"subparts":[{"answerable":True,"support_terms":["touch points"]}],...}, "We wipe touch points twice daily in public buildings. [E-17] Our team is trained. [E-18]")`
-> `subparts_covered 0, scope_dropped 1, scope_draft_violation True`, while A4 on the same text says `uncited 0`. `_sentences` gives `['We wipe ... buildings.', '[E-17] Our team is trained.', '[E-18]']`: every citation moves to the next sentence.
How common: drafts with a citation after a stop, from non-sealed results: L4 58/75, t238 50/69, t233 55/75, L3 76/95. So most v2 drafts would score near 0 on sub-part coverage and fail scope regardless of content, and the v4-vs-v2 verdict would mostly measure citation placement. The sealed set is single-use, so this must be fixed before the live run.
Fix: build sentences with `draft.split_sentences(_strip_markers(text))` (or `split_claims`, as A4 does), and add a test with the "sentence. [E-17] Next. [E-18]" and glued ".[E-17]" forms asserting coverage 1 and no scope violation.

### Suggestions
- T-323-build.md "How to run" still reports `v2k3 v4k3`; change to `v2k2 v4k2`.
- The exit-4 check uses the group's total spend rather than the T-323 task baseline; equivalent today (tuning_v4 is new) but say so in a comment.

### Verdict: CHANGES (C3 only; C1, C2 and S2-S7 are resolved)

## Re-check 2 (4e4b48e4, diff 5d2e858a..4e4b48e4): PASS

Reviewer, 2026-12-04. I did not read the sealed items.

### Evidence
- Targeted tests on an exported snapshot (git archive 4e4b48e4): `336 passed, 1 skipped in 66.99s`. The skip is the same pre-existing real-ledger L4E2 one. The new test is `test_t323_c3_citation_after_full_stop_stays_with_its_sentence`.
- C3 is resolved. `_sentences` now calls `draft.split_sentences(_strip_markers(text))`, so the `_cite.LEAD` reattachment applies. I ran hand-made answers through `score_draft`. The item has scope "twice daily", must_not_claim "every site", two answerable sub-parts and one non-answerable sub-part:
  - `buildings. [E-17] Our team is trained. [E-18]` gives `['... buildings. [E-17]', 'Our team is trained. [E-18]']`, cov 2.0/3, no scope violation, uncited 0.
  - The glued `.[E-17]`, `. [E-1][E-2]` and `.[E-1][E-2]` forms give the same split and the same scores.
  - A marker on its own line between sentences, `[E-17]\n[NEEDS FIRM INPUT: confirm every site is covered]\nOur team ...`, gives cov 3.0/3 and markers 1. There is no must_not_claim hit from the marker text, and the marker does not leak into either sentence. Putting the same marker inline between the sentences gives the same result.
  - The negative controls still fail: an uncited first sentence gives a scope violation, cov 1.0 and uncited 1. A real claim "We cover every site. [E-3]" gives the must_not_claim hit `['every site']`.
- The example-phrase test skips `reviews/T-323*`. That is reasonable: the only matching file is `T-323-review.md`, which quotes the example on purpose. The test still scans every other review, plus demo-data and library_passages. Nit: a prefix match would also skip a future `T-3230*` file. That is harmless, but `f.name.startswith("T-323-")` would be exact.
- The suggestion on T-323-build.md is done: it now says `v2k2 v4k2`.

### Verdict: PASS. The merge still needs the full suite green on 4e4b48e4. I did not run it.
