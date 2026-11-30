# T-253 STATUS (branch p/sme-council-tender-drafting/T-253; offline, no spend; NOT merged, needs reviewer)

- Code head 65152618 (this status line added after). Done: caps (300 requirements/pack, 200 packs/tenant, 3 live ai_tasks/tenant -> 429 ai_queue_full + Retry-After), 60/min limit on search, coverage, export, export-check, extraction stops at cap (flag cap_reached), nits: bad_citation gate reason, text_truncated flag, citation_unusable flag, BH-4 test merged. Settings: tender_max_requirements_per_pack, tender_max_live_packs, tender_max_live_ai_tasks, tender_heavy_reads_per_minute. Tests: tests/test_tender_caps_t253.py.
- Skipped: claimcheck.py:1383 pack_checked does not list bad_citation, so a pack citing an oversize id can read status ready (export and sign-off still blocked by the gate). Add it there.
- Suite on final tree: 2383 passed, 1 skipped, 0 failed, 2 xfailed; vitest 244 passed, tsc clean.

---

# T-246 STATUS (branch p/sme-council-tender-drafting/T-246; offline, no model call, no spend; NOT merged, needs reviewer)

- Done: generic figure-rule fixes in `claimcheck.py` (exact decimal scales `£3.82m`/`3.8k`; spoken figures "seventy-one per cent", "three point nine per cent"; figure in a parenthesis right after the quote; a table-cell quote measured against its row for `quote too short`) and review nits S7, S8, S11, S12, S14 (S13 docstring + strict xfail). Tests: `app/backend/tests/test_tender_claimcheck_t246.py` (invented examples, positives and negatives per fix; 38 of 86 fail on main's claimcheck.py). The spent T-245 probe text and eval/probes/T-247 were not opened.
- Replay (offline): replay_sheet, replay_checker L3 and replay_fallback are byte-identical to main (A6a 40/40, E4 10/130, E2 47, fallback 8/481, L2 A6c 15/28). The recorded data holds none of the fixed shapes, so these fixes can only be measured on a NEW sealed set. Report: reviews/T-246-replay.md; EVAL.md amendment added (next freeze only).
- Review CHANGES C1-C3 fixed (reviews/T-246-replay.md, Review round 1): source-side years loose, parenthesis supplies only the left neighbour, dash variants in number words. Replays still identical to main.
- Reviewer: check that no genuinely different number passes (negatives are in the test file), the parenthesis exemption (`_parens_after`, value-only match), the S7 change (sentence-start year with a word after it is now a count) and that `95%` vs `95 percent` is still a drift.
- Suite on final tree (after review fixes): 2317 passed, 1 skipped, 0 failed, 2 xfailed.
- Verify: Postgres 16 role studio/studio, python3.13 venv, `cd app/backend && env -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_API_KEY pytest -q -o addopts=""`; replays as in T-244.

---

# T-244 STATUS (branch p/sme-council-tender-drafting/T-244; offline, no spend)

# T-245 nits: R1/R2 fixed at 170dfc2c (suite 2203/1/0/1xf, replay_fallback 8/481, E4 A6a 40/40); needs reviewer re-check then merge
# T-245 nits IN PROGRESS (run 7362, branch p/sme-council-tender-drafting/T-245-nits, code head 73c82667, review 9b2ac270)
- Done: T-245 measurement on main (eval/probes/T-245/scores/REPORT.md, set SPENT). Branch fixes the three T-244 nits (1-to-1 phrase, own-label neighbour, years) plus review C1-C3. Suite 2187/1/0/1xf on 73c82667. Replays: fallback flags 11/484 -> 8/481, E4 40/40 kept, no catches lost.
- Re-review CHANGES (reviews/T-245-nits-review.md, Re-review section): R1 `_near_words` (claimcheck.py ~308) drops the figure's following words whenever ': <digit>' follows; drop only when the figure itself directly follows `label:` ("We had 12 vans" vs "We had 12 depots in the region: 4 north, 8 south" and vs "12 depots: 3 staffed" must flag). R2 dates: day+month no longer checked; require the same day and month next to the year within the row/sentence ("Approved on 12 March 2026" vs "Approved: 12 January 2026" must flag). Suggestions S6-S9 (e.g. _RATIO two-digit cap lets 1:100 through) optional.
- Then: reviewer re-check, full suite on the exact tree, merge to main. Do not open eval/probes/ while tuning.

- Done: figure fallback needs the same neighbour word for each claim figure the quote lacks (`_missing_in_context`; bare table-cell numbers exempt); partial-count full-count sibling clause (`_full_sibling`; "1 of 3 bin complaints escalated; all 3 resolved" backs "All complaints were resolved within 5 days"; the cause was the `within` clause being dropped by the performance skip, not the cue); strict xfail for "Our fleet is all electric and Euro 6". Tests: tests/test_tender_claimcheck_t244.py. EVAL.md amendment; reviews/T-244-replay.md.
- Suite on final tree: 2138 passed, 1 skipped, 1 xfailed, 0 failed.
- Replay: L2 A6c 15/28 unchanged, 0 new flags L2/L3, A6a 40/40, E4 10/130, E2 L3 47 unchanged. replay_sheet cannot see the figure rule; see the replay report for limits.
- B1 (review) fixed: count cells, unit synonyms, stems, two-word window, cross-direction, years; real-quote fallback replay eval/replay_fallback.py: 47 -> 11 of 484 (paraphrase cost logged). Not zero.
- Residual: "All bin complaints were resolved" still flagged; "vans: 12" vs "12 vans" order flags; an unrelated shared verb ("run 12") still passes. Needs reviewer.

---

# T-243 DONE (run 4543): figure-rule formatting fixes merged, reviewer PASS, suite 2116/1/0. Next: T-244 (neighbour-word test on the figure fallback, generic-predicate partial-count FP, fleet xfail). Venv recipe: python3.13 venv + app/backend requirements*.txt; Postgres 16 role studio/studio.

---

# T-242 DONE (run 4543, 2026-11-30): merged c826cce, reviewer PASS (re-review 3), suite 2095/1/0. T-242b scored once (eval/probes/T-242b/scores/REPORT.md): catch 14/27, ff 3/16 (figure rule). Next: T-243 (figure-rule formatting false flags), offline. Both probe sets T-242 and T-242b are SPENT.

---

# T-242 HANDOFF (run ba05, 2026-11-30 02:15Z; branch p/sme-council-tender-drafting/T-242, NOT merged)

- State: rule code at 557a258, suite 2083/1/0 (reviewer-confirmed on that tree). Reviewer re-review CHANGES C2 (reviews/T-242-review.md, re-review section): partial_count_missing now splits the claim at every "and"/comma and matches only the conjunct with the absolute, so "All cleaning and grounds staff completed manual handling" ties the COSHH 76/78 row with the manual handling 78/78 row and a TRUE claim is flagged (not flagged at 09f94e7).
- Next: fix C2 (keep the claim's shared predicate words in each conjunct's match, or split only between clauses), add that regression test, re-run replay (L2 A6c currently 15/28, 0 new flags L2/L3, E4 10/130) and the full suite, reviewer re-check, then merge to main.
- Held-out: eval/probes/T-242 was scored ONCE on pre-review code b877f0e (reviews/T-242-probe-score.md: catch 12/26 -> 14/26, false flags 2/15 -> 3/15). That set is SPENT. Measure the final rule on a NEW sealed set written blind (qa writes, validator second-labels, commit before scoring).
- Venv: scratchpad venv is lost with the container; recreate from app/backend requirements.txt + requirements-dev.txt with python3.13.

---

# T-242 STATUS (part B: negative-count check, branch p/sme-council-tender-drafting/T-242; no model call, no spend)

- Done: `claimcheck.partial_counts` / `partial_count_missing` / `_has_absolute`; cue level 3 (default) in `added_purpose_missing` and `absolute_missing`; `_row_backed(level)` ignores units with a partial count. Level 2 = T-241 behaviour (for before/after). Tests: tests/test_tender_claimcheck_t242.py (positives in 4 count syntaxes, negatives, row-backing regression). `eval/score_probes.py` (new: `--ruleset t241|t242`, `--json`, `--probes`; run only on a synthetic file so far, NOT on eval/probes). `eval/replay_sheet.py` gained rule set `t242`.
- Suite on final tree: 2138 passed, 1 skipped, 1 xfailed, 0 failed.
- Replay: L2 A6c rules alone 14/28 -> 15/28 (row 98 caught), 0 new flags on 72 L2 and 94 L3 qa-supported rows, A6a 40/40, E4 false-flag 10/130 (0.0769). In-sample. Report: reviews/T-242-replay.md; EVAL.md amendment added (next freeze only).
- B1 (review) fixed: count cells, unit synonyms, stems, two-word window, cross-direction, years; real-quote fallback replay eval/replay_fallback.py: 47 -> 11 of 484 (paraphrase cost logged). Not zero.
- Residual: counts only as n/m, n of m, n out of m, %; clauses with score/target/within/inside are skipped; shared-word match is lexical (row 98 is caught via "supervisors", not the COSHH row).
- Verify: fresh Postgres 16 (role studio/studio), python3.13, Azure env unset, `cd app/backend && pytest -q -o addopts=""`; replay `PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_sheet --rows`.

---

# T-241 STATUS (claim-checker widening, branch p/sme-council-tender-drafting/T-241; no model call, no spend)

- Done: wider purpose/mechanism/absolute cues in `claimcheck.added_purpose_missing(span, evidence, level=2)` (level 1 = T-239 list), stemmer fix (status/bus), timing test made a ratio test, `eval/replay_sheet.py`, tests/test_tender_claimcheck_t241.py, EVAL.md amendment, reviews/T-241-replay.md.
- Replay (after review fixes, all in-sample; rows 51-100 are contaminated, not a held-out): L2 A6c caught by rules alone 14/28, new flags on 72 qa-supported 2; L3 0/94; A6a 40/40; E4 false-flag 10/130; replay_checker E2 L3 flags 47 -> 47.
- Replay command: `PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_sheet --rows`.

---

# STATUS (T-239, claim-checker rule 3b, branch p/sme-council-tender-drafting/T-239; no model call, no spend)

- New rule 3b in `app/backend/app/tender/claimcheck.py` (`added_purpose_missing`): a clause that adds a purpose ("to comply with X", "in order to", "so that", "to ensure" ...), mechanism ("feed into"), trigger ("if a target is missed"), judgement ("can rely on", "key risks") or passive review ("incidents are reviewed") is `unsupported` when its words are in no cited passage. Prompt, SHAs, other rules, `eval/results/**`, ledger, budget untouched.
- Probe of the 6 L3 E2 A6c failures (qa rows 10, 11, 33, 44, 68, 69): recorded checker caught 5 of 6 (row 44 escaped); rules alone 2 of 6 before (by a defective quote), 6 of 6 after. Tests: tests/test_tender_claimcheck_t239.py (27, incl. 17 negatives where the passage backs the cue).
- Replay (L3, offline): A6a 40/40 before and after; E4 false-flag 10/130 (0.0769) before and after (bar 0.15); E2 flags 45 -> 47 (row 44 plus one arguable false flag, S05 Q8); 0 of 94 qa-yes rows newly flagged. The cue list is in-sample (written from the six rows). Report: reviews/T-239-replay.md; EVAL.md amendment added (next freeze; L3 results stand, recorded A6c = 6 until a new run).
- B1 (review) fixed: count cells, unit synonyms, stems, two-word window, cross-direction, years; real-quote fallback replay eval/replay_fallback.py: 47 -> 11 of 484 (paraphrase cost logged). Not zero.
- Residual: other purpose phrasings ("so as to", "aimed at") and cue-free interpretation are not covered; the passive cue is lexical.
- Verify: fresh Postgres 16 (role studio/studio), python3.13, Azure env unset, `cd app/backend && pytest -q -o addopts=""`.

---

# STATUS (T-238, prompt v3.5 + repeat runs, branch p/sme-council-tender-drafting/T-238; live spend $0.3743 of tuning_v35 $0.40)

- `draft:v3.5` (SHA dfc232c7...05c5) = `DRAFT_SPEC_V35`, INACTIVE (DRAFT_SPEC stays v2; v2..v3.4 SHAs pinned; freeze gate []). v3.4 with only rule 5 tightened. Tests: tests/test_tender_draft_v35.py. Budget: scored_l3 0.70, tuning_v35 0.40 (phase T7), total 6.00. `eval.tune_v3 run --spec v3.5` and `--spec v2 --phase-config v3.5` write to eval/results/t238 with one shared baseline.
- Three live runs (v35k6, v35k6_rep2, v2k6_rep2), 23/23 items each, 0 errors. Verdict: v3.5 does NOT meet the freeze rule (dev markers 9/9 and 7/9 vs v2 7/9 and 7/9; flag rate 0.053 and 0.034 vs 0.050 and 0.056). Keep v2. DT02 fixed, DT04 not, DT05 partly. Report: reviews/T-238-v35-tuning.md.
- Full backend suite before the live calls (fresh Postgres 16, python3.13, Azure env unset): 1956 passed, 1 skipped, 0 failed.
- The runs cleared the demo ai_cache: reseed (`python -m eval.seed`) before a demo.

---

# STATUS (T-236, prompt v3.3, and T-237 note)

- Contamination note: results/t236/v33k6 DP01/DP02/DP04 rows are withdrawn probes (DP01 = held-out TR28 reworded); do not reuse them. The cleaned probes are DP05-DP08, run only into results/t237. See reviews/T-236-v33-tuning.md and reviews/T-237-v34-tuning.md.

---

# STATUS (T-234, prompt v3.2, branch p/sme-council-tender-drafting/T-234; live spend $0.1022, tuning_v32 left $0.1478)

- `draft:v3.2` (SHA 9ccb640abaf30f6fb64b8766d7b48f6d2685cd6501a0edb441c7e2b50c23cfa7) = `DRAFT_SPEC_V32`, INACTIVE (DRAFT_SPEC stays v2; v2/v3/v3.1 SHAs unchanged and pinned; freeze gate []). v3.1 minus the 'cited negative needs no marker' sentence, plus partial-figure marker rule and no-added-purposes rule. Tests in tests/test_tender_draft_v3.py.
- Budget: scored_l3 1.50 -> 1.25, new group tuning_v32 $0.25 (phase T5), total 6.00; budget.json, ledger.APPROVED_GROUPS and tests updated. `python -m eval.tune_v3 run --tag TAG --spec v3.2 --k 6` writes T5 rows to eval/results/t234/.
- One live run (v32k6), 19/19 items, 0 errors. vs v2 and v3.1 on 18 common items: uncited 0 in all; dev markers 7/9, 8/9, 8/9; flag rate 0.050, 0.049, 0.071; median words 62, 58, 57. Rule 2 failed its direct probe (DT10: partial figure, no marker); DT05 over-marks (3). Recommendation: keep v2, do not freeze v3.2; optional v3.3 iteration fits the remaining $0.148. Report: reviews/T-234-v32-tuning.md.
- Local demo ai_cache cleared by the live run: reseed before a demo.

---

# STATUS (T-235 slice 2, claim-checker escapes, branch p/sme-council-tender-drafting/T-235-s2; no model call, no spend)

- Done: all 8 T-232 strict xfail probes fixed and now plain tests: negation (S02, S11, S19, S26, S36), figure scoped to the quote's row/sentence (S25 route a, 3c), name-forming generic words ("British Security Services"). Also: `sentence_spans` `etc.` Act join, tests for a cite glued after "No." / "e.g.". Code: `app/backend/app/tender/claimcheck.py` only.
- Replay (L3 recorded results, offline): A6a 40/40 -> 40/40; false-flag 8/130 (0.0615) -> 10/130 (0.0769, bar 0.15); L3 E2 flags 44 -> 45. Report: reviews/T-235-slice2-replay.md. EVAL.md amendment added (applies to the next freeze; L3 results stand). `eval/results/**`, ledger, budget untouched.
- B1 (review) fixed: count cells, unit synonyms, stems, two-word window, cross-direction, years; real-quote fallback replay eval/replay_fallback.py: 47 -> 11 of 484 (paraphrase cost logged). Not zero.
- Residual: a claim joining several table rows with a one-fact quote per claim is now flagged (F15 "week -5 ... week -4"); a fix would pool the quotes of claims with the same span. Negation outside the cue list and comma-split "both not certified" lists can still escape.
- Verify: fresh Postgres 16 (role studio/studio), python3.13, Azure env unset, `cd app/backend && pytest -q -o addopts=""`.

---

# STATUS (T-235 slice 1, sentence-split fixes, branch p/sme-council-tender-drafting/T-235)

- Done: glued-cite split (`.[E-4]`, multi-id too) in `draft.split_sentences` and `claimcheck.sentence_spans` (probes 5a, 5d); `etc.` + Act/Regulations/Order joins in `split_sentences` (5b). Strict xfail removed on those 3 probes; 7 new unit tests in tests/test_tender_claimcheck_t232.py.
- Suite (Postgres 16, Azure env unset): 1794 passed, 1 skipped, 8 xfailed (before: 1784 / 1 / 11). One new test was corrected after the full run; that file (14 passed, 8 xfailed) re-run green.
- Offline replay L3 (score files restored): A4 0.9978 (464/465) -> 1.0000 (499/499); A6a 40/40 -> 40/40; false-flag 8/130 -> 8/130. EVAL.md amendment added.
- Left: negation escape, figure scoping, generic-word client names (still xfail); `sentence_spans` does not yet apply the `etc.` Act join.

---

# STATUS (T-233 slice 2, prompt v3.1, branch p/sme-council-tender-drafting/T-233-v31; live spend $0.106, tuning_v3 left $0.0165)

- `draft:v3.1` (SHA 294d87b87969a02fbec8184f8ac9be1318071c81d2b66c88c00394ca775f50cf) = `DRAFT_SPEC_V31` in app/tender/draft.py, INACTIVE (DRAFT_SPEC stays v2, v2 and v3 SHAs unchanged, freeze gate []). `eval/tune_v3.py --spec v3.1`; unused SOFT_STOP_USD removed. Tests in tests/test_tender_draft_v3.py (65 in file).
- One live run (v31k6) stopped on the task cap after 18 of 19 items (DT10 not run): uncited 0, dev markers 8/9 (the one miss is DT05: cited negative without marker), flag rate 0.049 (v2 0.050, v3 0.134/0.107), invented sub-part markers gone (DT04 1, DT05 0), median words 58/161/18. Report: reviews/T-233-v31-tuning.md. Decision (Studio Lead, after reviewer CHANGES): keep v2, do not freeze v3.1; its rule 6 'no marker after a cited negative' sentence contradicts rules 2/5 and A8. A v3.2 must delete it (see reviews/T-233-v31-tuning.md). tuning_v3 has $0.0165 left: no further run without a Studio Lead top-up.
- Full backend suite (fresh Postgres 16, python3.13, Azure env unset): 1784 passed, 1 skipped, 11 xfailed, 0 failed.
- Local demo ai_cache cleared again by the live run: reseed before a demo.

---

# STATUS (T-233 slice 1, prompt v3, branch p/sme-council-tender-drafting/T-233; live spend $0.328 of $0.45)

- `draft:v3` (SHA 201f14d3...51cc) added in app/tender/draft.py as `DRAFT_SPEC_V3`, INACTIVE: `DRAFT_SPEC` stays v2, v2 SHA unchanged, freeze gate returns [] (test passes). Driver `eval/tune_v3.py` (phase T4, group tuning_v3). Results and the v2 vs v3 table: reviews/T-233-prompt-v3-tuning.md. Outcome: v3 is not better than v2 on 19 demo+dev items (dev markers 8 and 5 vs 8; flag rate 0.13/0.11 vs 0.05, driven by rule 6 inventing sub-part markers). Recommendation: iterate (v3.1), do not freeze.
- Budget (Studio Lead correction): scored_l3 1.95 -> 1.50 (its L3 phases are done, 0.583 spent), tuning_v3 0.45 added, recording_l3 stays 1.45 (L3R1 worst case 1.20 must fit), total 6.00. Updated eval/budget.json, ledger.APPROVED_GROUPS, tests. EVAL.md budget row NOT edited (needs the freeze amendment); EVAL.md frozen rows untouched.
- Tests: test_tender_l3.py::test_l3_worst_cases_fit_their_groups_from_the_real_ledger was already failing on main (pre-run check: spent + 1.92 + 1.20 > 6.00); rewritten for the post-run state (each group spend <= cap; spent + L3R1 1.20 + tuning_v3 0.45 <= total; 1.20 <= recording_l3). Preflight unit tests written for the pre-run scored_l3 cap use a new `cfg_pre` fixture (cap 1.95) in test_tender_eval.py. New tests/test_tender_draft_v3.py. Full backend suite on the final tree (fresh Postgres 16, python3.13, Azure env unset): 1746 passed, 1 skipped, 0 failed (docs-only changes after the run).
- Local tender_r1 ai_cache was cleared by the live runs (reseed before a demo). Remaining tuning_v3 budget $0.122.

---

# STATUS (T-232 offline claimcheck probes, branch p/sme-council-tender-drafting/T-232; no model call, no spend)

- New tests/test_tender_claimcheck_t232.py (15 tests: 4 pass, 11 xfail strict with raises=AssertionError). Measurement only; claimcheck.py, split_sentences, prompts, EVAL.md and state/ untouched.
- Escapes today (xfail strict, desired behaviour asserted; a fix flips them to XPASS failures): negation S02/S11/S19/S26/S36 (5), route (a) S25 figure elsewhere in passage, route (b) wrong figure uncovered with same digits elsewhere in the passage, route (c) "British Security Services", split_sentences glued `.[E-4]` cite, split_sentences "etc. Act". Caught today: wrong figure in a separate uncovered sentence, wrong figure absent from passage, name with a non-generic word.
- Table with recommended fixes for a later dated amendment: reviews/T-232-probes.md.
- Verify: fresh Postgres 16 (role studio/studio), python3.13, Azure env unset, `cd app/backend && pytest -q -o addopts=""`. Counts (fresh Postgres 16, python3.13, Azure env unset): 1718 passed, 1 skipped, 1 failed, 11 xfailed. The 1 failure is tests/test_tender_l3.py::test_l3_worst_cases_fit_their_groups_from_the_real_ledger (not touched here): the real ledger now holds L3 spend (3.17) so spent + 1.92 + 1.20 exceeds the 6.00 total; it fails the same way without my test file, caused by the L3 ledger rows already on main. Needs a Studio Lead decision (it is a budget-guard test, not a code bug).

---

# STATUS (T-229 step 5, L3 freeze, branch p/sme-council-tender-drafting/T-229-freeze; no live call, no spend)

- Code: `DRAFT_SPEC = DRAFT_SPEC_V2` (draft:v2 active, SHA c87c456a...3d1b; v1 stays defined as the L2 record); APP_PASSAGES stays 6. `python -m eval.run config` matches EVAL.md; claimcheck:v2 SHA unchanged (cdfda564...). `current_freeze_problems()` returns `[]`.
- Phases: `L3E2`, `L3E3`, `L3E4` (group `scored_l3`, cap $1.95, preflight worst $1.92) and `L3R1`, `L3R2` (group `recording_l3`, cap $1.45). Same plans and worst cases as E2-E4, R1, R2; E1 is not re-run. Results go to `eval/results/L3/<E2|E3|E4|R1|R2>.jsonl` (+ `.drafts.jsonl`); resume rule and "ledger rows but no results file" refusal work on those files. Old E1-E4/R1/R2 are refused live (exit 3 from main, `PhaseNotReady` from run_phase) with a message naming the L3 phase; dry runs of them still work. `preflight_scored` counts only the phase's own group.
- Budget (Studio Lead): Q-19 total $6.00 unchanged; closed groups tuning $1.27, scored $0.85, recording $0.48 (existing ledger rows sum into them: 1.266 / 0.842 / 0.477, total 2.584); new groups sum to $6.00 (`ledger.APPROVED_GROUPS` and `eval/budget.json`, `scored_l3_preflight_worst_usd` 1.92). L2 results files and ledger.jsonl are untouched.
- Scorers: `EVAL_RESULTS_DIR=eval/results/L3` (relative to the product root, or absolute) points score_e1..e4 (and the E2 review sheet, E3 checklist) at the L3 dir; default is the L2 record. Scoring rules unchanged.
- EVAL.md: Run configuration rows updated (draft:v2, APP_PASSAGES=6 with reason, budget re-split), Status line, "Results (L3)" placeholder, one dated amendment 2026-11-29 (T-229 step 5) with the disclosures. Freeze commit is recorded in the next main commit.
- Tests: new tests/test_tender_l3.py (15); updated test_tender_eval.py (L3 names, new caps, freeze gate must be exactly []) and test_tender_draft_v2.py (v2 active). Full backend suite on the tree before this doc-only line (fresh Postgres 16, python3.13, Azure env unset): 1711 passed, 1 skipped, 0 failed.
- Dry run proof: `python -m eval.run L3E4` (default dry) planned 20, ran 20, failed 0, no spend.
- Live commands (after the merge to main and a fresh seeded local DB: `alembic upgrade head`, `UPLOADS_PER_HOUR=1000 UPLOAD_PAGES_PER_DAY=100000 python -m eval.seed`; Azure env set; run from the product dir with `PYTHONPATH=$PWD:$PWD/app/backend`). Order: `python -m eval.run L3E2 --live`, `L3E3 --live`, `L3E4 --live`, then `L3R1 --live`, `python -m eval.run export-recorded`, `L3R2 --live`. Commit results and ledger after each phase. Score: `EVAL_RESULTS_DIR=eval/results/L3 python -m eval.score_e2` (then e3, e4; e1 is not re-run).
- Next: Studio Lead merges, runs L3 (about $1.92 worst scored, $1.60 worst recording against a $1.45 cap: R1 worst 1.20 fits, R2 worst 0.40 may be refused if R1 runs near worst; check the ledger before L3R2), L3E4 must store model_verdict/model_quote and be measured against the 0.15 false-flag rate and T-231 item 3 routes; then score and fill "Results (L3)".

---

# STATUS (T-229 prompt v2 tuning, branch p/sme-council-tender-drafting/T-229-prompt-v2; live spend $0.349)

- `draft:v2` added in app/tender/draft.py (`DRAFT_SPEC_V1`, `DRAFT_SPEC_V2`, `DRAFT_SPECS`, `draft_spec_sha256`); `DRAFT_SPEC` is still v1 (freeze gate unchanged). v2 SHA c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b
- Tuning on demo (S04/S08/S12, 9 q) + dev traps (DT01-DT10), driver `python -m eval.tune_v2` (T3 ledger label, task cap $0.45). v1 k6 -> v2 k6 (two replicates): uncited share 0.266 -> 0.000 (both), dev markers 6/10 -> 7-9/10, flag rate 0.39 -> 0.04-0.10. The run once labelled k8 was really a second k=6 replicate (Limits override bug, fixed; now eval/results/t229/v2a_k6_rep2); there is no k=8 evidence. APP_PASSAGES=6 stands on the DESIGN 4.3 budget rule (Studio Lead), which closes T-231 item 1. Risk: v2 answers ~60% shorter (median 488 -> 195 words), part of the A4 gain is removed content; watch A5 completeness/quality and words-vs-limit in the L3 run.
- Review fixes (T-229 review CHANGES): tune_v2 Limits override fixed + passage-count assertion + tests (tests/test_tender_tune_v2.py); `fit_to_limit` did NOT keep a trailing [NEEDS FIRM INPUT] marker, fixed minimally (draft.py, prompt text and SHA unchanged) with a test.
- For the freeze amendment: (1) DT08 follow-up (no Gold marker in run 1; noted, do not iterate on it alone); (2) shortening follow-up (v1-shorten prompt not re-tuned for v2); (3) disclosure: v2 rules were designed from the L2 held-out failure analysis, so L3 results on the same E2/E3 sets are optimistic. Details: reviews/T-229-prompt-v2-tuning.md.
- Freeze (not done here): set DRAFT_SPEC = DRAFT_SPEC_V2, add draft:v2 to run_configuration and EVAL.md rows, update Retrieval row APP_PASSAGES=6.
- Verify: fresh Postgres 16 role studio/studio, python3.13, Azure env unset, `cd app/backend && pytest -q -o addopts=""`; new tests tests/test_tender_draft_v2.py (35).

# STATUS (T-229 step 1, scorer amendment, branch p/sme-council-tender-drafting/T-229-scorer; no live call, no spend; MERGED to main 00e01d5 after reviewer PASS 2ae96bf, 1648/1/0)

- `eval/score.py` A4: citations via `app.tender.cite` (multi-id brackets count; every id must still resolve); heading lines dropped before splitting (`_is_heading`: a non-blank line follows, not a bullet, no terminal `. ! ? : ;`, no cite, no marker, <= 14 words); marker-only lines (`_prepare_lines`) always exempt. App `split_sentences`: `eg.`/`e.g.`/`i.e.` never end a sentence (also before a capital). `draft._CITE` removed (nothing else used it).
- Dated EVAL.md amendment (2026-11-29, T-229 step 1): applies only to the next run under a new freeze; recorded L2 A4 0.816 stands. Frozen config rows and prompt SHAs untouched. Freeze gate `current_freeze_problems()` still returns only `["row 'Retrieval': APP_PASSAGES=8 but the code has 6"]` (the T-230 known row, cleared at the refreeze).
- Informational replay of L2 E2 drafts through the new scorer: A4 0.874 (438/501, 55 exempt), still FAIL vs 0.95; reviews/T-229-scorer-amendment.md. Not a result.
- Tests: tests/test_tender_score_t229.py (new). Full backend suite on the final tree (fresh Postgres 16, python3.13 venv, Azure env unset): **1629 passed, 1 skipped, 0 failed**.
- Review C1/C2 fixed: claim-shaped lines (we/I, our-noun-verb, digit, number word, negation, claim word, unclosed `[`) are never headings; amendment notes the A6a split_sentences effect. Replay unchanged 0.874.
- Heading rule caveat: a hard-wrapped prose line with no punctuation and under 15 words followed by another line would be dropped as a heading; LLM drafts do not hard-wrap.
- Next: prompt v2, refreeze (Retrieval row), new scored run.

---

# STATUS (T-230 claim-checker false flags, branch p/sme-council-tender-drafting/T-230-checker; no live call, no spend)

- Rule side only; prompts and prompt SHAs untouched. `app/tender/claimcheck.py`: rule 2 normalises both sides and accepts ellipsis-joined quotes (fragments of 3+ words, in order); rule 3 checks figures, codes and names against the union of the cited passages (names case-insensitive, role titles and generic headings in `GENERIC_CAPS` ignored; a figure or name in no cited passage is still unsupported); rule 5 already used `cite.py`; rule 6 skips sentences that hold a supported claim and, for cited sentences, fires only when the model made no claim about them. `CheckedClaim` has `model_verdict` and `model_quote` (harness rows via `asdict`; the app `claims` table and routes unchanged, no migration).
- **APP_PASSAGE_CHARS 1000 -> 1700 forced APP_PASSAGES 8 -> 6.** DESIGN 4.3's a-priori rule recomputed: worst draft reservation 18.2k at k=6, 19.9k k=7, 21.6k k=8 (bound 21.5k); pair (6k settled + check citing all k) 28.9k k=6, 30.6k k=7 (bound 30k), 32.3k k=8. Largest k that fits is 6. **This is a decision for the Studio Lead:** the drafter sees two fewer passages (recall at app depth drops below the 0.764 measured at depth 8), and the EVAL.md frozen Retrieval row says APP_PASSAGES=8. Alternative: keep 8 and raise the trial-day budget (billing change) or accept 21.6k/32.3k. One-line revert: `draft.py` `APP_PASSAGES`; the sizing test then fails by design.
- Freeze gate `eval.run.current_freeze_problems()` now returns exactly `["row 'Retrieval': APP_PASSAGES=8 but the code has 6"]`. Prompt SHAs, effort, chunk rows still match. `test_the_committed_eval_md_passes_the_freeze_gate` accepts `[]` or that one row until T-229 refreezes (EVAL.md was not edited). `test_each_freeze_mismatch_is_reported[APP_PASSAGES]` now builds its mismatch from the current constant.
- **Recorded fixture impact (nothing deleted or regenerated; re-recording is a later paid step):** claimcheck fixtures keyed on passages cut at 1000: computed on the 15 R1 drafts, 15/15 hit at 1000 chars and 0/15 hit at 1700. Draft fixtures (16) are keyed on the passage block (8 x 1000 chars before, 6 x 1700 now), so a re-draft of a demo question misses (not individually computed). Extract fixtures (7) do not depend on passages and still hit. No existing test depended on a fixture hit (the suite passes). A demo run now needs the re-record (about $0.48, R1/R2) before the demo shows recorded output; `python -m eval.seed` still loads the old files harmlessly.
- Replay: `eval/replay_checker.py`, report `reviews/T-230-replay.md`, passages snapshot `eval/replay_data/library_passages.json`. E2/E4 rows do not store the model's raw quote or verdict for rule-downgraded claims, so the replay brackets: E4 seeded caught 40/40 old and new (bar 38) even in the worst case; E4 false-flag rate 0.443 old, 0.369 (rule-2 flags kept) to 0.223 (all rescued) new; E2 flags 367 -> 292 to 183. Below 0.15 is NOT shown offline (model verdicts were made on 1000-char passages and E4's 29 to 48 remaining non-seeded flags are mostly model-decided). On the 15 recorded demo fixtures (raw quotes kept) rule-2 flags fall 49 -> 10 of 178 claims.
- Review fixes (T-230-review C1-C3): figures fall back to the passage only when the quote has no conflicting figure; a supported claim does not hide an invented figure, code or name (rule 6 `unchecked` kept); multi-word names must be whole in the evidence; `council/city/borough/trust/group/ltd/limited/plc` are single-word-only. Suite now 1592 passed, 1 skipped, 0 failed. Known residual: a claim joining several facts with a one-fact quote still hits "quote too short". Fixture re-record (~$0.48) needs its own board task.
- Verify: `cd app/backend && TEST_DATABASE_URL=... python3.13 -m pytest -q -o addopts=""` (fresh Postgres 16, role studio/studio); new tests `tests/test_tender_claimcheck_t230.py` (33). Full backend suite on the final tree (fresh Postgres 16, python3.13 venv, Azure env unset): **1588 passed, 1 skipped, 0 failed**; replay `cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_checker`.
- Next (T-229): refreeze (Retrieval row, any new prompt SHAs), dated EVAL.md amendment, E4 rerun (about $0.08) with the new fields stored, re-record fixtures.

---

# STATUS (T-229 slice 1, branch p/sme-council-tender-drafting/T-229-cite-parse; no live call, no spend)

- One shared citation parser, `app/backend/app/tender/cite.py` (`cited_ids`, `strip_cites`, `CITE`, `LEAD`). Accepts `[E-17]`, `[E-17,E-4]`, `[E-17, E-4]`, `[E-17; E-4]`, `[E-17, 4]` (first id needs `E-`, later ones may drop it). Malformed brackets (`[E-]`, `[E-1,]`) are not citations. draft.py, claimcheck.py, gate.py, export.py, scripted_ai.py and the purge query in maintenance.py now use it; eval/run.py's claim-check path uses it too.
- Gate stays fail closed: every id of a multi-id bracket joins the cited set, so one unknown or removed id raises `evidence_removed`. Export prints draft text verbatim (no stripping), so nothing renders differently; word counts now exclude multi-id brackets.
- NOT changed: prompts, prompt SHAs, eval/score*.py. `draft._CITE` stays as the legacy single-id regex only because eval/score.py imports it. eval/score.py also imports `count_words` and `split_sentences` from the app, so those now treat multi-id brackets as citations: replaying old E2 drafts through the scorer would differ from the recorded 0.816 (informational; the scorer change is the separate dated amendment).
- Freeze gate `current_freeze_problems()` prints `[]`.
- Tests: tests/test_tender_cite.py (31: parser single/multi/spaces/semicolon/malformed/unknown ids, word count, sentence split, gate pass and block, claim-check path). Full backend suite on this tree (fresh Postgres 16, Azure env unset): 1538 passed, 1 skipped, 0 failed.

---

# STATUS (T-219 L3, run 5f6a, 2026-11-29) - export merged, R1 + R2 live complete, fixtures merged

- Merged 21e818f: export-recorded, R2 timing, NUL fix (reviewer CHANGES then PASS, reviews/T-219-r1-export-review-2.md; merged tree 1507 pass 1 skip).
- R1 re-run fresh (partial ef0e R1 archived in eval/results/archive/, empty R1.jsonl created as the harness asks): 18/18 ok, wall 578 s. R2 6/6 ok, wall 186.8 s (A9 measured, verdict pending checker; EVAL.md row updated). Recording spend $0.477 of $1.40 (incl. archived partial); eval total $2.235 of $6.00.
- export-recorded wrote 38 fixtures (extract 7, draft 16, claimcheck 15); merged to main after reviewer PASS (reviews/T-219-r1-fixtures-review.md), exact merged tree 1507 pass 1 skip.
- NEXT: qa checker for A9 (bar "under 15 min"); Q-21 owner spot-check of A5/A6c; finalise EVAL.md Results; then T-229 (prompt v2 under a dated amendment and new freeze). R2 cleared the demo cache in DB tender_r1: always `python -m eval.seed` before a demo.

---

# STATUS (T-219 R1 export + R2 timing, 2026-11-29; no live call, no spend)

- `python -m eval.run export-recorded [--replace]` (no model; local-DB guard; run after R1, from the product dir with DATABASE_URL as for the app) writes every demo-tenant ai_cache row to `app/backend/fixtures/recorded/<task>/<key>.json` as `{"input_tokens", "output", "output_tokens"}` (sorted keys, indent 2, final newline), the format `seed.load_cache` and `ScriptedFakeAI.recorded_answer` read. Prints counts per task. Refuses an empty cache (exit 4) and any row whose shape matches no task; nothing is written until all rows classify. Existing files are kept; `--replace` also deletes recorded files it did not rewrite. `--live` is refused.
- Task is derived from the output shape, because ai_cache stores only the one-way key: extract = {items}, draft (incl. v1-shorten, same fixture dir as run_task uses) = {answer, gaps, used_ids}, claimcheck = {claims}, each also validated against its pydantic model. No schema change, no R1 change needed.
- R2 (A9): each results row now has top-level `elapsed_s` (time.monotonic, 2 dp) beside item/result; phase summary has `wall_seconds`. Scorers read only row["item"]/row["result"], so they are unaffected.
- NUL fix (coordinator item): `llm.strip_nul` + `_clean_output` in run_task strips U+0000 from every string of the validated answer before the cache write and return (a live gpt-5-mini claim-check reply had one and crashed R1 at `_cache_put`). Cache keys unchanged. DESIGN 4.3 step 8 notes it. 3 tests in test_tender_ai.py (real JSONB insert).
- Suite status at commit: test_tender_eval.py and test_tender_ai.py (with the new tests) passed; a full-suite run before the NUL fix passed (exit 0, counts not captured); the post-NUL-fix full suite (fresh Postgres 16, Azure env unset) finished exit 0: 1506 passed, 1 skipped, 0 failed (counted from progress dots; pytest printed no summary line). Tests: 6 new in test_tender_eval.py (round trip through load_cache and ScriptedFakeAI, empty/unknown refusal, replace, CLI guards, timing fields). Freeze gate `current_freeze_problems()` still [].
- Review fixes (T-219 r1): `eval/run.py` imports `RECORDED_DIR` from `eval/seed.py` (the path `load_cache` reads); CLI happy-path and empty-cache (exit 4) tests added; `run_task` also cleans NUL on the recorded-fixture path; the elapsed_s scorer test is now behavioural (runs score_e1.main on rows with and without elapsed_s); the self-comparing cache-key test was replaced by a recorded-fixture NUL test. Earlier STATUS blocks restored below.

---

# STATUS (T-219 L3, run ef0e, 2026-11-29) - R1 partial, export branch at review CHANGES, Q-21 sheet pre-filled

- Q-21 (default A): qa pre-filled eval/results/E2.review_sheet.qa.csv; reviews/E2-sheet-qa.md: A5 0.72 vs 0.90 FAIL, A6c 28 vs 0 FAIL (qa-judged, owner spot-check of 20 rows pending). Folded into T-229 (f).
- R1 live: 17 items done ($0.216; eval total $1.974 of $6.00; recording cap $1.40), then crashed: a claim-check reply contained U+0000 and the ai_cache JSONB insert (llm._cache_put) raised DataError. Partial results/ledger on main (3512782). Do not discard: resume continues (resume reads only row["item"]).
- Branch p/sme-council-tender-drafting/T-219-r1-export (01c9ef0, 1cf1b7b, review 7ab3bcd): `eval.run export-recorded` (ai_cache -> app/backend/fixtures/recorded), R2 `elapsed_s`/`wall_seconds`, NUL strip in run_task. Full suite 1506 pass 1 skip. Reviewer CHANGES (reviews/T-219-r1-export-review.md on the branch): eval/run.py export uses undefined RECORDED_DIR (fix: `from .seed import RECORDED_DIR`; add CLI tests exit 0 success and exit 4 empty cache); suggestions: strip NUL on the recorded-fixture path too; restore the R1 recipe/history the branch removed from NEXT.md.
- NEXT: fix CHANGES -> re-review PASS -> full suite on merged tree -> merge. Then IMPORTANT: R1's ai_cache lived in this container's local DB and is gone. Resume R1 on a fresh DB: alembic upgrade head, eval.seed, `python -m eval.run R1 --live` (only the remaining items run; the 17 done items' cache rows are lost, so for a complete demo cache either accept re-running R1 fresh (move R1.jsonl aside to results/archive with a note; costs up to ~$0.22 again, inside the $1.40 cap with R2's $0.40 worst case: check the ledger first) or record only the remainder and note the gap). Recommended: archive the partial R1 and re-run R1 fresh after the merge, then `export-recorded`, commit fixtures, then R2 live for A9.

# STATUS (T-228, run dbbe, 2026-11-29) - E3/E4 scored, EVAL.md Results drafted

- A8 0.633 (19/30) FAIL; A6a 40/40 PASS, false-flag rate 0.443 (58/131). Drivers eval/score_e3.py, eval/score_e4.py (run in a venv with requirements.txt + requirements-dev.txt + reportlab). Checker PASS reviews/T-228-checker.md.
- EVAL.md Results section is a DRAFT: A5/A6c pending (Q-21 sheet), A8 human checklist eval/results/E3.human_checklist.csv, A9 pending (R2).
- Next: R1/R2 recording (reseed demo first), Q-21 judging, then T-229 (A4/A8/false-flag diagnosis, prompt v2 under a dated amendment and new freeze).

# STATUS (T-219 scored run, run b342, 2026-11-29) - E1-E4 live complete

- E1 9/9, E2 45/45, E3 30/30, E4 20/20, 0 failures; scored spend $0.842 of $2.60 (total $1.758 of $6.00). Results and ledger committed per phase.
- Scores: reviews/E1-score.md (A1 0.991, A2 0.920, A3 0.990 PASS), reviews/E2-score.md (A4 0.816 FAIL, A7 1.000 PASS, A5/A6c pending sheet eval/results/E2.review_sheet.csv, Q-21).
- Next: T-228 score E3 (A8) and E4 (A6a); R1/R2 recording (reseed demo tenant first: every live phase cleared its ai_cache); EVAL.md Results. Recipe: fresh Postgres, alembic upgrade head, eval.seed, then `python3.13 -m eval.run <phase> --live`.

# STATUS (T-219 freeze, review fixes and freeze fill, 2026-11-29)

- Review (reviews/T-219-freeze-review.md) fixes done: TBD fails in any case; duplicate keys/row labels fail; the gate now also covers TOP_K, PER_DOC, APP_PASSAGES and the RM3 parameters; `--prf` without `--labels` needs `--out`; PRF tests now fail on broken code.
- PRF decision: `PRF_ENABLED = False` (held-out primary hit 0.942 on vs 0.962 off; recall 0.748 vs 0.738). Result in eval/results/retrieval_heldout.json. DESIGN 4.2 and EVAL.md amended.
- Full backend suite on the final tree, fresh Postgres 16, Azure env unset: 1497 passed, 1 skipped, 0 failed.
- EVAL.md Run configuration is filled; `python -m eval.run` freeze gate returns [] on it. Retrieval row now: `TOP_K=8 PER_DOC=3 APP_PASSAGES=8 RETRIEVAL_FLOOR=0.0 PRF_ENABLED=False PRF_FB_DOCS=10 PRF_FB_TERMS=10 PRF_ORIG_WEIGHT=0.5`.

# STATUS (T-219 freeze gate + held-out PRF diagnostic, branch p/sme-council-tender-drafting/T-219-freeze; no live call, no spend)

- Freeze gate: `eval.run.freeze_problems(eval_md_text, config=None)` reads EVAL.md "Run configuration" and returns problems. `--live` on E1-E4/R1/R2 exits 3 listing them; `run_phase`'s non-fake-provider defence consults the same gate. T1-T3 unchanged. EVAL.md today fails it (four rows hold `=TBD` tokens). The Studio Lead's freeze commit replaces each `=TBD` with the value from `python -m eval.run config` (the prose "TBD" in the effort row must also go: any cell containing the word TBD fails).
- Row format (key=value tokens inside the value cell, prose ignored): `Effort and output cap per task | extract:v3=low/6000 draft:v1=low/4000 draft:v1-shorten=low/1500 claimcheck:v2=low/6000`; `Prompt SHA-256 | extract:v3=<64 hex> draft:v1=<64 hex> draft:v1-shorten=<64 hex> claimcheck:v2=<64 hex>`; `Retrieval | RETRIEVAL_FLOOR=0.0 PRF_ENABLED=True` (floor compared as a number, flag case-insensitive); `Chunk size and overlap | CHUNK_PAGES=5 OVERLAP_PAGES=1`. Keys are `<spec name>:<prompt version>` as `config` prints them. `config` now also prints chunk_pages, overlap_pages, retrieval_floor, prf_enabled.
- Held-out PRF comparison (no model call; seeded local demo tenant as in the slice 1 recipe below): `python -m eval.run retrieval --labels eval/heldout_retrieval_labels.json --prf both` writes `eval/results/retrieval_heldout.json` ({labels_sha256, prf_on, prf_off}; the module flag is restored). `--prf on|off|current`, `--out <path>` also exist; with no `--labels` the old behaviour and `retrieval.json` are unchanged.
- Tests: 18 new (gate, per-field mismatch, CLI exit 3 and pass-through, run_phase defence, PRF both/off, flag restore, --labels CLI). Full backend suite on the final tree, fresh local Postgres 16, python3.13, Azure env unset: 1482 passed, 1 skipped, 0 failed.
- Skipped (nit 3): capping the feedback-term df lookup would change which terms PRF can pick and so the measured ranking right before the freeze; not done. The PRF-off reference test is unchanged.

# STATUS (T-219 prep, run ec71, 2026-11-29) - ready to freeze; no spend this step

- Extraction is settled: prompt v3 (T-226, qa PASS reviews/T2-extract-v3-analysis.md) and the equal-ref kind check (T-227, merged 8201ea3). Studio Lead decision: no further prompt line before the freeze (the mandatory-count swing is not scored; adding a line would need another live re-run and qa pass).
- `python -m eval.run config` on main at 9eb47bf gives the prompt SHA-256 values for the EVAL.md row 16: extract:v3 e67f2d111e84dce6ad1bdb4fdb978e0e9f6cc922a0f177c85a1c6e57b13a9e55; draft:v1 b5ac0b81fdb9ec0a6ea698d54a0ad4ea31b8091010f91693ad8caff67d29e847; draft:v1-shorten cfbf44c226476fe7abd8c3c846d3398f1109c37e1cf1cd2ed32863f580ac19bc; claimcheck:v2 cdfda5647c84a8b006d73920ab334cd83e627a42cdd4b68c70705320bf84299a. Re-run it at the freeze commit; any code change to prompts changes these.
- Still to fill at the freeze: rows 13 (efforts/caps final: keep the current values unless tuning showed otherwise), 17 (RETRIEVAL_FLOOR: currently 0), 19 (CHUNK_PAGES/OVERLAP_PAGES from extract.py). Then the T-224 review item: state in EVAL.md how a mid-phase budget stop is treated, or price the claim-check double-cap retry into E2-E4 worst cases (preflight $2.54 of $2.60). DESIGN.md section 4.4 already says the claim check runs at low effort (the :174 fix looks done; confirm).
- Tuning spend $0.916 of $2.00. Local eval DB recipe as in the T-219 slice 1 STATUS below (seed needs DEMO_SEED_PASSWORD from the environment, any random value for a throwaway DB).

## STATUS (T-226 fix) - review fixes: ref-guarded containment; no live call, no spend
- extract.py: containment merge now needs compatible refs (one blank, equal, or the shorter ref is a whole token in the longer ref, or in the longer text when the shorter text does not carry it; "3.1" does not match "3.10"/"3.1.2"). Q1/Q2, 3.1/3.2, M3/M4 stay separate; the S04 "3.1" vs "PPC/2027/CLEAN/01 - Declaration 3.1 ..." pair merges.
- When the longer text wins (either order) the shorter row's non-blank ref is kept. Comment added on chain replacement and that re-run dedupe against existing rows has no `kind`, so it never uses containment.
- Tests: 3 new in test_tender_extract.py, 1 existing expectation updated (similarity merge now keeps the shorter row's ref Q9). Full backend suite, fresh Postgres 16, Azure env unset: 1456 passed, 1 skipped, 0 failed.
- Still left: live S04/S08/S12 x3 re-run (approval); deterministic missing-deadline fallback (board task).

## STATUS (T-226) - extract prompt v3 and containment dedupe; no live call, no spend
Branch `p/sme-council-tender-drafting/T-226`. Not merged. No migrations. keys, demo-data, ledger, results untouched.
- Prompt v2 -> v3 (analysis section 6 items 1-4, strict mandatory per Studio Lead): pricing lines are other, refs as printed, one mandatory per pass/fail row plus exclusion sentences, one deadline per key-dates row and the final submission deadline with time.
- merge_items/same_item: same kind and shorter normalised text >= 25 chars contained in the other merges; the longer is kept. DESIGN.md extract row updated.
- Tests: prompt v3 text, version, dedupe both directions, near misses (kind, length, page, non-contained).
- Left: re-run S04, S08, S12 live x3 (needs approval); deterministic fallback for a missing submission deadline not built.

## STATUS (T-225)
- Cause: eval/run.py `_extract` did `found = ex.merge_items(new, found)`; merge_items returns only the NEW items, so each chunk replaced the earlier ones and T2 recorded the last chunk only (minus its duplicates). Fixed with `found += ...`. Test: test_extract_item_keeps_items_from_every_chunk (fails without the fix). test_tender_eval.py: 203 passed.
- T2 extraction counts are NOT a valid stability measure; re-measure extraction (live, needs approval). Review: reviews/T2-extract-variance.md (on main).

# STATUS (T-224) - claim check effort low (v2), all-reasoning cut-off counts as truncation, harness double cap; no live call, no spend

Branch `p/sme-council-tender-drafting/T-224` (off main). Not merged. No migrations. Ledger, results, keys and demo-data untouched. Azure env unset for every test run.
- Root cause of 4.3 "AI unavailable: AIUnavailable" (exit 8): the reply was `status: incomplete` with no text and `reasoning_tokens >= output_tokens` (5952, below the nominal 6000: the provider's reasoning accounting can stop short of the cap). `AzureOpenAI._parse` (ai.py) then sets `why = "reasoning"`, and `AIUnavailable.truncated` only knew `max_output_tokens` and `length`, so `run_task` re-raised it instead of `TaskFailed("ai_truncated")`, and the harness treats a bare AIUnavailable as infrastructure and stops. 4.1 and 4.2(a) cut off with some text, so they were `max_output_tokens` and recorded as ai_truncated.
- 1. `AIUnavailable.truncated` now includes "reasoning" (user message unchanged). In the app this is `ai_truncated`; in the harness it takes the double-cap retry.
- 2. `CLAIMCHECK_SPEC` effort medium -> low, prompt v1 -> v2 (cache key already holds effort; the bump keeps old rows and recordings clearly separate), `CHECK_CAP` stays 6000. `check_draft(..., allow_double_cap=False)` passes it to `run_task`; the app never sets it; `eval/run.py default_claimcheck` passes True (harness only, as extract does). Worst case per claim check is one 6,000 call plus one 12,000 retry, each held on its own; the phase `worst_usd` figures in this file assume no retry, so the T2/T3 budget above is the no-retry figure and a retry is paid from the same cap by the per-call holds.
- 3. DESIGN.md (effort table, claimcheck row v2, section 11 mitigation) and EVAL.md (efforts line) updated.
- Tests (6 new, each fails without its fix, checked by stashing the source changes): test_ai (reasoning-only cut-off below cap is truncated), test_tender_ai (app ai_truncated, harness 500 -> 1000), test_tender_claimcheck (spec low/v2/6000; check_draft passes double cap only on request), test_tender_eval (default claimcheck passes allow_double_cap). One existing assertion changed medium -> low. Full backend suite, fresh local Postgres 16 (db tender_t224), python3.13 venv, alembic upgrade head: 1450 tests, 1449 passed, 1 skipped, 0 failed.
- Left (Studio Lead): re-run T1 live. The v1 claimcheck rows in the ledger are real spend and stay. Whether low effort keeps A6 recall is unmeasured: watch T1 claim output tokens (expect well under 6000) and E4.

# STATUS (T-220) - extract `kind` is a strict enum, prompt v2, shared-limit check; no live call, no spend

Branch `p/sme-council-tender-drafting/T-220` (off main). Not merged. No migrations. `eval/keys/`, FROZEN.sha256, `demo-data/`, ledger and results untouched. Azure env unset for every test run.
- Bug: live gpt-5-mini returned free-text `kind` ('Question (Quality)', 'Pass/Fail'); the write path turned all of them into 'other'.
- 1. `ExtractItem.kind` is `Literal["question","mandatory","deadline","other"]`; `strict_schema` emits `enum` with exactly those 4 (test also checks additionalProperties false and all fields required).
- 2. `normalise_kind(kind, pass_fail)` on the write path (case-insensitive: pass/fail or mandatory -> mandatory, question -> question, deadline -> deadline, else other; other + pass_fail true -> mandatory). Tested directly and through `_extract` with model_construct items.
- 3. EXTRACT_SPEC v1 -> v2 (kind enum words, pass/fail = mandatory + pass_fail true, scored question stays question, shared limit stays null). Cache key includes prompt_version, system and schema, so old ai_cache entries are simply not hit; and `_cache_get` already treats a reply that fails validation as a miss (tested). Recorded demo answers keyed under the old key will not match: re-record if needed (the demo cache is cleared by live phases anyway).
- 4. Decision (reworked after review CHANGES): `check_item` suppresses `limit_mismatch` for a null limit only when shared wording sits within 80 characters of the limit hit itself: 'shared limit/total', 'Shared:', '(shared|in total|combined|together) (across|between|for) questions / N-M', 'N words shared'. Bare 'shared', 'shared services', 'Shared Lives', 'not shared', 'across 3 sites', 'in total across the borough', 'combined total of turnover', 'combined for parts (a) and (b)' do not suppress. A negation just before the phrase cancels it. The shared total copied onto a member (non-null limit equal to the stated total) is flagged `limit_mismatch` (reused, no new flag, so no consumer change; the user sets shared limits by hand). Same for page limits. `_LIMIT`/`_PAGE_LIMIT` now also read 'limit of N words'.
- 4b. `normalise_kind`: negations ('Non-mandatory', 'not mandatory', 'Not pass/fail', 'optional') never give mandatory; 'deadline' wins over 'question'; 'Mandatory question' follows pass_fail (False: question, else mandatory). `KINDS` derived from the Literal. Prompt v2 (not bumped): dropped 'Write only that word', added "A limit for the parts (a), (b) of one question is that question's own limit." Not done: storing pass_fail=True when a label maps to mandatory (unreachable under the strict enum).
- 5. Consumers: eval/run.py reads the version from the spec (no edit); scripted_ai replies already use 'question'; DESIGN.md extract row updated to v2. EVAL.md has no extract version row.
- Tests: tests/test_tender_extract.py now has the review cases (shared negatives x7, shared positives x5, own-parts combined, page-limit branch, 9 normalise_kind cases). Full backend suite on the final tree, fresh local Postgres 16, python3.13 venv, alembic upgrade head, Azure env unset: 1444 passed, 1 skipped, 0 failed (no failures; summary line not printed by the repo pytest config, counted from the progress output).
- Left: re-run T1 live with the v2 prompt is for the Studio Lead (spends from the tuning cap).

# STATUS (T-222) - S2 wrong-model pricing, R1 cache, claim-check resume, limits file; no live call, no spend

Branch `p/sme-council-tender-drafting/T-222` (off main). Not merged. No migrations. `eval/keys/`, `demo-data/`, `eval/budget.json`, ledger, results, extract.py and its prompt untouched. Azure env unset for every test run.
- 1. S2 (T-219/T-221 review): `AIUnavailable` now carries `model` (what the reply reported, via `_clean_model`; None for transport errors) and `run_task` settles a failed call under that model instead of "unknown". `LedgerBudget.settle` no longer prices an unapproved or unnamed model at gpt-5-mini rates: it charges the larger of the hold's worst case and every token at `UNAPPROVED_USD_PER_MILLION` ($180, the dearest price in aicost), recorded as output tokens so `spent()` stays right, row flagged `unpriced`, and still raises ModelMismatch (exit 7). So a truncated wrong-model reply is caught (no double-cap retry, no `ai_truncated` result). A failed call that reported no model at all keeps the old handling (worst case, no mismatch). `build_live_provider` passes `checked_price=2.0` (the approved model's price), so the app's own guard trips on an unknown or dearer model; a gpt-5-mini date suffix is fine.
- 2. R1 latent bug: `RECORDING_PHASES = {"R1"}` is cleared once at phase start (only on a fresh start, so a resume keeps recordings already made) and never per item; R2 and tuning keep the per-item clear. R1 is still not in `LIVE_PHASES`; the tests patch that to exercise it.
- 3. Live path with non-empty retrieval: seeded evidence rows + real `Hit`s through LiveFake; draft and claim check both held and settled for all 5 questions, claim check receives the real cited passages.
- 4. Resume after a claim-check stop: a live run appends the settled draft to `results/<phase>.drafts.jsonl` (fsynced) before its claim check; a resume reuses it, so the draft is not paid twice. A fresh phase (no results) deletes the sidecar first. NEW FILE to know about: commit or ignore `eval/results/<phase>.drafts.jsonl` with the results.
- 5. Missing `eval/demo_word_limits.json` (new `DEMO_LIMITS_FILE`) is `PhaseNotReady`. 6. The file now ends with a newline (test).
- Review fixes (CHANGES, M1/M2): a wrong-model failure with zero reported tokens is no longer swapped to gpt-5-mini: only "unknown" is; an unapproved model is charged the hold's token estimate (or reported tokens) at $180/M, flagged `unpriced`, ModelMismatch (exit 7). The drafts sidecar is reset only when `<phase>.jsonl` did not exist before the run (T3/E2/E3 start with a draft). A truncated last line in `<phase>.drafts.jsonl` is skipped with a warning. Comment at ai.py fixed. COMMIT `eval/results/<phase>.drafts.jsonl` alongside `<phase>.jsonl` after every live run, including a stopped one (a fresh clone resumes from it).
- Left: item 7 (a demo ref with its own limit that exercises the shorten path) not done: `test_demo_word_limits_match_the_pack_source_tables` pins the file to the pack-source tables, so a limit not printed in a pack would break it. Do it with a real pack-source change or a test-only fixture. The $180 unapproved price is a blunt upper bound, fine for a stop-the-run case. Not run live.
- Mutation checks (each fails its test without the fix): no model on AIUnavailable settle, no checked_price, R1 cleared per item (2 tests), no saved-draft reuse.
- Tests: 18 new in tests/test_tender_eval.py (module 183 -> 201). Full backend suite on the final tree, fresh DB, python3.13 venv, alembic upgrade head, Azure env unset: 1399 passed, 1 skipped, 0 failed (422 s).

# STATUS (T-221 slice 1) - T1/T2 are real end-to-end calibrations; no live phase served from ai_cache; provider errors stop cleanly; no live call, no spend

Branch `p/sme-council-tender-drafting/T-221` (off main). Not merged. No migrations. `eval/keys/`, `demo-data/`, `eval/budget.json`, ledger and results untouched; extract.py and its prompt untouched.
- Plans (`eval/run.py build_plan`): T1 and R2 (`end_to_end_1`) = extract S04 + 5 draft items (each runs the claim check) = 6 items. R1 (`end_to_end_3`) = 3 packs x (1 extract + 5 drafts) = 18. T2 (`tuning_demo`) = 3 packs x 3 passes x (1 extract + 2 drafts) = 27 (`TUNING_QUESTIONS_PER_PACK` 2, reduced from 3 after the review: T1 + T2 had to stay under the tuning cap). Question source: no demo-pack answer keys exist (keys are held-out only), so the first N question refs and texts of each demo pack come from the frozen `eval/keys/retrieval_labels.json` (qa's hand labels of S04/S08/S12, pack order), read only, nothing invented; word limits come from the new committed, non-frozen `eval/demo_word_limits.json`, copied from the pack-source tables (review C1) and checked against them by a test. Rule, as in the held-out keys: a limit printed with the question is its word_limit (S04 4.4(a) 400, S08 Q1/Q2 750, Q3 500, Q4 400, S12 Q5 400); a limit shared across questions (S04 4.1-4.3, "1,000 words across 4.1-4.3") is null on each member; a combined limit inside one item (S08 Q5 parts a and b, 1,000) is that item's limit; a page limit or none (S12 Q1-Q4) is null. A missing pack or file is `PhaseNotReady`.
- Worst case per phase (re-measured after the review): sum of every hold's worst_usd on a dry run on a seeded tenant (real retrieval, prompts and chunks; the claim check priced with every retrieved passage cited, one call per question, no repair or double-cap retry), plus the reviewer's +$0.005 per claim check for a real, longer draft. T1 $0.282 (14% of the $2.00 tuning cap). T2 at 2 questions per pack about $1.34 (at 3 it was $1.76, and T1 + T2 = $2.04 was over the cap, hence 2). T1 + T2 = $1.62, so about $0.38 is left for T3, whose own worst case is about $1.3: T3 can run only partly in the worst case and the per-call holds stop it (review S5); expected spend is near half the worst. R1 about $0.87, R2 $0.282 (recording cap $1.40: $1.15). Word limits do not change the hold estimates.
- S1: a live (`not ctx.dry`) phase clears the demo tenant's ai_cache before every item, whatever the provider's `cacheable` says (ai_cache is read before every call), and tuning phases set `provider.cacheable` False during the run (restored after) so nothing is written back. RESEED_NOTE is still printed. Tests fail with the clear disabled.
- S4: an AppError with an `ai_` code (ai_rejected, ai_unavailable) stops the phase cleanly (item not recorded, hold already settled at worst case, main exits 8 with "live phase stopped early", no traceback). Other AppErrors (tenant, DB) stay fatal.
- S3: `main(["T1","--live"])` tests with env set and `build_live_provider`, `LIVE_LEDGER`, `RESULTS_DIR` monkeypatched: non-dry ledger rows, results written, exit 0; exit 7 (wrong model); exit 8 (sub-cap; AIUnavailable; ai_rejected).
- S6: a non-tuning phase is also refused when `not ctx.dry`. (One older test used E1 with a live ledger and the fake; it now uses T1.)
- Left: R1 latent bug: the per-item live clear would delete R1's recording cache after every item (R1 feeds the demo cache); before R1 goes live, clear once at phase start for the recording group (R2 keeps clearing per item) and add a test that a live R1 leaves every item's rows. A stop inside the claim check re-pays the draft on resume (small). No live-path test yet with non-empty retrieval (draft and check calls through LiveFake). Not done: S2 (wrong-model pricing / AIUnavailable carrying the reported model) is left for slice 2. Not run live.
- Tests: 25 new in tests/test_tender_eval.py (1356 -> 1381; the 5 after the review: word limits vs pack-source tables x3, printed limits reach the items, cache off during a tuning run). Full backend suite, fresh DB, python3.13, Azure env unset: 1381 passed, 1 skipped, 0 failed (375 s).

# STATUS (T-219 slice 1) - `--live` enabled for T1, T2, T3 only; no live call made, no spend

Branch `p/sme-council-tender-drafting/T-219` (off main). Not merged. No migrations. Frozen keys, FROZEN.sha256 and packs untouched.
- `eval/run.py`: `--live` runs only T1-T3 (`LIVE_PHASES`). E1-E4, R1, R2 (and config, retrieval) with `--live` exit 3: "wait for the L1 configuration freeze (EVAL.md TBD rows filled and committed)". `run_phase` also refuses any non-tuning phase when the provider is not the fake (defence in depth). Live needs `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_MINI`; any missing or blank: exit 6, no client built, no call. The key is only handed to the client, never printed.
- Live uses the app's `app.ai.AzureOpenAI` (api responses, headroom 0, 180 s timeout and deadline, 2 retries), `Ledger(eval/ledger.jsonl, dry_run=False)`, results in `eval/results/`. Every call goes through `LedgerBudget` (hold under the file lock, group and total cap, worst-case charge on unknown outcome, ledger-rows-without-results refused, resume, cache clear for T2/T3). `main` now also wires the pack loader (app parser) and the retriever (`search_evidence`, APP_PASSAGES, RETRIEVAL_FLOOR) which were missing in the dry path too.
- Model check: `LedgerBudget.settle` now stops the run (ModelMismatch, exit 7) for a successful reply whose model is not `gpt-5-mini*`, including a missing model ("unknown"; only a failed call may lack a name). The mismatch settle row is written and priced first; the item is not recorded. Any other stop (cap, AI unavailable) in live exits 8.
- Tests: 27 new (26 net of one replaced) in `tests/test_tender_eval.py` (E/R refusal, missing env, fake client through holds and settles on a temp ledger with dry_run False, wrong or missing model stops, sub-cap and total cap, results-missing refusal). Full backend suite, fresh DB: 1356 passed, 1 skipped, 0 failed.
- Run T1 live (Studio Lead; spends up to the $0.40 phase worst case, tuning cap $2.00). Fresh local Postgres, then from `products/sme-council-tender-drafting/app/backend` (python3.13 with deps; `DATABASE_URL` local, e.g. `postgresql+psycopg://studio:studio@localhost:5432/tender_eval`):
  `alembic upgrade head`
  `cd ../.. && export PYTHONPATH=$PWD:$PWD/app/backend`
  `UPLOADS_PER_HOUR=1000 UPLOAD_PAGES_PER_DAY=100000 python -m eval.seed`
  `AZURE_OPENAI_ENDPOINT=... AZURE_OPENAI_API_KEY=... AZURE_OPENAI_DEPLOYMENT_MINI=... python -m eval.run T1 --live`
  Then commit `eval/ledger.jsonl` and `eval/results/T1.jsonl`. T1, T2 and T3 all clear the demo tenant's ai_cache (since T-221, every live phase does, before every item): reseed before any demo.
- Not done: nothing run live; the real client was not exercised against Azure (only constructed in a test). The first live call is the first proof the endpoint form and headroom-0 reasoning caps work; with headroom 0 a reasoning-heavy answer may truncate (the harness retries once at double cap, priced).

# STATUS (T-216 slice 4) - RM3 pseudo-relevance feedback added and enabled; recall@8 0.745 -> 0.764 (below the 0.8 trigger); no model calls, no spend

Branch `p/sme-council-tender-drafting/T-216-s4` (off main). Not merged. No migrations. Frozen keys, FROZEN.sha256 and packs untouched.
- Method (label-free, parameters fixed in DESIGN 4.2 before measuring): RM3 over the first-pass candidates, `PRF_FB_DOCS` 10, `PRF_FB_TERMS` 10, `PRF_ORIG_WEIGHT` 0.5 (Anserini defaults), term weight = rank-weighted tf/length x idf. `PRF_ENABLED` in `tender/evidence.py` turns it off (old ranking exactly). `Hit.rank` and `RETRIEVAL_FLOOR` stay first-pass; code boost +1.0 and the relative year/acronym boost unchanged (added to the second-pass rank). One extra tenant-scoped statement (`_DF`) per search. No bigram/proximity method tried.
- Measured once (fresh DB, alembic upgrade head, seed with `UPLOADS_PER_HOUR=1000 UPLOAD_PAGES_PER_DAY=100000`, `python -m eval.run retrieval`; PRF off then on, same seed): pooled recall@8 0.745 -> 0.764; primary hit 0.964 -> 1.000; all_primaries 0.821 -> 0.821. Per pack recall: S04 0.669 -> 0.646, S08 0.833 -> 0.769, S12 0.733 -> 0.867. Latency per search 7.5 -> 45 ms (30 questions, 32-passage tenant). Ship rule met, so enabled. Mixed per pack and 28 questions: treat the gain as noise-level. Still below 0.8.
- Tests: 7 new in `tests/test_tender_ingest.py` (off = first-pass ranking, deterministic, rank unchanged, floor/code semantics, tenant isolation, weight model, a-priori parameters); the 4 boost-arithmetic tests now pin `PRF_ENABLED` False.
- Left: embeddings (ask-first), criteria in extraction, the held-out run after the freeze. If the 45 ms matters, cache or fold the feedback-term df into the `_STATS` pass.

# STATUS (T-218) - pack builder CLI safety; no pack, key or frozen file touched

Branch `p/sme-council-tender-drafting/T-218` (off main). No model calls, no spend.
- 1. `build_docx.py` uses argparse: no args or an unknown arg prints usage and exits 2 without writing; `--help` exits 0; `--check` unchanged (rejects `--only`/`--allow-frozen`). Rebuilding needs explicit `--write`; it skips packs listed in `eval/keys/FROZEN.sha256` (the 9 held-out) unless `--allow-frozen`; `--only S08 [S12 ...]` limits it, and `--only` naming a frozen pack without `--allow-frozen` fails (exit 2).
- 2. T-217 review S2: the paragraph break no longer fires while the page holds only the headings just placed (a long paragraph under a fresh heading stays with it). `--check` still passes for all 12 packs, so no committed layout changed.
- 3. T-217 review S3: `test_s08_reconciled_counts` pins 14 CCTV + 5 alarm-only sites, 168/60 site-months, 3.3 categories 4+6+9=19.
- Tests: 21 new in test_tender_build_docx.py (40 total); the S2 test fails on the old guard.

# STATUS (T-217) - S08 counts reconciled, builder table/heading fix, test and EVAL.md nits; no frozen file touched

Branch `p/sme-council-tender-drafting/T-217` (off main). Not merged. No model calls, no spend.
- 1. S08 prose now matches Appendix 1 (14 camera sites + 5 alarm-only = 19 alarm sites): 3.2 "14 sites with 138 cameras", Lot 1 "14 CCTV sites | 168 site-months" (14x12), Lot 2 "5 alarm-only sites | 60 site-months" (5x12), Appendix 1 intro "14 CCTV sites". None of these sentences is in eval/keys/retrieval_labels.json. Only the S08 .docx rebuilt; SOURCES.md hash now 66b37297b90162e7. `build_docx.py --check` passes for all 12.
- 2. Builder: a table (or heading run) no longer breaks when the page holds only the headings just placed (`heads_on_page`). 2 new tests (parametrized), in test_tender_build_docx.py.
- 3. Real-library retrieval test bound now `len(evidence docs)` instead of 32.
- 4. EVAL.md amendment defines all_primaries_hit_rate and labels_sha256.

# STATUS (T-212) - T-194 builder leftovers done; S08 Appendix 1 now 19 sites; no frozen file touched

Branch `p/sme-council-tender-drafting/T-212` (off main). Not merged. No model calls, no spend, no migrations.
- 1. Heading before a table: if the table would force its own break (page words + heading run + table > 900), the break goes before the heading. 2. `--check` rebuilds into a temp dir and compares `fingerprint()` (properties, footer, every paragraph with style, bold and page-break runs, every table cell; not zip bytes) with `demo-data/packs/*.docx`; exit 1 on drift or a missing file; never writes into packs/. 3. Headings are `#{1,3} ` only (`#5 x`, `#### x` stay text). 4. Page budget: 450 words for text, tables never split and a page with a table may reach `TABLE_PAGE_WORDS` = 900 (documented in the docstring, same behaviour as before). 5. `app/backend/tests/test_tender_build_docx.py` (19 tests).
- 6. S08 (demo pack): Appendix 1 gains one row, "Other sites | 5 | 0 | Alarm only", so sites total 19 (3.3 table: 4+6+9) and cameras stay 138. No retrieval_labels text touched; S08 has no key. S08 .docx rebuilt (still 10 pages), SOURCES.md hash updated to f13e0bd3b1fd9bf8.
- Frozen packs: the new builder reproduces all 11 other committed .docx content-identically (`--check` passes), so none was regenerated. Only S08 .docx changed.
- Tests: full backend suite, fresh DB starter_test, 1295 passed, 1 skipped, 0 failed (1276 + 19 new).
- Note: `python3` here lacks python-docx; use `python3.13` for the builder.

# STATUS (T-215) - T-206 review nits done; no model calls, no spend; frozen keys and packs untouched

Branch `p/sme-council-tender-drafting/T-215` (off main). Not merged.
- Real-library test bound `<= e+400` is now `<= 32` (32 evidence files, E-n = file n; verified it passes, no other bound needed). Stale test-module docstring fixed too.
- Docstrings: `eval/run.py retrieval_diagnostic` (which callers it mirrors) and `eval/score.py retrieval_recall` (any vs all primaries).
- `eval/results/retrieval.json` now has `labels_sha256` (`5d9541d3...3d3c`, equals the FROZEN.sha256 entry) and `all_primaries_hit_rate`. Rerun locally (fresh DB, alembic, seed, `python -m eval.run retrieval`); recall unchanged: 0.745 at k=8, primary hit 0.964.
- `all_primaries_hit_rate` pooled 0.821 (S04 0.778, S08 1.0, S12 0.7), also under `at_app_passages` (0.821).
- `.gitattributes` in the product dir: `eval/keys/**`, `demo-data/packs/*.docx`, `demo-data/pack-sources/*.md` are `-text`. Freeze test passes; it now asserts exactly 9 held-out packs and that the attributes exist.
- Full backend suite on the final tree (fresh Postgres): 1281 passed, 1 skipped (1276 + 5 new tests).

# STATUS (T-216 slice 3) - APP_PASSAGES 5 -> 8 chosen against the token budget; seen recall 0.745; criteria expansion not possible (no such field); recall@8 still 0.745, below the 0.8 trigger

Branch `p/sme-council-tender-drafting/T-216`, off main (slice 2 merged). Not merged. No migrations, no model calls, no spend.
- Task 1 done. `APP_PASSAGES = 8`. Rule fixed a priori (DESIGN 4.3, not swept on recall): the largest k up to 8 where (a) the worst draft reservation (1,500-char question, every passage at `APP_PASSAGE_CHARS` = 1,000) is under 21.5k and (b) a typical 6k settled draft plus a re-check citing all k passages (3,000-char draft) reserves at most 30k. Draft worst reservation: k=5 13.0k, k=6 14.0k, k=7 15.0k, k=8 16.0k. Pair (6k + check): k=5 23.7k, k=6 24.7k, k=7 25.7k, k=8 26.7k. So 8 fits. Test `test_app_passages_is_the_largest_k_that_fits_the_budget`; the whole-flow trial-day test now builds its draft with `APP_PASSAGES` passages. DESIGN 4.3 (reservation, flow table, diagram) updated; the draft reserves about 12 to 16k now (was about 11.3k).
- Seen recall (pooled, fresh DB, alembic upgrade head, seed with `UPLOADS_PER_HOUR=1000 UPLOAD_PAGES_PER_DAY=100000`, `python -m eval.run retrieval`): what the drafter sees now equals k=8: recall **0.745** (was 0.626 at the 5 it saw), primary hit **0.964** (was 0.929). Retrieval itself is unchanged: k=8 0.745 before and after, S04 0.669, S08 0.833, S12 0.733. Still below the 0.8 trigger at k=8, but the drafter now sees everything retrieval returns at k=8. `eval/results/retrieval.json` refreshed (`app_passages` 8).
- COST of task 1 (review blocker 1): the largest pack that fits one trial day drops from 3 questions to 2 (draft reserves 14.1k typical instead of 11.3k; `test_upload_extract_draft_and_check_fit_the_30k_trial_day`, asserts >= 2, no margin left). Studio Lead decision: keep k=8 and accept the trade for seen recall 0.745 vs 0.626. The a-priori rule now includes this whole-flow test (DESIGN 4.3 rule (c)). The Lead logs it in DECISIONS.md. The trial pool (49k) now gives 2 full pairs a day, a third draft is admitted but its check waits (DESIGN fixed). The APP_PASSAGES item from slices 1 and 2 is closed.
- Pre-existing gap (review point 6): a question with no word limit can draft up to about 16k characters and its check alone reserves about 33.7k, over the 30k trial day at any k. A 1,000-word limit with all 8 cited reserves 24.2k for the check. Not caused by this slice; consider capping the draft text sent to the check.
- Task 2 (criteria expansion): NOT DONE, nothing to expand with. The data model carries no scoring criteria or guidance per question: `Requirement` and `ExtractItem` hold ref, kind, text, word/page limit, marks, weight_pct, pass_fail, deadline, source_quote (the question's own words). Marks and weights are numbers, not text. Adding it means changing the extraction schema and prompt (a recorded-run change, needs model calls), so it is out of scope for a no-spend slice. Not measured, no number. To do it later: add an optional `criteria` string to extraction, append it to the query at a fixed lower weight chosen a priori.
- Task 3 (STATS cache): NOT DONE on purpose. `_STATS` is one cheap aggregate per search; a per-tenant cache needs invalidation on upload, delete, purge and reopen across worker processes, which is not a 15-minute change. Revisit if a tenant reaches thousands of passages.
- Tests (final tree after review CHANGES, fresh DB, full backend suite): 1276 passed, 1 skipped, 0 failed (one hardcoded `app_passages == 5` in `test_tender_retrieval_eval.py` fixed to `APP_PASSAGES`).
- Left for T-216: rerank or embeddings (the other ways to the 0.8 trigger), criteria in extraction, one held-out run after the freeze.

# STATUS (T-216 slice 2) - relative boost capped, floor tests rank, must_have_tokens returns a kind; recall unchanged

Branch `p/sme-council-tender-drafting/T-216`. Not merged. No migrations, no model calls.
- Done (review findings 1, 2, 5): year/acronym part = min(number of matching year/acronym tokens, 1) x 0.25 x best (code +1.0 absolute, total cap 3.0); `RETRIEVAL_FLOOR` tests `rank`, except a hit with a code match passes; `must_have_tokens` returns (pattern, weight, kind) with kind "code"/"relative", all callers updated. DESIGN 4.2 updated; EVAL.md and `eval/seed.py` document `UPLOADS_PER_HOUR=1000 UPLOAD_PAGES_PER_DAY=100000` for the seed.
- Recall (pooled, fresh DB, alembic upgrade head, seed, `python -m eval.run retrieval`): before 0.745 (k=8) / 0.626 (k=5) / primary hit k=8 0.964; after 0.745 / 0.626 / 0.964 (unchanged, so no EVAL.md number note). Still below the 0.8 trigger. `eval/results/retrieval.json` refreshed.
- Tests: 4 new in `tests/test_tender_ingest.py` (four acronyms do not overtake, 3-token boost is exactly 0.25 x best, floor rejects weak boosted hit, floor keeps code match); `test_must_have_tokens` checks kinds.
- Left for T-216: APP_PASSAGES 5 -> 6-8, rerank or criteria expansion, STATS cache, one held-out run after the freeze.

# STATUS (T-216 slice 1) - year/acronym boost relative to the best rank; recall@8 0.745, still below the 0.8 trigger

Branch `p/sme-council-tender-drafting/T-216` (off main). Not merged. No migrations, no model calls.
- Done: in `tender/evidence.py` a year or acronym now adds `TOKEN_BOOST (0.25) x best rank of that search`; the code boost stays +1.0 absolute (still beats any rank < 1); `RETRIEVAL_FLOOR` still applies to `score`. 0.25 kept as the a-priori design value, not swept on labels. DESIGN 4.2 and EVAL.md retrieval row updated.
- Recall (pooled, `UPLOADS_PER_HOUR=1000 python -m eval.run retrieval`, same seed): before 0.727 (k=8) / 0.602 (k=5) / primary hit k=8 0.929; after **0.745 / 0.626 / 0.964** (k=5 primary 0.893 -> 0.929). Per pack k=8: S04 0.669, S08 0.778 -> 0.833, S12 0.733. Equals the "boost off" figure from T-214, so the old absolute boost was costing about 0.02; the relative boost does not add beyond it. **Still below 0.8.**
- Tests (`tests/test_tender_ingest.py`): acronym passage outranks an equal one; strong match not overtaken by a weak acronym passage (boost equals 0.25 x best rank); code boost still +1.0 and wins.
- Left for T-216: APP_PASSAGES 5 -> 6-8 against the token budget (DESIGN 4.3), rerank or criteria-based expansion, STATS cache per tenant, document UPLOADS_PER_HOUR=1000 for the eval seed, one held-out run after the freeze.

# STATUS (T-214) - retrieval rescoring: BM25 only, recall@8 0.73 (below the 0.8 trigger) - review CHANGES applied, awaiting re-review

Branch `p/sme-council-tender-drafting/T-214` (off main). Not merged. No migrations, no model calls.
- Done (reviewer findings 1 to 8): BM25 length now distinct lexemes on both sides; SYNONYMS map and expansion removed (BM25 only); `rank` is absolute (BM25 over the question's own ceiling, in (0, 1)) so `RETRIEVAL_FLOOR` works again (default 0.0 kept); 4 statements per search instead of about 43 (no per-word numnode, no restemming); stale boost comment fixed; DESIGN 4.2 and EVAL.md updated; `tenant_id` added to the `_DF` join.
- Recall (pooled, `python -m eval.run retrieval`, seed with `UPLOADS_PER_HOUR=1000`): main 0.524 (k=5) / 0.682 (k=8); previous branch tip with synonyms 0.642 / 0.817; now **0.602 / 0.727**, primary hit k=8 0.93, k=5 0.89. **k=8 is below the 0.8 trigger**; that is the honest figure. Per pack k=8: S04 0.669, S08 0.778, S12 0.733.
- Latency on the 32-passage demo tenant (30 questions): 11.9 ms and 43.5 statements per search before, 5.3 ms and 4.0 after.
- Note: the +0.25 year/acronym boost now acts on an absolute rank (top-hit median about 0.12, all returned ranks 0.017 to 0.385 on the demo tenant), so it lifts any passage with a year or acronym above every passage without one. Switching it off gives 0.745 / 0.626 on these labels, 0.1 gives the same as 0.25; left unchanged (not tuned on labels).
- Tests: new `_bm25` length test, candidate rule, floor test, per-tenant df test in `tests/test_tender_ingest.py`; synonym test removed, rare-words test kept.
- Left (follow-up): raise `APP_PASSAGES` against the token budget (DESIGN 4.3), a rerank pass, query expansion from scoring criteria or embeddings; STATS cache if a tenant reaches thousands of passages; the seed docs should say `UPLOADS_PER_HOUR=1000` is needed.

# STATUS (T-206 part B) - keys for all 9 held-out packs written; awaiting independent checker

Branch `p/sme-council-tender-drafting/T-206`. Part A is committed (1c2f77e); part B is not. No model calls; keys hand-derived from `demo-data/pack-sources/*.md`.
- Done: README rules 15-19 added (synthetic refs `<section>-<n>` for unnumbered items, "Question" label dropped, Studio Lead decision that general-rule limits stay copied and a missed rule is an extraction miss, SQ/briefing items not keyed, marks packs). Keys S02 (9 q, 10 mandatory), S03 (9 q, 11), S06 (8 q, 11, marks 60), S07 (10 q, 10), S10 (8 q, 9 incl. Q0 plus 8 bullets), S11 (13 q, 10); items incl. deadline 20/21/20/21/18/24. Earlier: S01 18 q, S05 16 q, S09 20 q. `tests/test_tender_pack_keys.py`: 10 passed (QUALITY_TOTAL/MARKS_TOTAL with line pointers).
- Left: demo-pack retrieval labels for S04/S08/S12; independent checker of all 9 keys against the packs (check limits, general-rule copies, mandatory sets); the pre-registration commit in EVAL.md.
- New ambiguities: (1) S03 4.3 "one side per case study": page_limit 1 plus case_studies 2; S10 Q7 "one A4 page for both examples": page_limit 1 (no per-item count). (2) S06 PF11 keyed mandatory from the free-text paragraph (validator item 4 asked for a pack fix; the md still has it as a paragraph). (3) S06 Q5 (a)/(b) one item. (4) S07/S02 numeric refs ("1", "9") are bare numbers, so ref matching is weak for them. (5) S11 briefing "mandatory" in key dates vs conditional in 1.3: not keyed. (6) S10 1.4 EL-exemption and SSIP "or plan" bullets keyed verbatim. (7) S02 Q1/Q4 750 words, general rule 500 copied to the other 6. (8) S06 Q4 to Q6 shared 1,200 words: word_limit null.

# STATUS (T-206 part A) - keys for S01, S05, S09 written; awaiting part B

Branch `p/sme-council-tender-drafting/T-206`. Not committed. No model calls; keys written by hand from `demo-data/pack-sources/*.md`, `demo-data/evidence/` not read.
- Done: "Key conventions (pre-registered)" in `eval/keys/README.md` (14 rules, covers every item in T-194-validator item 7 a-g except the S10 unnumbered-bullet ref rule). Keys `eval/keys/S01-...json` (18 questions, 11 mandatory, 1 deadline), `S05-...json` (16 questions, 16 mandatory incl. Q11, 1 deadline), `S09-...json` (20 questions, 11 mandatory, 1 deadline). Test `app/backend/tests/test_tender_pack_keys.py`: 4 passed (quality totals S01 70, S05 60, S09 70).
- Left: keys for S02, S03, S06, S07, S10, S11 (add each pack's quality total to `QUALITY_TOTAL` in the test); demo-pack retrieval labels for S04/S08/S12; independent checker of all keys against the packs; then the pre-registration commit in EVAL.md.
- Ambiguities hit: (1) General-rule limits (S05 2.4 gives Q12 400 words, no heading limit) are copied to the question; an extractor that misses 2.4 will lose A2 on Q12 (rule 5; flip to null if the checker prefers). (2) S05 Q16 "2 sides of A4" gives page_limit 2, word_limit null. (3) S01 2.4 "no more than 100 words of supporting statement" keyed as word_limit 100 on the mandatory item; S05 Q11 150. (4) S09 SQ Section D parts say "pass/fail except where noted" but list information requests; none keyed (only Section A M1-M11). (5) S05 Q15 (a)/(b) is one item, so refs "15(a)" in the pack are not separate. (6) Deadline ref is "" because packs print none; matching falls back to text. (7) S05 asterisk list and S01 asterisks ignored. (8) Not-yet-decided for S10 1.4 unnumbered bullets (ref rule e): use bullet text, ref "" is not allowed by the test for non-deadline items, so give such items a synthetic ref like `1.4-1` and record it in the README.

# STATUS (T-207 - FINAL: bracketed-heading rule removed after re-review 3; see reviews/T-207-review.md. Kept: `_stated` own-limit-wins, partial-token reporting, DESIGN nit-6 note, KL cases) (T-207, T-199 review non-blocking leftovers) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-207` (off main). Not merged. No migrations, no frontend change, no live model calls.
- 1. Heading rule: documented both known edges in EVAL.md "Known limits"; cases in new `eval/extraction_known_limits.json` (no case file existed; read by `test_known_limit_cases_hold`). Narrow fix for the false negative only: a short line ending in a bracketed word limit and followed by a blank line and a body paragraph is a heading (`extract._is_bracketed_limit_heading`, used only where the quote opens its own block). All existing extract tests pass. Still open: same heading directly above the question with no blank line (KL-2), and the impersonal-earlier-question false positive (KL-3).
- C1 fix (review): the bracketed-heading rule refuses instruction/question lines, and `_stated` searches from the quote forward first so the question's own limit wins. Reviewer probes are regression tests (`test_an_instruction_ending_in_a_bracketed_limit...`, `test_the_questions_own_limit_wins...`, KL-4 to KL-6).
- 2. Token reporting: `run_task` attaches the tokens of the calls that returned to any `AppError` it raises (`task_tokens`); `draft_answer` adds a failed shorten retry's tokens; `draft_handler` adds earlier drafts to the failing call's own. Tests `test_tokens_spent_inside_a_draft_call_that_then_fails_are_kept_on_the_task` (ai_invalid_output after one billed call: 200/100) and `test_a_failed_shorten_retry_keeps_the_draft_and_counts_its_tokens`.
- 3. T-189 nit 6: KEEP (identical redraft still makes a version and counts toward 5 a day); documented in DESIGN.md section 4.3. No code change.
Verify: see the command in the T-199 block below.

# STATUS (T-199 + T-201 review leftovers) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-199` (off main). Not merged. No migrations (no `alembic check` needed), no frontend change, no live model calls.

## Per item
T-199
- a. already done, evidence: `tests/test_tender_claimcheck.py::test_upload_extract_draft_and_check_fit_the_30k_trial_day` (every call fits, a 2+ question pack fits one trial day). DESIGN.md section 4.3 now carries the calculation and the refusal behaviour.
- b. already done, evidence: sign-off and edit lock the pack FOR UPDATE (`routes/tender.py` `_lock_pack`; `tests/test_tender_export.py::test_signoff_takes_the_pack_row_lock`, `tests/test_tender_review.py::test_an_edit_racing_a_sign_off_waits_for_it_and_is_refused`); draft save reads the pack FOR SHARE (`tender/draft.py` `draft_handler`, `test_tender_draft.py` signed-between-queue-and-run test).
- c. done: DESIGN.md "8 passages" -> 5 (`APP_PASSAGES`) in the flow diagram, the sizing bullet (reservation about 11.3k) and the `draft` task table.
- d. already done, decision confirmed: an edit after ready moves the pack to `drafting` (`reopen_pack`) and the draft is unchecked, so `pack_checked` is false. Test `test_tender_claimcheck.py::test_an_edit_makes_the_draft_unchecked_and_does_not_leave_a_ready_pack_ready`, and `test_adding_or_editing_a_requirement_reopens_a_ready_pack`.
- e. already done: `RETRIEVAL_FLOOR = 0.0` in `tender/draft.py` (tuned in L1).
- f. nits 5-10 of reviews/T-189-review.md:
  - 5 done: `redraft` takes the queue advisory lock before counting the daily redrafts.
  - 6 DEFERRED: skipping a duplicate version would change the redraft limit semantics (an identical redraft would never count, the 5-a-day test relies on versions); needs a product decision, harmless as is (cost is zero on a cache hit).
  - 7 done: `hashtextextended` in the extract, draft and check routes (no `hashtext` left in `app/`).
  - 8 done: `GET /requirements/{id}/draft` selects only version, author, word_count, created_at for the list and loads the text of the chosen version only. Test `test_get_draft_returns_the_chosen_version_text_and_a_light_version_list`.
  - 9 done: a failing draft handler attaches the tokens used so far (`AppError.task_tokens`), `runner.run_one` records them. Test `test_tokens_used_before_a_failure_are_kept_on_the_task`.
  - 10 done: `split_sentences` keeps "Ltd. and", "e.g. 9001", "No. 5" together (lowercase or digit follower). Test `test_trimming_does_not_split_on_abbreviations`. Known limit: an abbreviation followed by a capitalised word still splits.

T-201
- 7. done: `extract._is_heading` refuses a one-line block that opens with a question verb. Test `test_tender_extract.py::test_an_unnumbered_one_line_previous_question_is_not_taken_as_the_next_heading`.
- 8. already done: `queue_check` takes the pack row FOR UPDATE (`routes/tender.py`, `test_tender_review.py::test_queue_check_still_works_with_the_pack_row_locked`); sign-off locks too (see b).
- 9. done, no code change: EVAL.md "Threat notes" lists the sentence-initial one-word name and the no-figure/no-name residual for L1.
- 10. done: `maintenance.purge` deletes soft-deleted evidence documents (passages cascade) 90 days after `deleted_at` unless a pack with an exports row has a draft citing one of their passages (`EVIDENCE_PURGE_DAYS`, key `soft_deleted_evidence`); DATA.md rows updated. Tests in `tests/test_tender_t199.py`: `test_purge_removes_evidence_deleted_over_90_days_ago_and_its_passages`, `..._keeps_recently_deleted_and_live_evidence`, `..._keeps_evidence_cited_by_an_exported_pack`, `..._removes_aged_evidence_when_the_pack_was_never_exported`.
- 11. already done, verified: sign-off and export both call `claimcheck.export_check` server-side (`routes/tender.py`; `test_tender_review.py::test_signoff_reruns_the_gate_on_the_server_even_if_the_pack_says_ready`, `test_tender_export.py::test_export_refused_without_sign_off` and the tamper tests).

## Review fixes (reviews/T-199-review.md, CHANGES)
- M1 done: the purge protects everything the export appendix prints: `[E-n]` markers in the draft text, `cited_ids`, `outside_ids` and the claims' `cited_ids`, for drafts of packs with an exports row. Tests `test_purge_keeps_evidence_cited_only_through_outside_ids_or_the_text`, `test_one_tenants_export_does_not_protect_another_tenants_evidence_with_the_same_number`.
- `_is_heading` narrowed: a question-verb line is the previous question only if it also says you/your/us; "How we deliver social value (max 300 words)" is a heading again (test extended).
- Dead "No." rule removed from `split_sentences`; `AppError.task_tokens` declared on the class. Known: tokens spent inside a `draft_answer` that then raises are still not reported (ai_usage has the real spend).

## Verify
`cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python3.13 -m pytest -q -o addopts=""` (fresh Postgres: role studio/studio superuser, db starter_test; `pip install -r requirements-dev.txt`). New tests: `tests/test_tender_t199.py`.

# STATUS (T-204, T-192 review follow-ups S1, S2, S4, S5, S8 + fragile test) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-204` (off main). Not merged. No migrations, no frontend change, no live model calls.

## Done
- S1: `export.load_rows` is the only reader of the gate inputs; `claimcheck.load_gate_inputs` is `export.gate_inputs(export.load_rows(...))`.
  Sign-off, export-check and export share it (test: `test_one_loader_feeds_export_signoff_and_claimcheck`).
- S2: `Rows.live` is the set of live display numbers (what the gate needs); `Rows.evidence` holds full items only for passages cited by the
  claims or the answer text. Test with an extra uncited live item.
- S4 DECISION: export moves the pack `signed` to `exported`. The route now locks the pack FOR UPDATE (`_lock_pack`) because it writes the row.
  Re-download from `exported` still works (each click adds an `exports` row), reopen is allowed from `exported`. Frontend already treats
  `exported` as signed and reloads after the download, so no frontend change.
- S5 DECISION (revised after review C1): keep GET, but the route itself requires X-Requested-With (403 csrf_check_failed), because Lax cookies ride
  cross-site top-level GETs and CsrfGuard only covers unsafe methods. `apiDownload` already sends it. Tests added; e2e run for the download.
- Also: evidence-race 409 not 500 (live set trimmed to the loaded snapshot), `exported` badge green, extra tests for exported edits/re-download.
- S8: reopen sets `ready` only if `claimcheck.pack_checked` passes, else `drafting` (e.g. evidence removed after sign-off). Test added.
- Fragile appendix test now counts claims of the latest draft version only.

## Verify
Backend full: see report. Frontend: `npx vitest run`, `npx tsc -b`. A fresh Postgres needs role studio/studio (superuser) and db starter_test.

# STATUS (T-192 part 2: Playwright e2e of the 7 SPEC steps) - PASSES on ScriptedFakeAI, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-192-e2e`. Not merged. No live model calls.

## What works
`app/tests/e2e/tender_flow.cjs` passes all 7 steps in chromium: sign up/in, create pack + upload tender DOCX, extract + confirm checklist,
upload 2 evidence files, draft, claim check (verdict Supported shown), coverage + sign-off, export Word (download saved, zip valid, python-docx
reads it, header "Draft prepared with AI assistance; reviewed by Alex Reviewer ...", body has the answer text and [E-n]).
- `app/tests/e2e/e2e_app.py`: ASGI app = normal `create_app(ai=ScriptedFakeAI())`. Needed because `AI_PROVIDER=fake` builds the plain `FakeAI`,
  which returns prose and makes every tender task fail `ai_invalid_output`. Lives under tests/, no production route or hook added.
- `app/scripts/e2e.sh`: starts that app with `AI_WORKER_THREADS=2`, writes fixtures (`tests/e2e/make_fixtures.py`), runs tender_flow first, then core_flow.
- Fixtures are shaped for ScriptedFakeAI's heuristics (one passage per evidence file, no full stop, no shared words between topics).

## Fixed (run 6986)
- `app/tests/e2e/core_flow.cjs` waited for "Free trial:", which never shows with billing off. It now waits for the Tender packs heading and
  asserts the trial banner is absent. `scripts/e2e.sh` exits 0: tender flow 7/7 and core flow both PASS. Backend 1192 passed, vitest 232, tsc clean.

## Run it
`cd app && PYTHON=python3.13 NODE_PATH=/opt/node-tools/node_modules bash scripts/e2e.sh` (needs Postgres role studio/studio; creates db starter_e2e;
ports 8000 and 4173 free; uses the pre-installed playwright via NODE_PATH, no `playwright install`).

# STATUS (T-192, slice S8 part 1: Word export, reopen) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-192` (off main). Not merged. No live model calls.

## Done
- `app/tender/export.py`: rows loaded once (`load_rows`), plain gate values built from those same objects, `gate.export_allowed` run, then the
  docx rendered from the same objects (header "Draft produced with AI assistance; reviewed and signed off by <name> on <date>", footer =
  responsibility statement, one section per confirmed question with limit/word count and inline [E-n], appendix of each cited E-n with document,
  page and passage). XML-bad chars stripped, no fields/links, deterministic bytes (fixed core props and zip timestamps), safe filename.
- `GET /api/packs/{id}/export` (DESIGN's `export.docx` path was not used): tenant scoped (404), pack row FOR SHARE, 409 `export_blocked` with
  reasons unless pack is signed/exported, a non-voided sign-off exists, the gate passes on current rows and the digest matches. Stores an
  `exports` row (sign-off id, docx sha256, user). Pack status is left as `signed` (not moved to `exported`).
- `POST /api/packs/{id}/reopen`: pack row FOR UPDATE, 409 `not_signed` unless signed/exported, voids the sign-off, pack back to `ready`.
  DECISION: migration 0019 adds `signoffs.voided_at`; the row is kept for audit and the exports FK. Gate, coverage and export read the latest NON-voided sign-off.
- T-199: sign-off already takes the pack row FOR UPDATE; new test holds the lock and shows the sign-off waits.
- Frontend coverage page: when signed, "Export Word document" (blob download via `apiDownload` in api.ts) and "Reopen for edits" (window.confirm). 3 vitest tests.
- Tests: `tests/test_tender_export.py` (11): docx text vs DB, markers, appendix, header/footer, exports row, determinism, refused without sign-off,
  after evidence soft delete, after tampered answers, after reopen; reopen then edit then sign again then export; cross-tenant 404; 401; lock.

## Left
- Playwright e2e of the 7 SPEC steps on ScriptedFakeAI (not started).
- `claimcheck.export_check` is covered because the route runs the same `gate.export_allowed` on its own single read (does not call `export_check`, to keep one read).
- Reopen does not clear claim checks; the pack returns to `ready` and the sign-off re-runs the gate.

## Verify
Backend (python3.13, deps from requirements-dev.txt): `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python3.13 -m pytest -q -o addopts=""`
-> 1191 passed, 1 skipped. Frontend: `npx vitest run` 232 passed, `npx tsc -b`, `npm run build` clean.

# STATUS (T-191, slice S7: review screens, coverage and sign-off) - MERGED to main after reviewer CHANGES then PASS (reviews/T-191-review.md)

Branch `p/sme-council-tender-drafting/T-191` (off main at 39daebf). Not merged. No migrations. No live model calls (ScriptedFakeAI / Judge fakes).

## Done
- Frontend `app/frontend/src/pages/tender.tsx`: `/packs` (list + create + optional upload), `/pack?id=` (documents, upload, extract / draft / check
  buttons, question list), `/checklist?id=` (confirm, edit, remove, add, amber flags and unverified quotes), `/evidence` (upload with category, list,
  soft delete with confirm), `/draft?id=<requirement>` (answer with [E-n] chips and non-supported spans marked, the cited passages side by side,
  claims table with unsupported/contradicted red and unchecked amber, edit, redraft, re-check), `/coverage?id=` (coverage table, checklist-not-compliance
  banner, gate blockers, responsibility statement, name + tick sign-off). `"/"` stays the dashboard with links. No price text anywhere on these pages.
- Polling (`usePoll`, `usePackStatus`): a timeout chain (one request in flight), 3 s pause, doubling to 15 s after a failure, hard stop at 200 ticks,
  active only while the pack is `extracting`/`checking` or a task is queued/running; stops on terminal states and on unmount.
- `api()` takes `form` (multipart, no JSON Content-Type). `CLIENT_ROUTES` + `App.tsx` mirror: /packs /pack /checklist /evidence /draft /coverage.
- Backend (`routes/tender.py`): `GET /packs/{id}`, `GET /evidence/passages?ids=` (tenant scoped, removed text hidden), `GET /packs/{id}/coverage`,
  `POST /packs/{id}/signoff` (pack row FOR UPDATE; refuses without the tick and the current statement version, 409 unless `ready`; re-runs
  `gate.export_allowed` on the current rows with the sign-off it would create, so a stale `ready` flag is not trusted; stores name, user id,
  digest; pack becomes `signed`). `GET /requirements/{id}/draft` now also returns `requirement`. `gate.STATEMENT_TEXT` fixed in code.
- T-201: item 8 (`queue_check` and sign-off take the pack row FOR UPDATE), item 5 (`pack_checked` also runs the gate and refuses `ready` on
  evidence_removed / claims_blocked / over_limit / not_checked / missing_draft). Items 7, the purge horizon and the name-check residual are NOT done.

## Left
- S8: Word export button and e2e (the coverage page has no export button yet); sign-off voided by an edit (edits are blocked after sign-off for now).
- Review fix: edit_draft, edit_requirement and add_requirement now take the pack row FOR UPDATE (re-read) before the status check, so an edit cannot
  commit after a sign-off (FOR UPDATE not SHARE: these routes then update the row, two sharers would deadlock). Polling stops on 4xx. Tested.
- No Playwright run in this slice.

## Verify
`cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python -m pytest -q -o addopts=""`
(new: `tests/test_tender_review.py`, deep links in `tests/test_spa.py`); `cd app/frontend && npx vitest run && npx tsc -b && npm run build`.
# STATUS (T-203, A4 hardening + T-202 should-fix S1-S4) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-203`. Only `eval/`, `EVAL.md`, `tests/test_tender_eval.py`. No `app/tender/` edits, no live calls.

## Done
- A4 gap exemption stricter (can only lower A4): `CLAIM_WORDS` (free, compliant, accredited, certified, ...) and hyphenated compounds
  ("incident-free") make a sole word a claim; letter+digit codes (S1); `cannot` and `n't` negations. Pre-registered in the EVAL.md A4 row and Amendments.
- S1: `sample.gap_exempt_rows` + `sample_claims/write_sheet(gap_exempt=...)` put exempt gap sentences in the A5 population. Not yet wired
  into a driver (there is none for A5 sheets yet); call it with the E2 exports.
- S2: test renamed `test_e4_uses_a_passed_claimcheck`; `_check` raises `PhaseNotReady` if `ctx.claimcheck` is None.
- S3: `Context.__post_init__` rebuilds a default claimcheck (flag `is_default_claimcheck`) so `dataclasses.replace` follows the new provider.
- S4: full stop was already fixed in 3a0e7ec.
- Mutation-style tests: removing CLAIM_WORDS, `_NEG_RAW` or `_HYPHEN` fails a test. Letter+digit codes are triple-covered, pinned by parametrized cases only.

## Verify
`cd app/backend && TEST_DATABASE_URL=... python3.13 -m pytest -q -o addopts="" tests/test_tender_eval.py`

# STATUS (T-202, T-193 follow-ups) - code done, awaiting reviewer

Branch `p/sme-council-tender-drafting/T-202`. Only `eval/`, `EVAL.md`, tests. No `app/tender/` edits, no live calls.

## Done
- Real claim check wired: `Context.claimcheck=None` now defaults to `eval.run.default_claimcheck(ctx)` (`app.tender.claimcheck.check_draft`, the cited
  live passages from the DB, `LedgerBudget` with `CHECK_CAP`, claims returned as dicts). E4 fixtures may carry `retrieved_ids`. Dry runs use the
  ScriptedFakeAI `ClaimcheckOutput` heuristic. `config` prints the claimcheck prompt SHA-256. `eval/ledger.py` still imports nothing from `app`.
- R1: A4 `split_claims` / `carries_other_content`: a gap sentence stays exempt only if no digit and at most 3 non-connective words remain after
  stripping the marker. A4 reports `gap_exempt`, `gap_exempt_share`, `gap_exempt_sentences`. Rule in EVAL.md (A4 row).
- R2: T2, T3, R2 return `reseed_required` and print to stderr. AFTER ANY T2, T3 OR R2 RUN, RE-RUN `python -m eval.seed` BEFORE A DEMO (the clear wipes the recorded demo cache).
- R3: `Ledger.rows()` reads under `LOCK_SH`. R4: only `TaskFailed` is recorded as an item failure; other `AppError` is fatal for the phase.
- Should-fix 11: `REF_SIM_MIN = 0.5` on ref matches, in EVAL.md. One fixture item changed ("Safeguarding" -> "Provide your safeguarding arrangements").

## Left
- Inputs still absent (keys, trap sets, fixtures, packs); live provider path (L1); `--live` still refused.

## Verify
`cd app/backend && TEST_DATABASE_URL=... python3.13 -m pytest -q -o addopts="" tests/test_tender_eval.py`; `python -m eval.run config`.

# STATUS (T-193, slice S9: eval harness and demo seed) - reviewer CHANGES addressed, awaiting re-review

Branch `p/sme-council-tender-drafting/T-193`. Not merged. No migrations, no edits under `app/tender/`. No live model calls: the only
provider the harness builds is `ScriptedFakeAI`, and `--live` is refused (exit 3).

## Done (under `products/sme-council-tender-drafting/eval/`, plus `EVAL.md`)
- Original slice: `budget.json` (Q-19 A), `ledger.py`, `score.py`, `sample.py`, `seed.py`, `run.py`, `EVAL.md` template, tests.
- Review fixes M1-M7: preflight covers only the unfinished scored phases (M1); results committed, only `results/dry/` ignored, live phase
  with ledger rows and no results file refused (M2); A4 uses the app's `split_sentences`, gap-only sentences excluded, defined in EVAL.md (M3);
  A7 uses the app's `count_words` (M4); A6a word-token overlap rule pre-registered, with mutants (M5); durable `hold` rows under
  `fcntl.flock`, unsettled holds counted at worst (M6); E2/E3/E4/T3 raise `PhaseNotReady` before the first item without a claimcheck (M7).
- Should-fix 1-10, 12, 13: claimcheck cap from `app.tender.draft.CHECK_CAP` (the T-190 claimcheck spec uses the same constant); budget pinned
  in code and prices/caps checked finite and above 0; `ceil` on the worst-case charge; fake rows dropped only on dry ledgers; failed items
  recorded with their error code, infrastructure errors stop the phase; provider headroom asserted; `drafting_heldout` in manifest;
  `ai_cache` cleared before every item of T2, T3, R2 with a cacheable provider; seed refuses empty/escaping manifests, checks login, skips
  existing packs; A3 ref matching skips question items; A6a false-flag rate reported; unreadable test split.
- Security: path containment in `seed.py`; `run.py` refuses a non-local `DATABASE_URL` unless `--allow-remote-db`.

## Left
- Should-fix 11 (minimum text similarity on ref-only A1 matches): skipped, optional; ref-first matching is pre-registered in EVAL.md.
- Claim check: `run.py` takes a `claimcheck(budget, text, hits)` callable; wire T-190's `app/tender/claimcheck` when it merges.
- Inputs not yet present (qa, D3 and Q-20): `eval/keys/<pack>.json`, `trap_set.json`, `dev_trap_set.json`, `fixture_drafts.json`,
  `demo-data/packs/` + `manifest.json` {"demo", "heldout", "drafting_heldout"}.
- A scorer wrapper that prints the bar table; the live provider path (L1); R1/R2/T2 drafting steps (plans cover extraction only).

## Verify
`cd app/backend && TEST_DATABASE_URL=... python -m pytest -q -o addopts="" tests/test_tender_eval.py`; `python -m eval.run config` from the product dir.

# STATUS (T-190, slice S6: claim check and export gate) - code done, awaiting reviewer PASS

Branch `p/sme-council-tender-drafting/T-190`. Not merged. Migration 0018 (drafts.check_sha256 and checked_at, source_documents.deleted_at,
and the (tenant, sha256) uniqueness becomes a partial unique index on live documents). alembic upgrade, check, downgrade -1, upgrade,
check clean. No live model calls (ScriptedFakeAI / Judge fakes only).

## Done
- `app/tender/claimcheck.py`: `ClaimcheckOutput`, `CLAIMCHECK_SPEC` (medium effort, 6000 cap; the draft and the cited passages only, each in a
  DATA block, the same `check_payload` for the app and the harness), `apply_rules` (pure): span not in the draft is discarded; `supported`
  needs a quote that is a normalised substring of a cited passage; every number, GBP/% figure and accreditation code of the span must be in
  the quote; a citation outside the retrieved set, a removed passage, or no citation at all gives `unsupported`; the unchecked-sentence detector
  (a digit, GBP, %, year, accreditation code or a run of 2+ capitalised words not under any claim span, per trigger, so a tiny span cannot cover a
  long sentence) adds `unchecked` claims. `claimcheck_handler` (runner kind `claimcheck`), `store_check` (claims replaced, draft.check_sha256 =
  text_sha256, draft status `checked_ok` or `blocked`), failure hook, a gap-only draft is checked with no model call.
- `app/tender/gate.py`: pure `export_allowed(pack, requirements, drafts, claims, signoff, live_evidence_ids, statement_version) -> (bool, reasons)`
  over plain dataclasses, plus `drafts_digest` (confirmed requirements with kind and word limit, and each latest draft's text hash and version).
  Reasons are `code: message` (`not_confirmed`, `no_questions`, `missing_draft`, `not_checked`, `claims_blocked`, `evidence_removed`, `over_limit`,
  `no_signoff`, `statement_changed`, `digest_mismatch`). The text hash is recomputed, the limit is the current requirement's, markers in the text
  count as citations as well as claim ids. `claimcheck.load_gate_inputs/export_check` build the inputs from rows.
- Routes: `POST /packs/{id}/check` (202, idempotent, 409 `nothing_to_check`; pack `checking`), `GET /packs/{id}/export-check`,
  `GET /requirements/{id}/claims`. The pack ends the check as `ready` (every question checked clean) or back to `drafting`.
- Evidence delete is a soft delete (T-186 F10): `source_documents.deleted_at` and `evidence_items.deleted_at`, passage text kept; hidden from the
  list, search and the check; the gate treats it as deleted; packs whose drafts cite it go `ready` -> `drafting`; the same file can be uploaded again.
- T-199: edits reset a ready pack (`reopen_pack`: draft edit, AI redraft saved, requirement add or patch, evidence delete). Sizing test
  (`test_upload_extract_draft_and_check_fit_the_30k_trial_day`): reservations extract 18,046 / draft 11,344 / check 13,758 (Azure headroom 1,500);
  settled 4,137 / 2,061 / 2,265. One question end to end settles at about 8.5k; the largest pack that fits one trial day (every step
  settled + next reservation <= 30k, all drafts then all checks) was **3 questions** at 5 passages and is **2 questions** since T-216 slice 3 (APP_PASSAGES 8). A longer tender needs a paid plan or a second day.
- T-200: extract pack lock is now the first statement of the write transaction (concurrency test); the F5 limit window starts at the question's heading
  (the line above the quote, or the one-line block above it, or the numbered line), never at the previous question.
- Tests: `test_tender_gate.py` (7, incl. a 600-example Hypothesis property against an oracle), `test_tender_claimcheck.py` (27), extract +4,
  one ingest test updated for soft delete.

## Design deviations / notes
- `hypothesis` is a new test dependency (not yet in pyproject dev extras or requirements-dev.txt; the Lead should add and re-pin it).
- Passage text for the check is cut at `APP_PASSAGE_CHARS` (1000), like the draft's input, so a quote beyond that is unsupported (safe direction).
- Number words ("forty") are not figures; a draft that says 40 against "forty" is downgraded (false block, safe direction).
- No sign-off route yet (S7); `Signoff` rows are read by the gate when they exist. The statement text is S7's; only `STATEMENT_VERSION = "v1"` is here.
- A removed requirement stays in the digest history only through its absence (the digest covers confirmed rows).

## Left
- S7 sign-off and S8 export route must call `claimcheck.export_check` / `gate.export_allowed` again server-side. No frontend.

# STATUS (T-198, S4 review leftovers)

**Done**
- Runner `FAILURE_HOOKS` (kind -> hook), run when a task is failed as `attempts_exhausted`. Extract: pack back to `review`/`uploaded`. Draft: a pack stuck in `checking` goes back to `drafting`. A crashing hook is logged, never breaks the runner.
- F7: migration 0017 adds UNIQUE (tenant_id, pack_id, seq) (renumbers existing duplicates first); `add_requirement` and the extract write both lock the pack row, so max+1 cannot race.
- F10: out-of-range or negative `source_page` is clamped to the document and flagged `page_out_of_range`.
- F5: limit check finds the quote on the raw text (whitespace tolerant), searches from the quote forward to the next numbered question, no page-wide fallback once the quote is located; `stated_page_limit` adds "N sides of A4"/"N pages".
- Duplicate `text` import removed from `tender_models.py`.
- F9 decision: keep ONE extract task per pack for the demo (per-tenant cache makes a retry cheap; per-chunk tasks only buy a progress bar). Revisit if `/status` needs chunk progress.

**Left**
- Per-chunk tasks (F9) and chunk progress in `/status`.
- Migration 0017 duplicate-renumber SQL was not exercised on a table that actually holds duplicates.

**Verify**
- `pytest tests/test_tender_extract.py` (27 tests); alembic upgrade, check, downgrade -1, upgrade, check was clean.

# STATUS (T-189, slice S5: drafting) - code done, awaiting reviewer PASS

Branch `p/sme-council-tender-drafting/T-189`. Not merged. Migration 0016 (drafts.outside_ids int[], drafts.flags text[]); alembic
upgrade, check, downgrade -1, upgrade, check clean. No live model calls (ScriptedFakeAI / fakes only).

## Done
- `app/tender/draft.py`: `DraftOutput`, `DRAFT_SPEC` (low effort, 4000 cap), `draft_answer()` (pure of DB sessions; the harness can
  call it with wider `Limits`), `draft_handler` registered in `runner.HANDLERS["draft"]`, `save_version`, `fit_to_limit`.
  Empty retrieval (or below `RETRIEVAL_FLOOR`) -> gap marker draft, flag `no_evidence`, model never called, no budget hold.
  Citations: `[E-n]` in the text split into `cited_ids` (in the retrieved set) and `outside_ids` (flag `citation_outside_set`, marker
  kept in the text for S6 to mark unsupported). Over the word limit: one "shorten" retry (flag `shortened`), then trailing sentences
  dropped (flag `trimmed`); a refused retry falls through to the drop. Word count excludes `[E-n]`, includes gap markers.
- Routes (routes/tender.py): `POST /packs/{id}/draft` (202, idempotent, 409 until confirmed / when nothing is left to draft),
  `POST /requirements/{id}/redraft` (202, 5 AI drafts per requirement per 24 h -> 429 `redraft_limit`), `PUT /requirements/{id}/draft`
  (user edit = new version, author=user, optional `base_version` -> 409 `stale_version`), `GET /requirements/{id}/draft[?version=]`,
  `GET /requirements/{id}/evidence`. Cross-tenant ids are 404. Signed or exported packs are 409.
- App-path sizing (R3): passages capped at 5 x 1000 chars, question 1500 chars. `draft_reservation` + `check_reservation` for a typical
  pair is under 30k (test); the largest draft alone reserves under 21.5k.
- Tests: `tests/test_tender_draft.py` (16).

## Design decisions
- One task per pack drafts every confirmed `question` without a draft; each draft commits as made, so a daily-cap refusal part-way keeps
  the finished ones and a re-run continues (cache makes repeats free).
- Draft status stays `drafted` on edit; the check (S6) sets `checked_ok` / `blocked`. Edits to a `ready` pack do not yet reset it (S6/S8).
- The claimcheck sizing constants (`CHECK_CAP`, `CHECK_SYSTEM_BYTES`) live in draft.py until S6 defines the real spec.

## Left
- Claim check, pack status `checking`/`ready` transitions and sign-off voiding on edit (S6, S8). No frontend. `RETRIEVAL_FLOOR` is 0 until L1 tuning.
- Redraft limit counts drafts, so a pack-wide draft also uses one of a requirement's 5.

## Verify
`cd app/backend && TEST_DATABASE_URL=... python -m pytest -q -o addopts="" tests/test_tender_draft.py` then the full suite.
Full suite NOT completed in the T-189 session (time limit; it ran about 10 tests a minute here): first 30% had no failure; S5 (16) and
S4 extract (18) files green. Reviewer must run the full suite (expect 947 + 16).

## Review fixes (T-189, after reviewer CHANGES)
- F1: the shorten retry now uses `SHORTEN_SPEC` (instruction in the system prompt); only `word_limit` and `previous_answer` are data. Test added.
- F2: `/evidence` and the draft handler both call `search_evidence(limit=APP_PASSAGES)`, so the user sees exactly what drafting used. Test added. DESIGN line (8 passages) and DECISIONS.md still to update by the Lead.
- F3: retry re-sends no passages and caps output at 1,500 tokens (reservation about 6.2k vs 14.9k). Sizing test checks draft + retry + re-check against 30k with settled use.
- F4: the save session reads the pack `FOR SHARE` and stops (no version) unless the pack is in `DRAFT_PACK_STATES`. Test added.
- Nits 5-10 not done. Full suite: 967 passed, 1 skipped.

# STATUS (T-188, slice S4: extraction and checklist API) - code done, awaiting reviewer PASS

Branch `p/sme-council-tender-drafting/T-188`. Not merged. Migration 0015 (requirements.model_json JSONB, flags text[]); alembic
upgrade, check, downgrade -1, upgrade, check clean. No live model calls.

## Done
- `app/tender/extract.py`: `ExtractItem` / `ExtractOutput`, `EXTRACT_SPEC` (low effort, 6000 cap), `make_chunks` (5 pages, 1 overlap),
  quote-on-page check (normalised substring, amber = `quote_verified=false`), word-limit regex cross-check (flag `limit_mismatch`),
  `merge_items` (same ref, or trigram similarity >= 0.9 on the same or adjacent page), `extract_handler(sessions, task, heartbeat,
  provider)` registered in `runner.HANDLERS["extract"]`. One task per pack runs all chunks through `run_task` with `AppBudget`.
  Re-running replaces only the model-origin, still-proposed rows.
- Routes (routes/tender.py): `POST /packs/{id}/extract` (202, idempotent), `GET /packs/{id}/status`, `GET /packs/{id}/requirements`,
  `POST /packs/{id}/requirements` (origin=user), `PATCH /requirements/{id}` (keeps `model_json`, sets `edited_by`, origin stays model),
  `POST /packs/{id}/confirm`. Cross-tenant ids are 404. Signed or exported packs are 409.
- App-path cost (R3): no special code; a real chunk reserves more than the trial daily cap, so `AppBudget.hold` refuses before the
  provider is called, and the task ends `failed` with `ai_daily_cap_reached`. Tested with an azure-named provider and large pages.
- Tests: `tests/test_tender_extract.py` (10). Full backend: 947 passed, 1 skipped (18 extract tests).

## Review fixes (reviewer CHANGES, 1-4, 6, 8)
A failed or refused extraction resets the pack (`review` if it has live items, else `uploaded`); confirm now also accepts `uploaded`
(hand-written list). A re-run deletes only origin=model, proposed, unedited rows and dedupes new items against every surviving row
(edited, confirmed, removed, user). `POST /extract` is 409 unless the pack is uploaded, extracting or review. Same-ref merge needs a
non-blank ref on the same or an adjacent page. ORM `flags` has `server_default '{}'`.
Reviewer items left: 5 limit cross-check can flag fine items; 7 `seq` max+1 without a lock or unique constraint; 9 one task per pack;
10 `source_page` out of range is stored as is. A worker killed without a clean failure (attempts_exhausted) still leaves `extracting`.

## Left
- Deployment must set `AI_WORKER_THREADS=2` for the runner to start (default 0); without it extraction tasks stay queued.
- Extraction is one task per pack, not one per chunk (DESIGN 4.6 fan-out): a crash retries the whole pack once. Per-chunk tasks
  would also make progress visible in `/status`.
- Requirements are not yet checked against deleted documents beyond the existing FK; `ensure_requirement_document` is not used by
  the model rows (they come from the pack's own documents).
- No frontend. No e2e. Merge across multiple tender documents only dedupes inside one document.

## Verify
`cd app/backend && TEST_DATABASE_URL=... python -m pytest -q -o addopts="" tests/test_tender_extract.py` then the full suite.

# STATUS (T-187, slice S3: AI layer and job runner) - code done, awaiting reviewer PASS

Branch `p/sme-council-tender-drafting/T-187`. Not merged. No migration. No live model calls.

## Done
- `ai.py`: `complete(..., *, json_schema=None, effort=None)` on the protocol, FakeAI and AzureOpenAI (Responses: `text.format`
  strict json_schema; chat: `response_format`; per-call `effort` validated against REASONING_EFFORTS, None keeps the instance value);
  `AIUnavailable.reason` / `.truncated`; `build_provider(settings, timeout=, deadline=)` and `build_worker_provider(settings)`
  (settings `worker_ai_timeout_seconds` / `worker_ai_deadline_seconds`, default 180, max 600; request path keeps 20 / 25).
- `app/tender/llm.py`: `run_task(spec, payload, tenant_id, budget, *, provider, sessions, allow_double_cap, before_call)`; key =
  sha256 of the canonical request computed before the nonce (R1); per-tenant `ai_cache`; `AppBudget` (reserve/settle; the harness's
  `LedgerBudget` is S9); one repair retry on invalid JSON; truncation = `TaskFailed("ai_truncated")` in the app, one retry at 2x cap
  only with `allow_double_cap=True` (harness); `strict_schema()` makes a Pydantic schema Azure-strict.
- `app/tender/scripted_ai.py`: `ScriptedFakeAI` recorded (`fixtures/recorded/<task>/<key>.json`, `{"output": {...}}`) and heuristic
  (by schema title ExtractOutput / DraftOutput / ClaimcheckOutput; other schemas get a schema-valid skeleton). Refuses an
  `eval` directory. Its answers are not written to `ai_cache` (`cacheable = False`).
- `app/tender/runner.py`: `claim_next` (FOR UPDATE SKIP LOCKED, queued or expired lease), `extend_lease` (handlers call
  `heartbeat()`), `run_one`, `Runner` threads; max 2 attempts then `attempts_exhausted`. `HANDLERS` registry is empty: S4 to S6 register.
- `ai_access(sub, settings)` in billing.py; the test vehicle uses it. 90-day `ai_cache` purge in maintenance.py; DATA.md row updated.
- Tests: `tests/test_tender_ai.py` (23). Full backend: 928 passed, 1 skipped (after review fixes; 898 + 30).

## Design decisions
- ScriptedFakeAI recordings are looked up by `run_task` through `provider.recorded_answer(task, key)` because `complete()` only sees
  nonce-wrapped text. Recorded answers cost 0 and hold no budget.
- Runner threads default OFF (`AI_WORKER_THREADS=0`); set 2 in the deployment once S4 registers the extract handler. Lease
  `AI_TASK_LEASE_SECONDS` 600.
- Handlers must build their provider with `build_worker_provider(settings)`.

## Review fixes (reviewer CHANGES at 2c107cc)
C1 runner fenced on (attempts, status=running); `extend_lease` raises `LeaseLost`, `_finish` drops a stale result; C2 `before_call` runs
before `budget.hold`; injection rule is in the cache key; repair text echoes only `[A-Za-z0-9_]` locations; `Runner` builds the worker
provider and passes it as the 4th handler argument (handler signature is now `(sessions, task, heartbeat, provider)`); corrupt fixture
-> `TaskFailed("ai_invalid_output")`.
Reviewer suggestions left: 1 real SKIP LOCKED test with a held row lock; 2 failed tasks record 0 tokens on `ai_tasks`;
5 `reserve()` in-flight window is 2 min but worker calls may take 180 s (note for S4).

## Left
- No HTTP route enqueues tasks yet (S4). Billing routes still call `has_access` directly (they only act on paid subscriptions).

# T-186 review fixes (reviewer CHANGES at 1cceaba)

Tests after fixes: backend 898 passed, 1 skipped.
Fixed: F1 process-wide `BoundedSemaphore` (`parse_workers`, default 1, max 2) around the worker, non-blocking, 503 `busy`; the read
transaction is rolled back before parsing (no connection idle in transaction); F2 every zip entry is scanned for DOCTYPE/ENTITY
in UTF-8, UTF-16 and UTF-32 (any case, any name); F3 macro refusal also by `[Content_Types].xml` (macroEnabled, vbaProject); F4 caps
(pack size, pages per day, duplicate sha) are rechecked after a per-tenant advisory lock; F5 RLIMIT_FSIZE, NPROC, NOFILE; F11 bidi and
zero-width characters stripped from filenames.
Left: F6 (image-only page rule is DESIGN 4.1; Lead decision), F7 candidate cap 100 (tuning slice), F8 (harmless), F9 DESIGN section 5
delete path wording and member-may-delete decision (Lead), F10 soft vs hard evidence delete (decide before S6). Deleting a document still
refunds its pages for the day (rolling window counts live rows only).

# STATUS (T-186, slice S2: ingest and retrieval) - code done, awaiting reviewer PASS

Branch `p/sme-council-tender-drafting/T-186`. Not merged.

## Done
- Tests: backend 892 passed, 1 skipped (857 before + 35 in test_tender_ingest.py); alembic up, check, down -1, up, check clean (no new migration).
- Per-route 15 MB limit: `BodyLimit` takes a path table (`UPLOAD_PATHS` in main.py); other routes keep 1 MB. Settings `upload_*`.
- `app/tender/ingest.py`: magic-byte sniffing (PDF, ZIP/DOCX, OLE = encrypted, evidence-only strict UTF-8 text), fixed refusal codes
  with 415/422 messages, worker runner (`python -I parse_worker.py`, empty env, 45 s wall, temp file removed).
- `app/tender/parse_worker.py`: standalone (stdlib, pypdf, python-docx only); RLIMIT_AS 512 MiB / CPU 30 s set before the parsers load;
  refusals: encrypted, macro (.docm), zip bomb (entries, 50 MB total, ratio 100), XML DOCTYPE/ENTITY (XXE), too many pages (60),
  image-only (tender: any page under 30 chars; any file under 30 chars total). DOCX pages: `docx_break` or `docx_block`; text: `text_block`.
- `app/tender/chunking.py` (120 to 400 words, headings, pages), `app/tender/evidence.py` (E-n counter under an advisory lock, never
  reused; FTS OR query; must-have token boost; top 8, at most 3 per document; tenant_id in SQL).
- Routes `app/routes/tender.py`: packs create/list/delete, pack documents upload/list, evidence upload/list, `DELETE /api/documents/{id}`,
  `GET /api/evidence/search`. Upload caps: 10/hour and 300 pages/day per tenant, 40 MB per pack, duplicate sha256 is 409.
- T-197 leftovers: delete routes map fk_requirements_document to 409 `document_in_use`; `ensure_requirement_document` (422
  `document_not_in_pack`, for the S4 requirement write path); DATA.md `created_by`; migration 0014 and model comment wording.
- requirements.txt / requirements-dev.txt regenerated with `uv pip compile --generate-hashes` (adds pypdf, python-docx, python-multipart,
  lxml; dev adds reportlab for PDF fixtures).

## Left (next slices)
- Rejected files are not stored (no `status=rejected` rows); S7 UI should show the refusal message from the 4xx.
- No retrieval floor yet (`min_score` param exists, default 0), to be tuned with the demo packs (DESIGN 4.2).
- `ai_cache` purge still not coded. Frontend untouched. Docker image and e2e not run here.

## Verify
`cd app/backend && TEST_DATABASE_URL=... python -m pytest -q -o addopts=""` (Postgres 16). New tests: `tests/test_tender_ingest.py`.

# STATUS (T-197, review fixes for T-185): all items done, tests green

F1 DATA.md rows, F3 isolated FK tests, S4 cross-tenant sha256, F2 migration 0014 (FK NO ACTION + index; not RESTRICT,
which can fail pack/tenant cascades on ordering), S6/S7/S9 billing-off trial and legal copy and cap test, S10 docstring.
Backend 857 passed 1 skipped; alembic up/check/down -1/up/check clean; frontend tsc clean, vitest 203 passed.
The ai_cache 90-day purge step is documented but not yet coded (lands with the slice that writes the cache).

# NEXT (T-185, slice S1) - checkpoint

Branch `p/sme-council-tender-drafting/T-185`. Not merged; reviewer PASS needed.

## Done
- Starter copied to `app/` (backend, frontend, infra, scripts, tests; no starter ADR/reviews).
- `backend/app/tender_models.py`: the 12 DESIGN section 3 tables (tender_packs, source_documents, document_pages,
  requirements, evidence_counters, evidence_items with generated `tsv` + GIN, drafts, claims, signoffs, exports,
  ai_tasks, ai_cache). Child tables use composite FKs `(tenant_id, parent_id) -> parent(tenant_id, id)`; parents have
  `UNIQUE (tenant_id, id)`. Registered from the end of `models.py`.
- Migration `0012_tender_tables` (autogenerated, up/down tested, `alembic check` clean).
- `backend/app/scoped.py`: `scoped(model, tenant_id)` and `get_scoped(...)` (404 for other-tenant and missing alike), usable by workers.
- R7: `/api/account/export` now returns the tender tables (`app/tender_export.py`; ai_tasks and ai_cache left out, tsv skipped); `notes` key removed from the account export.
- `app_name` default is `tender`.
- Tests `tests/test_tender_model.py` (25): cross-tenant 404 for all 10 row objects, composite FK refuses a cross-tenant or missing parent (10 cases), same-tenant child accepted, duplicate sha256 per tenant, tsv generated, tenant delete cascades, export covers new tables with only own rows.

## S1 finished (T-185)
- Note removed: model, `routes/notes.py`, SPA dashboard (now a "Tender packs" placeholder), `NoteBody` (renamed `FreeText`,
  still used by the test vehicle and later tender text fields), `notes_written` in `/me/export`, migration `0013`
  (drops `notes`; downgrade recreates it with its index). `alembic upgrade head && alembic check` clean; 0013 down/up and
  full downgrade to base tested.
- Test vehicle: `backend/tests/vehicle.py` is a tenant-owned item with CRUD and one AI action (`/api/vehicle`, summarize) that
  runs the same reserve/settle, plan cap, tenant scoping and `textsafe` path the Note route did. It is mounted only
  through `create_app(extra_routers=(vehicle.router,))` (the `app` fixture and the three AI-test app factories), its table
  `vehicle_items` is created and truncated by `tests/conftest.py`, and it is in no model or migration.
- Ported to the vehicle (guarantees kept, only names changed): test_ai, test_hardening (AI cap, in-flight, global/trial budget,
  prompt-injection wrapping, deleted-while-summarising, edited-while-summarising), test_tenancy, test_text_input,
  test_t87_leftovers, test_platform (CORS, tenant delete), test_team, test_verification, test_spa, test_billing,
  test_cookies_and_limits, test_async_hash_capacity.
- Deleted: frontend `dashboard.test.tsx` (9 tests; Note list paging/retry/summary UI only). In test_hardening the
  member export test now asserts `notes_written` is gone. No backend test was deleted.
- Prices off: setting `billing_enabled` (default False). Off: `/api/billing/*` is not mounted (404), `/api/config`
  reports `billing_enabled`, the SPA hides the Billing link, billing pages (Page not found), plan/price text and the
  "Choose a plan" link; the legal/help copy no longer mentions paid plans. The trial clock and AI caps still apply.
  Starter billing tests keep running with the flag on (`conftest.settings` sets `billing_enabled=True`; frontend billing
  tests call `setBillingEnabledForTest(true)`). Flag-off tests: `backend/tests/test_billing_flag.py` (8), App.test.tsx (5),
  api.test.ts (1).
- E2E `tests/e2e/core_flow.cjs` rewritten for the new flow (sign up, no prices/billing, sign out/in, delete). Playwright was NOT run.

## Left
1. Per-object HTTP routes (S2+); the 404 tests run on `get_scoped`.
2. Docs under app/ (README sizing text, SECURITY.md, infra/README.md) still use "note" as the example payload in prose.
3. `infra/test-deploy-workflow.sh` needs the starter's `_starter-deploy.yml`, which is not in the product copy (exit 2 here); the
   `_starter-ci.yml` bicep/docker/playwright jobs were not run (no az, docker or browsers here).

## Test results (final tree)
- Backend: `cd products/sme-council-tender-drafting/app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/starter_test python -m pytest -q` (Python 3.12 venv from requirements-dev.txt, local Postgres 16, per-run DB). Exit 0, 852 passed, 0 failed (counted from the progress dots; the starter's addopts hide the summary line).
- Migrations: `alembic upgrade head && alembic check` ("No new upgrade operations detected"); `downgrade 0012` then `upgrade head`; `downgrade base` then `upgrade head`: all OK.
- Frontend: `cd app/frontend && npm ci && npx tsc -b && npx vitest run` 202 passed (6 files); `npm run build` OK; `python3 scripts/check_built_html.py frontend/dist/index.html` OK.
- Infra: `bash infra/test-db-setup.sh` (REQUIRE_PG=1) 33 passed; `bash infra/test-deploy-role.sh` 67 passed. Not run: see Left item 3.

## Run
See `app/README.md`; backend needs `DATABASE_URL`, then `alembic upgrade head`.

# STATUS (T-190 review fixes)

Done: must-fix 1 (claim check: names must be in the quote, minimum quote size `quote_big_enough`), 2 (DATA.md says evidence deletes are soft),
should-fix 3 (own-sentence marker needed; repeated unmarked sentence flagged), 4 (gate pack state is an allow-list), 6 (0018 downgrade warning).

Board-worthy: **add a purge horizon for soft-deleted evidence documents and their passage text** (today they are kept until account deletion; DATA.md says so).

Left for S7/S8 (reviewer items): 5 (`pack_checked` ignores evidence liveness; a delete during `checking` is not reopened), 7 (extract heading heuristic
can give an imperative-question line the previous question's word window; known limitation), 8 (S7 sign-off and the check route should lock the pack row
`FOR UPDATE`). Also: `hypothesis` is now in the dev extras and requirements-dev.txt (the T-190 line above is out of date).

Threat note (S6): claims with no figure, code or name rest on the model's judgement plus the human sign-off; A6a measures how often the model gets them wrong.
