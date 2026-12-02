# T-297 build: review-7 follow-ups F1 and F2

Branch `p/sme-council-tender-drafting/T-297` from main (T-294 R7 merged). Code: `app/backend/app/tender/claimcheck.py`.
Offline only. Baseline for "main" in the table is the pre-T-294 backend f7570528, as in review 7 (the harness measures NEW vs the original main).

## Changes
- **F1** `_bound_cover`: `o = fwd_any if strict else fwd; return back if o is None or o[2] == back else None`. The unguarded forward cover now only licenses on the strict (source filler) side, so `_cover_conflict` blocks motor-fleet swaps again. Test: `test_r8_f1_cover_swap_with_whole_passage_quote_blocks` (both adv4 rows).
- **F2** `_STRICT_AFTER`: after "(", "[", "-", en dash or em dash, only a limit qualifier (per claim/occurrence, any one, each and every, aggregate, limit, of indemnity, cover), a closing bracket, or a further figure (optionally one word before it, e.g. "excess £250") is accepted. Shared `_QUAL` constant. "," left as before (borderline). Tests: `test_r8_f2_punctuation_then_non_qualifier_blocks` (5 must-block), `test_r8_f2_honest_group_d_still_exports` (6 honest).
- **Nit** `test_r6_h1_honest_cost_pl_claim_with_adverb_gap_is_recorded` now pins `r is False` with a comment (honest cost). `_ABBR_STOP` rename skipped (optional, not needed).

## Harness (probes regenerated from the generators; 0 exceptions on every run)
| Set | invented | exp main -> R7 (review 7) -> T-297 | NEW raw vs main | NEW clear | honest regressed |
|---|---|---|---|---|---|
| g1 | 404,928 | 117,229 -> 11,044 -> **10,472** | 0 | 0 | 0 |
| g2 | 159,732 | 19,157 -> 10,909 -> **10,909** | 0 | 0 | 2,427 (FY format, accepted) |
| adv | 6,959 | 3,270 -> 380 -> **380** | 0 | 0 | 56 |
| adv4 | 9,264 | 4,122 -> 2,926 -> **2,694** | 8 | 0 (accepted r4.19/r4.24) | 201 |
| adv5 | 13,356 | 3,592 -> 2,850 -> **2,850** | 28 | 0 (r5.9/r5.10 accepted) | 0 |
| adv6 clear | 28,896 | 5,546 -> 5,441 | 0 | 0 | 0 |
| adv6 border | 10,752 | 3,214 -> **1,834** | 0 | 0 | 0 |
| adv6 honest-cost | 1,008 | 267 -> 41 | 0 | 0 | 0 (33 gained) |
| adv6 modality | 840 | 263 -> 243 | 10 | 10 (modality, planned follow-up) | 0 |
| adv7 clear | 31,440 | 9,396 -> **9,396** | 0 | **0** (was 1,372) | 0 |
| adv7 border | 17,520 | 5,156 -> **5,586** | 734 | 0 clear; 734 borderline ("," tail 686 + group B 48) | 0 |
| adv7 honest-cost | 480 | 0 -> 0 | 0 | 0 | 0 (32 gained) |
| spot4 / 5 / 6 / 7 | | main [0,0,0,1,0,0] / 0s / 0s / 0s | branch all 0 | | |

adv7 clear: the 1,372 punctuation rows (F2) are now all blocked. The adv4 232 and adv6-border 1,380 rows R7 gave back are closed (F1). Honest regressions are identical to review 7.
Remaining: adv7 border 734 ("," after the figure, and "PL insurance; approx £5m, EL insurance"), left as follow-up; modality 10; FY-format counts.

## Full suite (`/usr/bin/python3 -m pytest -q -n 4` in app/backend, exact head tree)
5227 passed, 1 skipped, 19 xfailed, 0 failed (R7 was 5213 passed; +14 new tests).
