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

## Re-review 2 at ba99c63 (2026-11-30)

Verdict: **CHANGES**

### Evidence on this exact tree (ba99c63, diffed against 59c2f0a)
- `pytest -q -o addopts="" tests/test_tender_claimcheck*.py`: **251 passed**. The full suite was not run, because the maker was running it at the same time.
- Replays, run from the product folder:
  - `eval.replay_sheet --rows` and `eval.replay_checker` at HEAD are **byte-identical** to the same commands run with the 557a258 `partial_count_missing` swapped in. md5 for the sheet is b538ace0..., md5 for the checker is 46ac2cf8.
  - L2 A6c is 15/28 and row 98 is caught. The maker's claim holds.
- Adversarial set: 59 claims, run against 557a258 and HEAD side by side. They cover MATRIX, the licence, fleet and complaints fixtures, the office/depot fixture and three new fixtures. The cases and scripts are in the session scratchpad (`rr2/cases*.txt`, `rr2/cmp.py`). Nothing was added to the product tree.

### C2: fixed
- "All cleaning and grounds staff completed manual handling" is no longer flagged against MATRIX.
- "All cleaning staff and grounds staff ..." and "All 78 cleaning and grounds staff ..." are also clear.
- The COSHH variants are still caught. The office/depot "100% tariff" guard still holds.
- Minor items: `parts` is now `conjuncts` and `counts`, and the function ends in `return out[:1]`. Both are resolved.

### New critical issue: C3, a non-absolute clause now decides which row is matched
`claimcheck.py:628-629`. `scored` ranks candidate rows by overlap with the **whole** claim. The anchor only gates which rows can be candidates. A second clause with no absolute in it can therefore outvote the clause that makes the absolute claim. This is the mirror image of C2, and it fails in both directions.

**True claims that HEAD now flags (557a258 did not):**
```
"All cleaning staff completed manual handling and cleaning staff also attend COSHH awareness refreshers [E-1]."  vs MATRIX
"All cleaning staff completed manual handling; COSHH awareness refreshers for cleaning and grounds teams run every 2 years [E-1]."  vs MATRIX
  -> partial count 76 / 78 (awareness, clean, coshh)     # manual handling is 78/78; the COSHH clause makes no absolute claim
"All 12 depot vehicles are GPS tracked, and office and depot waste is recycled [E-1]."
  vs "Depot vehicles: all 12 tracked by GPS. 61% of office and depot waste is recycled."  -> 61%
"All cleaning staff completed manual handling, and spill kit, COSHH awareness and storage training is under way [E-1]."
  vs "Manual handling: all 40 cleaning staff trained. COSHH awareness and spill kits: 30 of 40 ..."  -> 30 / 40
```
In each case the anchor word ("clean", "depot") lets the partial row in as a candidate. The non-absolute clause then gives that row the higher whole-claim score. The office/depot guard only works when the pulling clause shares no anchor word at all.

**False claims that 557a258 caught and HEAD misses:**
```
ev = "Office and depot electricity: 100% renewable tariff. 61% of office waste is recycled."
"All office waste is recycled and our depot runs on a renewable tariff [E-1]."   557a258: 61%   HEAD: []
"Our depot runs on a renewable tariff and all office waste is recycled [E-1]."   557a258: 61%   HEAD: []
ev = "Fleet: 14 vans, all Euro 6; 4 of 14 vans are electric."
"Our fleet is all electric and Euro 6 [E-1]."                                     557a258: 4 / 14 HEAD: []
```
This is ordinary tender wording. A false "all" claim now gets through because the true clause next to it overlaps more with a full row.

HEAD also gains some catches. "All cleaning staff are trained in manual handling, COSHH awareness and lone working" and "All vans are Euro 6 compliant and electric" are both false, and both are now flagged. On balance, though, this is a regression: true claims are flagged and false claims slip past, and the replay sample happens to exercise neither direction.

**Fix (checked in a sandbox only, not committed):** rank by overlap with the anchor first, and use whole-claim overlap only to break ties:
```python
scored = [((len(anchor & ts), len(claim_stems & ts)), unit, ts) for unit, ts in zip(units, unit_stems) if anchor & ts]
best = max((n for n, _, _ in scored), default=(0, 0))
```
How the sandbox was run: I monkeypatched `partial_count_missing` in-process and left the repo untouched.
- All 251 claimcheck tests pass, including the new C2 tests.
- `replay_sheet --rows` and `replay_checker` are byte-identical to HEAD.
- C2 stays fixed: COSHH and manual handling tie on the anchor ({clean}), and the whole-claim tiebreak picks manual handling.
- It fixes all seven C3 cases above: the four false positives and the three misses.
- It still misses "Our fleet is all electric and Euro 6". 557a258 caught it, but that wording is ambiguous.
- It drops two catches that HEAD gained and 557a258 never had: "trained in manual handling, COSHH awareness and lone working" and "Euro 6 compliant and electric". Neither is a regression against 557a258.

I also tried a stricter rule: suppress a partial row only when some non-partial row's shared words are a superset of the partial row's. It catches all of these cases, but it loses row 98 on the replay (L2 A6c 15 -> 14), so it is not a drop-in replacement.

Add regression tests for the seven C3 cases: the four true claims expect no flag, and the two office/depot claims plus the fleet claim expect a flag, or mark the fleet claim xfail if you take the anchor-first fix.

### Suggestions
- This gap is not new; 557a258 has it too. When the absolute-carrying conjunct holds only generic words ("All staff, including cleaners, completed COSHH awareness", "All our staff and teams completed COSHH awareness"), `anchor` is empty and nothing is checked. Fall back to `claim_stems` in that case.
- "All bin complaints were resolved" against the complaints fixture is a false positive (1 / 3) in every version, including the sandbox fix. Note it as a known limit.

## Re-review 3 at d24f563 (2026-11-30)

Verdict: **PASS**

### Evidence on this exact tree (d24f563; C3 fix is HEAD~1..HEAD, C2+C3 is HEAD~3..HEAD)
- pytest was not run, because the maker's full suite was using the shared Postgres at the time. Instead, all 38 test functions and parametrised cases in `tests/test_tender_claimcheck_t242.py` were called directly by importing the module with the venv python: **38 ok**, including the 6 new `test_c3_*` cases. The maker reports 257 claimcheck tests passing; I did not re-run them.
- Replays, run from the product folder with `PYTHONPATH=app/backend`:
  - `eval.replay_sheet --rows` has md5 b538ace0... and `eval.replay_checker` has md5 46ac2cf8...
  - Both are **byte-identical** to 557a258 and to ba99c63. That means L2 A6c is 15/28, with no new flags on supported rows.
- Adversarial set: the 59 rr2 claims plus 14 new ones, compared across 557a258, ba99c63 and HEAD. I also compared HEAD against my rr2 sandbox fix (`alt.pcm`). The scratchpad scripts are `rr2/cmp.py` and `rr2/cmp2.py`, and the new cases are in `rr3_cases.txt`.

### C3: fixed
- The code matches the recommended fix: `scored` ranks on the tuple `(len(anchor & ts), len(claim_stems & ts))`, and `best` defaults to `(0, 0)` (`claimcheck.py:628-630`).
- On all 59 rr2 claims, HEAD agrees with the sandbox fix everywhere except the two generic-anchor claims, which change because of the new fallback (see below).
- Every C3 case from rr2 is now right:
  - The 5 true claims are no longer flagged. These are "cleaning staff also attend COSHH", "COSHH refreshers for cleaning and grounds", "spill kit ... under way", "12 depot vehicles GPS tracked" and "office waste is mostly recycled at the depot".
  - Both office/depot false claims are caught again (61%).
- C2 is still fixed. "All cleaning and grounds staff completed manual handling" and "All 78 ..." are clear, and the COSHH variants are still caught at 76 / 78.
- Against 557a258, HEAD differs on only 7 claims:
  - 4 are corrected false positives: the two C2 claims, "operatives and supervisors hold a licence" and "Euro 6 and all vans are tracked".
  - 2 are new catches from the fallback: "All staff, including cleaners, ..." and "All our staff and teams ...". Both are true partial-count catches.
  - 1 is the accepted fleet miss.

### Suggestion 4 (generic-anchor fallback): done, and the risk is low
`anchor = (... & claim_stems) or claim_stems`. Python's precedence gives the intended grouping, because `&` binds tighter than `or`. I probed the fallback with 9 generic-absolute claims:
- "We are 100% committed ...", "All of our people matter ...", "At all times our staff follow ..." and "All staff, including grounds teams/cleaners, completed manual handling" are all clear.
- "Every member of staff completed COSHH awareness" is caught, which is correct.
- The only new false positive is the contrived "All of it, every time: COSHH awareness for cleaning staff" (76 / 78). This does not block.

### Accepted residuals: neither blocks
- **"Our fleet is all electric and Euro 6"** is missed. The carrying conjunct ties on the anchor ({fleet} against {electric}), and the whole-claim tiebreak then picks the Euro 6 row. The sentence is ambiguous, and the plain variants are all still caught at 4 / 14: "All our vans are electric", "Our vans are all electric" and "We always respond, and 100% of our vans are electric". It is an advisory checker and the reviewer still sees the citation, so a miss on this unusual word order is acceptable.
- **"All bin complaints were resolved"** is a false positive in every version since 557a258, so it is not a regression. It is a bit broader than one sentence, though. With the evidence "Complaints: 3 received. 1 of 3 bin complaints escalated; all 3 resolved within 5 days.", the claim "All complaints were resolved within 5 days" is also flagged 1 / 3 at both 557a258 and HEAD. The pattern: when a sentence's subject word is shared with a partial-count row and the matching full row's predicate words do not count (resolved/days look generic or neutral), the partial row wins. Log it as a known limit in NEXT.md or a follow-up task. It is not a merge blocker, because it raises a flag for a human to check and never drops a citation.

### Maintainability
- The comment block at `claimcheck.py:616-625` explains the anchor-first ranking, the tiebreak and the fallback, with the C2 and C3 examples. It is good.
- The `test_c3_*` tests check behaviour: an exact empty result, or one flag with the expected count string.
- Optional: add the fleet claim as an `xfail` with a reason, so the residual is recorded in the suite and not only in this review.
