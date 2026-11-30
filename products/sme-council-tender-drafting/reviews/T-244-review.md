# T-244 review: figure-fallback neighbour word, partial-count sibling clause, fleet xfail

Reviewed: branch `p/sme-council-tender-drafting/T-244` at `df8568ea`, diff against `origin/main`. Offline only: no model or API calls, no spend. Azure env unset, Postgres 16 role studio/studio, python3.13 venv from `app/backend/requirements*.txt`.

**Verdict: CHANGES** (one blocking item, B1. Everything else is a suggestion or an acceptable logged limit.)

## Summary

- Scope is clean. Only 5 files change: `claimcheck.py`, the new `tests/test_tender_claimcheck_t244.py`, `EVAL.md` (one amendment line), `NEXT.md` and `reviews/T-244-replay.md`. `eval/results/**`, prompts, specs and SHAs, the ledger, the budget and `eval/probes/**` are all untouched.
- (1) Neighbour word on the fallback works for the cases the task named: "closed 40 cases" against "40 opened, 38 closed" now flags, and so does a coincidental 92% or 12 elsewhere in the sentence. There are must-flag tests for these.
- (2) Partial-count false positive fixed: "All complaints were resolved within 5 days" against "1 of 3 bin complaints escalated; all 3 resolved within 5 days" no longer flags. It still flags when the partial count is about the claim's own predicate. I probed these extra cases and they still flag: "escalated", "resolved and acknowledged" against "1 of 3 resolved; all 3 acknowledged", and "All vans are electric" against "4 of 14 vans are electric; all 14 are Euro 6".
- (3) Strict xfail is in place and xfails.
- Replays: 0 new flags and no lost catches, on both the replay sheet and the L3 replay_checker run (numbers below).
- The problem: change (1) makes the fallback reject ordinary true claims. Some of these are on the product's own training-matrix table. The L3 replay cannot see this because, as the builder says, real L3 quotes almost never reach the fallback.

## Evidence

| Check | Result |
|---|---|
| Full backend suite on `df8568ea` (`pytest -q -o addopts=""`) | 2138 passed, 1 skipped, 1 xfailed (the strict fleet xfail), 0 failed, 307 s |
| `eval.replay_sheet --rows`, main vs branch | byte-identical output (88 lines). The replay sheet does not reach the figure fallback, as the builder said. |
| replay_checker on `eval/results/L3`, main vs branch | JSON byte-identical. E4: A6a 40/40, false flags 10/130 (A and B). E2: 47 flags of 505 claims (A and B). |
| replay_checker on default `eval/results`, main vs branch | E4 false flags A 49 to 52, B 30 to 34 (the replay report says 53 and 35; small mismatch, see S5). E2 "rule3 figure" A 2 to 17, B 4 to 36. All 71 newly failing fallback calls carry a sentinel quote. |
| Performance | 20,000-clause evidence plus a 50-figure span: 0.39 s. A 20,000-cell table row plus a 200-figure span: 0.17 s. Growth is linear in practice. `_bare_cell` builds one escaped, anchored regex per figure, with no nested quantifiers. |

## Critical issues

### B1. The fallback now flags true claims on ordinary evidence wording, including the training matrix (`claimcheck.py:189-213`)

Each case below has a quote that holds the row label but not the figure, which is exactly when the fallback runs. The evidence is fixture-style text. On main every case passes; on the branch every case flags as "A figure, year or code in the claim is not in the cited passages."

| Claim | Quote | Evidence (row or sentence) | main | branch |
|---|---|---|---|---|
| Manual handling is 100% complete for cleaning and grounds staff (78 of 78) | `Manual handling \| Cleaning, grounds` | `\| Manual handling \| Cleaning, grounds \| 78 / 78 \| 100% \| 3 years \|` | pass | **flag** |
| Manual handling: 78/78 trained, refreshed every 3 years | `Manual handling` | same row | pass | **flag** |
| The contract is worth £412,000 pa | `Contract` | `Contract: £412,000 a year; 3 years from 1 April 2022.` | pass | **flag** |
| Herbicide use fell 64% | `Herbicide use down` | `Herbicide use down 64% by volume between 2022 and 2025.` | pass | **flag** |
| We have 12 electric vans | `Fleet` | `Fleet: 12 vans, all electric` | pass | **flag** |
| We resolved 94% of complaints | `Complaints` | `Complaints: 37 received, 94% resolved` | pass | **flag** |

The default-results replay hits the same patterns on real L3-era draft claims, for example "78/78 trained", "fire marshal coverage (22/22 ...)", "Level 2: 30/32", "value £412,000 pa", "64% ... one contract" and "9 minor accidents ... 2025/26". The builder blames the sentinel quote, and that is only half right. The sentinel widens the scope to the whole passage. But the reason each figure fails is local: a fraction cell, a paraphrased unit, an inserted adjective, or the word order. The same failures happen in production whenever the model's quote leaves out the figure.

Why it matters: the claim checker is the product's trust signal. A false "not in the cited passages" on a training-matrix figure (the T-242 domain, and the bidder's strongest evidence) is the worst kind of false flag. The E4 bar is a rate, and nothing in the current replays exercises this path with real quotes.

Fix. The minimum for merge is the first bullet; the second is recommended.
- `_bare_cell` must also exempt a figure that belongs to a count cell: `| 78 / 78 |`, `| 30 / 32 |`, `| 76 of 78 |`. For a claim "n of m" or "n/m", treat the pair as one cell figure when the row has the cell `n / m`. Add must-pass tests for "78 of 78" and "78/78" against that row. Keep a must-flag test that "76 of 78" against the `78 / 78` row still fails.
- Paraphrase cases ("fell" for "down", "pa" for "a year", an inserted adjective, "94% resolved" for "resolved 94%"). Do not add a "figure occurs once in the row" exemption: that would reopen the T-243 coincidental-92% case. Instead, log these as a known limit in EVAL.md and the replay report, with these examples, so the false-flag cost is on record.
- Add a replay that exercises the fallback with real quotes. For each L3 E2 claim, build a quote from the claim's best row label without the figure, and report the new flags on qa-supported rows. Then the "0 new flags" bar actually covers change (1).

## Suggestions (not blocking)

- S1. The `_missing_in_context` docstring (`claimcheck.py:193-195`) says "12 vans" is backed by "vans: 12". It is not: the claim "We run 12 vans" against "Fleet: vans: 12, depots: 3" flags on the branch and passes on main. Either fix the docstring or make it true. The replay report and NEXT.md describe this correctly as a cost.
- S2. `claimcheck.py:746`: `origin[units.index(unit)]` takes the first unit with the same text, so a clause repeated in two rows gets the wrong sibling set. Iterate with the index instead (`for k, unit in enumerate(units)`), which also removes the O(n²) `index`. Using `_` as a real variable in that comprehension hurts readability.
- S3. Pre-existing, not from T-244: "All staff completed induction and first aid" against "Staff: 32. 30 of 32 completed first aid; all staff completed induction." returns no partial-count flag on both main and branch. The flag depends on word order: "first aid and induction" does flag. Worth a board item, with a strict xfail now.
- S4. "We run 12 depots" against "We run 12 vans" passes because the shared verb counts as a neighbour. "We have 12" passes with no neighbour at all, because after `_FUNC` strips "have" nothing is left and `_num_in_context` returns True. Acceptable as logged limits, but add the second one to the replay report too.
- S5. The replay report's default-results numbers (E4 A 49 to 53, B 30 to 35) differ from my run on `df8568ea` (49 to 52, 30 to 34). Re-run on the final tree before quoting them.
- S6. The whole-cell %/number exemption was tuned on the L3 week table, so it is in-sample, as the builder states. It is safe in one respect: it only applies inside the quote's own row, and I checked that a 29% in another row of the table still flags. A coincident percentage in another column of the same row still passes. That is acceptable as logged.

## Builder caveats, judged

| Caveat | Judgement |
|---|---|
| replay_sheet never reaches the fallback | Confirmed: identical output. That is why B1 escaped. Fix: add the real-quote fallback replay. |
| Whole-cell exemption is in-sample, and coincident table % in the same row is no longer caught | Acceptable limit (S6). It only applies within the row. |
| "vans: 12" now flags for "12 vans" | Belongs to B1's class (word order). Acceptable only once B1 is addressed. The docstring is wrong (S1). |
| "We run 12 depots" passes against "We run 12 vans" | Acceptable logged limit (S4). |
| Default-results extra flags are "placeholder quote artefacts" | Only partly: the scope is inflated, but the reasons the figures fail are real (B1). |

## Re-review at d1fee2f5

**Verdict: PASS.** B1 is fixed. The remaining cost is logged and lands in the safe direction.

Environment as before: offline, Azure env unset, Postgres 16 role studio/studio, python3.13 venv. Changes since df8568ea are confined to `claimcheck.py`, `tests/test_tender_claimcheck_t244.py`, the new `eval/replay_fallback.py`, EVAL.md, NEXT.md and the replay report. `eval/results/**`, `eval/probes/**`, prompts, SHAs, the ledger and the budget are untouched.

### Evidence (run by the reviewer on d1fee2f5)
| Check | Result |
|---|---|
| Full backend suite | 2151 passed, 1 skipped, 1 xfailed (strict fleet xfail), 0 failed, 308 s |
| `eval.replay_sheet --rows` | byte-identical to main |
| replay_checker on `eval/results/L3` | JSON byte-identical to main: A6a 40/40, E4 false flags 10/130, E2 47/505 flags |
| `eval.replay_fallback` (synthetic figure-free quotes, 484 L3 claims) | 11 flagged only by the neighbour rule (2.3%); df8568ea flagged 47 (builder's figure, not re-run) |
| B1 table (6 cases) | all now pass: 78 of 78 and 78/78 against the `78 / 78` row, £412,000 pa, fell 64%, 12 electric vans, 94% resolved |
| Must-flag probes | still flag: closed 40 vs "40 opened, 38 closed"; the coincidental 92%; swapped 13 vans / 12 depots; 4% against "sickness 3.9%; turnover 4%" (passed on main); a 29% from another row |
| `units.index` | replaced by an enumerate index (S2 fixed); docstring corrected (S1 fixed) |

### Decision: does 11/484 break the "0 new flags" bar? No.
- The bar was set for the real replays: the replay sheet and the L3 replay_checker with real model quotes. Both show 0 new flags and no lost catches.
- `replay_fallback` is a stress test the builder added at my request. By construction it forces every claim with a figure onto a path that real L3 quotes almost never take.
- I read all 11 flags. They are true claims: "4 ... at 4 hours' notice", 1-to-1 meetings (twice), 22 vacuums, a 64% reduction, 102 people, 10 working days, 3.9%, 31 to 12 incidents, 61% up from 44%, 3 of 8 operatives. So they are false flags, not context prompts.
- Even so, they are acceptable:
  - each needs a model quote that omits the figure;
  - several quotes are taken from a different row from the one holding the figure;
  - a flag sends the claim to human review, which is the safe direction;
  - in exchange the change closes silent false passes (coincidental figures), which is the dangerous direction.
- Cost on record: up to about 2% extra figure flags on claims that reach the fallback.

### Follow-ups (not blocking; suggest one board task)
- F1. Treat `1-to-1`, `1:1` and `one-to-one` as words, not figures. This removes 2 of the 11 cheaply.
- F2. A key:value value with no word beside it still backs any claim figure of the same value. "We run 3 vans" passes against "Fleet: 12 vans; depots: 3", because `not (sl or sr)` treats a value after ": " as wordless. This is the same false pass as on main, so it is not a regression, but it is the coincidental-figure class T-244 targets. Fix: take the key before the colon as the left neighbour.
- F3. Years (19xx/20xx and the "26" of 2025/26) are exempt from the neighbour rule, so a coincidental year in the same row backs a claimed year. This is logged in the docstring; it is acceptable.
- F4. S3 (word-order miss on "induction and first aid") and S4 still stand from the first review.
