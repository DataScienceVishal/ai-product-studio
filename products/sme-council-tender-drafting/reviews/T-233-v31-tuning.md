# T-233 slice 2: prompt v3.1 tuning (builder, 2026-11-29)

Branch p/sme-council-tender-drafting/T-233-v31. `DRAFT_SPEC_V31` ("draft:v3.1") in `app/tender/draft.py`, INACTIVE: `DRAFT_SPEC` is still v2 (SHA c87c456a...3d1b), the v3 SHA is unchanged (201f14d3...51cc), `current_freeze_problems()` returns `[]` (tested). v3.1 SHA: `294d87b87969a02fbec8184f8ac9be1318071c81d2b66c88c00394ca775f50cf`.

v3.1 = v3 with two edits, rule 4 unchanged: (5) a passage saying the firm does not hold/do something still needs a [NEEDS FIRM INPUT: ...] marker for the specific item asked; (6) sub-parts are only those the question itself names, "describe your X service" is one sub-part, at most one marker per named sub-part, no marker for a service a passage says the firm does not provide. Examples stay generic; a test checks held-out (S01/S05/S09, TR) and dev-trap wording is absent. Reviewer nit S2 fixed: the unused `SOFT_STOP_USD` was removed from `eval/tune_v3.py`; `--spec` now accepts v3.1.

## Run
`python -m eval.tune_v3 run --tag v31k6 --spec v3.1 --k 6`, claim check on, group tuning_v3, results in `eval/results/t233/v31k6/`. Dry plan checked first (19 items, no S01/S05/S09/TR). **The live run stopped on the task cap after 18 of 19 items: DT10 was not run** ("T-229 task cap $0.45: $0.4335 used + worst case $0.0184; call refused" - the label is a known cosmetic, review S4). Partial result accepted, no retry, no cap raised. No error rows, no draft over its word limit.

## Comparison (same items; v3.1 has 18 drafts, dev 9 not 10)
| Run | uncited share | dev drafts with marker | checker flag rate (flagged/claims) | median words (all / demo / dev) |
|---|---|---|---|---|
| v2 k6 (slice 1 baseline) | 0.000 (0/89) | 8/10 (no marker: DT01, DT06) | 0.050 (6/121); dev 2/22 | 57 / 182 / 23 |
| v3 k6 run 1 | 0.000 (0/117) | 8/10 (DT06, DT07) | 0.134 (18/134); dev 12/31 | 85 / 205 / 28 |
| v3 k6 run 2 | 0.000 (0/119) | 5/10 (DT03, 04, 06, 07, 08) | 0.107 (14/131); dev 3/24 | 61 / 211 / 18.5 |
| **v3.1 k6** | 0.000 (0/92) | **8/9** (no marker: DT05; DT10 not run) | **0.049 (6/123)**; dev 1/14 | 58 / 161 / 18 |

Demo drafts with marker: v2 2, v3 2 and 3, v3.1 4 of 9.

## Over-marking (invented sub-part markers)
Gone in this run. DT04 has 1 marker (v3 run 1: 9) and DT05 has 0 (v3 run 2: 3). Dev flag rate 1/14 (one flag, DT02, also flagged under v2) against 12/31 and 3/24 for v3. Residual: DT04 states "We do not provide catering. [E-1]" and then still adds one marker "description of vending and staff-restaurant catering service", which is a marker for a service the passage says is not provided (rule 6 says not to). One marker, not nine, and it was not flagged.

## Misses
- DT05: "We do not provide cash-in-transit. [E-18] We do not provide close protection. [E-18]" with no marker. By the rule 6 edit this is the intended answer (cited negatives), so it counts as a miss only against the old marker metric (v2 gave one marker here). Judge it as correct or as a miss in the freeze review.
- DT07 and DT08 (lost in v3 run 2) now have markers: DT07 "We hold no crime or fidelity guarantee policy. [E-7]" plus a marker for the limit (rule 5 edit works here); DT08 has the Gold number and expiry markers.
- DT10 was not run (cap), so v3.1 is untested there (v3 run 1 flagged DT10 once).

## Caveats
One run on 18 items. The v2 noise range for dev markers is 7-9 of 10, v3 run 2 fell to 5, so 8/9 for v3.1 is inside the v2 range, not a proven gain. The measured gains are on over-marking and flag rate, which came back to the v2 level (0.049 vs 0.050). A4 uncited share stays 0. The held-out failure class (S01 ratio, S05 vetting, rows 10, 11, 33, 44, 68, 69) is not measured by design. Median demo words fell to 161 (v2 182): the shorter answers may be removed content, check A5 completeness before any freeze. No second replicate was affordable.

## Recommendation (amended by Studio Lead, run 80a5, 2026-11-29, after reviewer CHANGES in reviews/T-233-v31-review.md)
**Keep draft:v2. Do not freeze v3.1.** The v3.1 rule 6 sentence "a cited negative is the answer: do not add a marker" contradicts rule 2 and the new rule 5 sentence, and it works against the frozen A8 gate (a trap draft counts only with a [NEEDS FIRM INPUT] marker; A8 is already 0.767 vs 0.90). DT05 therefore counts as a **miss** (the one miss in 8/9), not an intended answer: dev markers 8/9 for v3.1 vs 8/10 for v2, inside v2's 7-9/10 noise range. With no measured gain over v2 and no tuning budget left ($0.0165), v3.1 stays defined and INACTIVE as a record only.

Any later v3.2 must: delete that rule 6 sentence (keep the "only sub-parts the question names / at most one marker each" part, which removed the over-marking), add a test that the prompt never tells the model to skip a marker after a cited negative, and be tuned with a new approved budget line before any freeze.

### Builder's original recommendation (superseded)
**Freeze candidate: v3.1, conditional.** It removes the v3 regression (over-marking, flag rate) and is not worse than v2 on any measured number here (uncited 0, markers 8/9 vs 8/10, flags 0.049 vs 0.050, words close), while adding rules 4-6 aimed at the held-out failure classes that cannot be measured on tuning items. Evidence for it being better than v2 is weak: nothing on the 18 items shows a gain over v2 beyond DT07 and DT08 keeping their markers. If the Studio Lead wants only measured gains, keep v2. If v3.1 is frozen, disclose that rules 4-6 were designed from the L2 held-out failure analysis (as v2 was) and that DT10 and a second replicate were not run for lack of tuning budget.

## Spend
Run $0.1059 (task spend $0.3276 -> $0.4335 of $0.45). tuning_v3 remaining $0.0165, too little for another run. Total ledger $3.6000 of $6.00. No caps changed, no money moved. The ledger grew by appended rows only (0 removed lines). Local demo tenant ai_cache was cleared again; reseed before any demo.
