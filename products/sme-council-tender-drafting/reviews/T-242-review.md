# Review: p/sme-council-tender-drafting/T-242 (negative-count check, tighter row backing)

Reviewer, 2026-11-30. Diff: `git diff main...HEAD -- products/sme-council-tender-drafting` (6 commits, 848e949..09f94e7).

## Verdict: CHANGES

One design defect in how `partial_count_missing` picks the "best-matching" evidence unit. It causes the new held-out
false flag P35, and it reproduces on synthetic cases that are not in the probe set. Everything else is in good order.

## Evidence

- Full backend suite on a fresh Postgres 16 database (role studio/studio, new db, Azure endpoint and key unset), python3.13 venv:
  **2078 passed, 1 skipped, 0 failed** (408 s). This matches the builder's figure.
- `eval.replay_sheet --rows`: L2 S-variant A6c 14/28 -> 16/28 (rows 11 and 98 newly caught), supported_new 0 on L2 (72) and L3 (94),
  L3 A6c 6/6 unchanged. This matches reviews/T-242-replay.md.
- Probes were sealed before the rule code: 848e949 (probes.json and README only) comes before b877f0e (rule code). Scoring happened once, in 09f94e7.
- Scope: nothing outside `products/sme-council-tender-drafting/` changed. `eval/results/**`, `state/`, the ledger and the budget are untouched.
  The EVAL.md amendment is dated 2026-11-30 and says "applies to the next freeze only; L3 results stand". OK.

## Critical issue

### C1. The best-match search only considers units that contain a count, so a weakly related count beats a strongly matching "all" statement (this causes P35)

`app/backend/app/tender/claimcheck.py:615-617` (`partial_count_missing`):

```python
scored = [(len(claim_stems & ts), unit) for unit, ts in zip(units, unit_stems)
          if claim_stems & ts and (_FULL_COUNT.search(unit) or partial_counts(unit))]
best = max((n for n, _ in scored), default=0)
```

The candidate set is filtered to units that already hold a full or partial count before the best overlap is taken. A unit
that backs the claim in words ("all enhanced-DBS checked", "All 40 operatives hold an SIA licence") is never a candidate. So
any count-bearing unit that shares even one non-generic stem with the claim becomes the "best match" by default. The EVAL.md
amendment and the docstring say "the best-matching table row or clause". The code does something narrower.

**Why P35 is flagged at level 3 and not level 2.** I traced it directly, without changing anything. Passage 23 has these units:
- "Team: 10 operatives and 2 supervisors, all enhanced-DBS checked". This unit shares enhanc, dbs and check with the claim (3 stems), but it has no n/m or 100% count, so it is excluded.
- "Headteachers' satisfaction survey ...: 7 of 8 schools rated the service "good" or "excellent"". This unit shares only `school`, but it holds a count, so it is the only candidate and therefore the best.
- "Average inspection score 90.2%" is skipped by `_PERF`.

`partial_count_missing(claim, passage23)` returns `['all/complete claimed but the evidence gives a partial count 7 / 8 (school)']`.
Level 2 returns `[]`. The "7 of 8" figure is a satisfaction rating of a different subject (schools, not staff), not a coverage count.
This is a defect, not an arguable call.

The same mechanism shows up on synthetic evidence. None of these cases come from the probe file:
- "All operatives hold a licence" with evidence "All 40 operatives hold an SIA licence; 25% of operatives are women." This is flagged (25%).
- "Every complaint was resolved" with evidence "3 complaints in 2025/26, all resolved. 1 of 3 complaints related to bins." This is flagged (1 / 3).
- "All vans are Euro 6 compliant" with evidence "Fleet: 14 vans, all Euro 6; 4 of 14 vans are electric." This is flagged (4 / 14).

In every case the evidence explicitly backs the "all", and an unrelated proportion about the same noun blocks it.

**Why it matters.** This rule overrides a model "supported" verdict. A true claim that is blocked costs the bid writer time and
erodes trust in the checker. On the held-out set, the false-flag rate went from 2/15 to 3/15 (0.20). That is above the 0.15 bar that
E4 uses, although the two measures are not identical.

**Fix (design, not probe-tuning):**
1. Compute `best` over all clauses that share stems with the claim, not just count-bearing ones. Flag only if a best-overlap unit itself carries a partial count.
2. Do not flag when any best-overlap unit holds an equivalent of "all" (the `_POS_EQUIV` words or a full count). The existing `_row_backed` idea already does this.
3. Optionally, require the shared stems to include more than the bare subject noun (overlap >= 2 when the claim has >= 2 content stems).

After that, add regression tests built from the three synthetic cases above, not from P35. Re-check that L2 rows 11 and 98 are still caught.
Measure out-of-sample only on a NEW sealed probe set, because eval/probes/T-242 is now spent.

## Suggestions (not blocking)

- **S1. The specific reason is thrown away** (`claimcheck.py:810-811`). Partial-count hits surface to the user as "The claim adds a purpose, mechanism, trigger or judgement ...". That message is wrong for this rule. It also misled the probe report, which describes P35 as "flagged as added purpose/mechanism". Give the partial-count result its own reason, for example "A cited passage gives a partial count (76 of 78) for what the claim says is all/complete." Carry the count through.
- **S2. Known false negatives, worth listing in the replay Limits section.** I confirmed each of these:
  - "76 of the 78 cleaners" and "76 of our 78" are not parsed (`_PARTIAL` allows only whitespace between "of" and m).
  - Split cells such as `| 76 | 78 |` are not read.
  - Any clause containing within, against, target and the other skip words is skipped wholesale, so "76/78 cleaners trained against the 2026 plan" escapes. The skip should apply to the figure's neighbourhood, not the whole clause.
  - The ";" split separates subject from count: "COSHH training for cleaners; 76/78 done" escapes.
- **S3. Sentence units merge across a digit-initial sentence.** `_SENT_SPLIT` (`claimcheck.py:134`, pre-existing) only splits before a capital, `[`, `#`, `*` or `-`. As a result, "Deep clean of all 8 schools completed. 7 of 8 schools rated the service good." is one unit, and "All schools received a deep clean" is flagged. This was harmless before. It now feeds the count check. Consider adding `\d` to the lookahead (with a test, since figure scoping also uses `_units`).
- **S4.** `partial_count_missing` checks only `partial[0]` against the claim's numbers (`claimcheck.py:623`). A unit with two partials, where the claim states the second, is still flagged. Minor.
- **S5. Test gaps.**
  - No test where a non-count "all" unit and a weaker partial-count unit coexist. That test would have caught C1.
  - No test of the `_PERF` skip or the ";" split.
  - No `apply_rules`-level test of the verdict and reason for a partial-count claim.
  - `score_probes.py` has no unit test. The builder says it was exercised only on a scratch file. A tiny fixture test (2 probes, 2 passages) would pin its scoring maths.
- **S6.** Row 98 is caught through the safeguarding row (30/32) via the shared word "supervisor", not the COSHH row that qa cited. The replay report says this honestly. Keep that caveat when quoting the 16/28.

## What is good

- The level parameter keeps T-241 behaviour reproducible (`level=2`), and the replay and probe scripts compare before and after cleanly.
- The `_row_backed` tightening is conservative and well tested (`test_row_backed_partial_never_backs`).
- The probe process is sound: sealed before code, blind second label 41/41, scored once, and marked as spent. The probe report discloses the new false flag rather than hiding it.
- The tests assert behaviour (flags and reasons) rather than implementation, and include negatives for frequencies and stated partials.

## Re-review at 557a258 (2026-11-30)

Verdict: **CHANGES**

### Evidence on this exact tree (HEAD 557a258, clean working tree)
- Full backend suite on a fresh Postgres 16 database, with all AZURE_OPENAI_* variables unset: **2083 passed, 1 skipped, 0 failed** (439 s).
- `eval.replay_sheet`, S variant:
  - L2 A6c 15/28 (row 11 is no longer caught), supported_new vs t241 = 0/72.
  - L3 A6c 6/6, supported_new = 0/94.
- The spent probe file was not run.

### C1: fixed for the reported shape
- Best overlap is now taken over all clauses. The three synthetic cases from the first review now pass.
- `test_best_match_all_unit_beats_weak_partial` pins those three cases.
- `test_apply_rules_gives_specific_reason` checks the new user-facing reason ("partial count (76 / 78)"). S1 is resolved.
- S3 is resolved: `partial_count_missing` now splits clauses before a sentence that starts with a digit, and "Deep clean of all 8 schools ... 7 of 8 rated" is no longer flagged.
- "76 of the/our 78" is parsed. S4 is resolved.

### New critical issue: C2, a regression from the conjunct split
`claimcheck.py`, `partial_count_missing`, the `parts = re.split(r"\band\b|\bbut\b|\bwhile\b|[,;]", text)` / `carrying` block.

The claim is split at "and" and at commas, and only the conjunct that carries the absolute is matched. In "All cleaning and grounds staff
completed manual handling", that conjunct is just "All cleaning". The predicate ("manual handling") is therefore dropped from the match.
The COSHH row (76/78) and the manual handling row (78/78) tie on `clean`, and the tie flags the claim.

The claim is true: the manual handling row is 78/78. Reproduced against the MATRIX fixture in the test file:

```
partial_count_missing("All cleaning and grounds staff completed manual handling [E-1].", MATRIX)
-> ['all/complete claimed but the evidence gives a partial count 76 / 78 (clean)']      # 557a258
-> []                                                                                     # 09f94e7
```

"All cleaning staff and grounds staff completed manual handling" fails the same way. This is the very case the code comment cites
as the reason for best-overlap matching. It is ordinary tender wording, and the matrix itself says "Cleaning, grounds".

The only reason "All cleaning and grounds staff completed COSHH awareness" is caught is the same tie, so that catch is luck rather than design.

**Fix:**
- Match each absolute-carrying conjunct together with the claim's shared predicate stems, meaning the stems outside every subject conjunct. In practice: seg = conjunct stems | (claim_stems - stems of the other subject conjuncts).
- Or split only at clause-level conjunctions (", and" followed by a new subject with its own absolute, or ";") rather than every "and" or comma.
- Add a regression test for "All cleaning and grounds staff completed manual handling" against MATRIX (expect no flag).
- Re-run the replay. Row 11 may come back.

### Minor
- `parts` is reused for two different things (conjuncts, then partial counts). Rename one of them.
- `if out: return out[:1]; return []` is just `return out[:1]`.
