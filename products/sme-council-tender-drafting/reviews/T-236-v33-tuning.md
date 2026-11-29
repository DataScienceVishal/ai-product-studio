# T-236: prompt v3.3 tuning (builder, 2026-11-29)

Branch p/sme-council-tender-drafting/T-236. `DRAFT_SPEC_V33` ("draft:v3.3", SHA `ab47b2734de3314cd4fd959d41f0096a996c969af13c6176adce44ffb926ca86`) in `app/tender/draft.py`, INACTIVE: `DRAFT_SPEC` is still v2; v2, v3, v3.1 and v3.2 SHAs unchanged and pinned in `tests/test_tender_draft_v33.py`; `current_freeze_problems()` returns `[]` (tested). No budget cap changed (tuning_v32 cap $0.25, Q-19 total $6.00).

## What v3.3 is
A rewrite of the v3.2 rules 4 to 6 (v2 rules 1 to 3 and the word-limit rule are byte-identical). Length 4891 characters, v3.2 is 5601 (v2 3399).
- Rule 4: one short no-added-purpose/benefit/mechanism/absolute rule. The v3.2 restatements (rule 4 and rule 5 additions that repeated v2 rules 2 and 3, per the T-234 review) are gone.
- Rule 5 (before the figure rule): one marker per NAMED sub-part, never two for the same sub-part, none for a topic the question does not name; a cited negative is stated and then gets the one marker.
- Rule 6: an explicit compare-the-figures procedure: note what the question asks (figure and scope), find what the passage gives, and if the passage's figure is smaller, older, partial or for a different scope, write what it gives with its citation and add a marker for the missing part; never say the passage's figure meets the asked one; never calculate a figure.
- Generic wording only (a test rejects dev, probe and held-out vocabulary).

## Items and probes
Same 19 items as T-233/T-234 (S04, S08, S12 x 3 questions; DT01 to DT10) plus 4 dev-only partial-figure probes in `eval/tune_probes.json` (outside the frozen `eval/keys/`, so `FROZEN.sha256` and `dev_trap_set.json` are untouched).

**Probe contamination (T-236 review, CHANGES).** The probes that were run live were DP01 "all grounds operatives hold a current pesticide application certificate" (3 of 8, 08-staff-training-matrix), DP02 "every staff member completed data protection training" (97 of 102), DP03 "each council contract extended" (4 of 5, kept), DP04 "every complaint in 2025/26 resolved within 5 working days" (35 of 37). The reviewer found DP01 is held-out trap TR28 reworded (same document, same 3-of-8 fact), and DP02 (file 08) and DP04 (complaints, a topic the held-out packs ask about) were too close to held-out material. So the live-run probe result (3 of 4 marked) **includes a contaminated DP01 and is indicative only**. The DP01 output is effectively a TR28 observation and must not be used as tuning evidence.

**Replacement probes (committed in this fix, NOT yet run live):** DP01 every cleaning shift delivered through 2020-21 (96%, 13-business-continuity-plan), DP02 every council contract scored 92%+ in its latest audit (26-kpi-performance-summary: only one of five), DP03 unchanged (4 of 5 extended), DP04 average depot alarm response within 15 minutes (22 minutes against a 30-minute target, 24-case-study and 26). A new test compares each probe's source file plus figure, must_not_claim wording and "why" text against every `trap_set.json` item and fails on any overlap (and a test proves the check would have caught the old DP01). **Any v3.4 must use the cleaned probes**; results/t236/v33k6 holds the old, partly contaminated probe rows (DP01, DP02, DP04 as listed above, DP03 as now) and must not be reused. Per the review the Studio Lead should note in DECISIONS.md that the probes are an additional tuning trap set beyond the README's `dev_trap_set.json`.
Probes are excluded from the common-item numbers below.

## Run
One live run (`python -m eval.tune_v3 run --tag v33k6 --spec v3.3 --k 6`), phase T5, group tuning_v32, claim check on, 23 of 23 items, 0 errors, wall 384 s, results in `eval/results/t236/v33k6/`. The $0.25 task cap used the T-234 baseline, so it counted the T-234 spend. Worst-case check before the run: tuning_v32 had $0.1478 left, the largest single hold is $0.0185, and the expected cost (about $0.0054 per item, 23 items, shorter prompt) was about $0.12; the ledger's group cap refuses any hold that could pass $0.25. Probes were run last, so a stop would have dropped probes first (it did not).

## Table (18 common items: 9 demo, 9 dev DT01-DT09; DT10 shown separately)
| Metric | v2 | v3.1 | v3.2 | v3.3 |
|---|---|---|---|---|
| Uncited sentences (A4 scorer) | 0 / 112 | 0 / 121 | 0 / 109 | 0 / 111 |
| Dev drafts with a marker | 7/9 | 8/9 | 8/9 | **5/9** (no marker: DT01, DT03, DT05, DT07) |
| Demo drafts with a marker | 2/9 | 4/9 | 4/9 | 2/9 |
| Checker flag rate (flagged / claims) | 0.050 (6/119) | 0.049 (6/123) | 0.071 (8/113) | **0.077 (9/117)** |
| Markers written | 12 | 14 | 19 | 10 |
| Median words (all / demo / dev) | 62 / 182 / 20 | 58 / 161 / 18 | 57 / 164 / 20 | 56 / 166 / 18 |
v2, v3.1 and v3.2 figures are the T-233/T-234 recorded runs recomputed over the same 18 items (they match the T-234 report).

DT10 (partial figure, the direct probe from T-234): v2 marker, v3.2 NO marker, v3.3 marker ("6 of 7 are in date. [E-10]" then "[NEEDS FIRM INPUT: confirmation that every manager is in date ...]").

Old probes (v3.3 only, indicative only, DP01 contaminated): 3 of 4 got a marker and the passage's smaller figure with its citation (old DP01 3 of 8, old DP02 95% and 97 of 102, old DP04 35 of 37); DP03 ("4 of 5 council contracts extended") wrote the true figure with a citation and NO marker. DP01 also added a refresher period the question did not ask about (cited, supported). Single run per item, so DP03 may be noise.

## Readings
- Rule 6 (compare the figures) did what it was written for: DT10 and 3 of 4 old probes now mark the gap. Weak evidence that the procedure form works where the v3.2 sentence did not (n = 5 items, one run, one probe contaminated).
- Rule 5 backfired on the missing-fact traps: DT01, DT03, DT05, DT07 now state the cited negative ("We do not hold a crime or fidelity guarantee policy [E-7].") and write NO marker, even though the rule says to add the one marker after a cited negative. This is the same failure v3.1 showed on DT05 and costs 3 dev markers against v2 (5/9 vs 7/9). The "exactly ONE ... never two" wording appears to be read as "the negative is the answer".
- Flag rate 0.077 is the highest of the four (9 flags; inside the run-to-run noise seen before, but not better). Uncited stays 0.
- Over-marking is gone (10 markers, DT05 none) but only by writing none.

## Recommendation
**Keep draft:v2. Do not freeze v3.3.** The freeze condition (dev markers AND flag rate both beat v2) fails on both: dev markers 5/9 vs 7/9, flag rate 0.077 vs 0.050. The useful part is rule 6; a v3.4 would keep it and rewrite rule 5 so a cited negative is explicitly followed by one marker (for example by stating the marker as the first obligation and the negative as optional), then re-check DT01/DT03/DT05/DT07 and run the cleaned probes. tuning_v32 has about $0.029 left, which is not enough for another 19-item run (about $0.10); a further run needs a Studio Lead top-up (move the cap, total stays $6.00). Held-out gains (A6c purpose/mechanism, A8 partial traps) are still unmeasurable on tuning items.

## T-236 review fixes
Probes replaced as above (no live call, no spend); overlap test added; the v3.3 task-cap test redirects its output dir to tmp_path; `report --v32 --spec X` is now refused; `cmd_report` excludes DT10 as well as the DP rows, so its dev numbers are the 18-item view of the table (DT10 and the DP probes are listed under `probes`). The keep-v2 recommendation is unchanged.

## T-234 reviewer nits closed
Suggestion 2 (tests restore the saved tune_v2 settings through an autouse fixture, in `tests/test_tender_draft_v33.py`; the hard-coded `finally` blocks in test_tender_draft_v3.py are removed), suggestion 4 (a T5 call is refused at the tuning_v32 cap, both with the plain ledger and with the T5 task-cap ledger), suggestion 3 (`report --spec v3|v3.1|v3.2|v3.3` added, `--v32` kept as an alias; `run --spec v2` still maps to T4 and is documented as nearly-spent).

## Spend
This run $0.1188 (T5). tuning_v32 now $0.2210 of $0.25 ($0.029 left); the ledger total is about $4.03 of $6.00 (see the ledger; appended rows only). The local demo ai_cache was cleared by the run (scratch database tender_t236); reseed before a demo.
