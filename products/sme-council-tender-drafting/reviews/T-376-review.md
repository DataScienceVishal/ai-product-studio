# Review: p/sme-council-tender-drafting/T-376 (52f202a6 vs main d339213c)

Reviewer: reviewer agent, 2026-12-10. Scope: one-line change to `_T301B_LIAB_WORDS` in
`app/backend/app/tender/claimcheck.py:1051` (adds motor, fleet, vehicle, cyber), implementing F1 of `reviews/T-301b-review.md`,
plus `app/backend/tests/test_tender_claimcheck_t376.py` (23 tests).

## Verdict: CHANGES

The change does what F1 asked: every motor, vehicle or cyber vs other-insurance row now blocks. But the new words are applied to
**every** claim, not only insurance claims, and fleet, motor and vehicle are treated as three different types. As a result, 13 honest
probe rows go from export to block compared with main. Five of them are not about insurance at all (FORS, MOT, vehicle tracking).
A two-line refinement, tested below, keeps all 12 new invented blocks and brings honest exports back to main's level (48/66).

## Summary

`_date_subject_unbacked` blocks when `liab_clash` is true: the claim's subject has a "type" word, the date sentences of the passage
have type words, and none of them match. Before this change the type words were only liability types (public, employers, professional,
product). Now "fleet" and "vehicle" count as types too, so the same check fires on:

- claims where "fleet" or "vehicle" is not an insurance type: "Our fleet is FORS Gold accredited until 30 September 2027" against
  "FORS Gold accreditation for all our vehicles, valid to 30 September 2027" now blocks (fleet is not vehicle);
- one motor policy described in other words: "Our fleet insurance expires 31 March 2027" against "Motor vehicle insurance for all
  14 vans, policy expires 31 March 2027" now blocks.

Both export on main. Council tenders often say "fleet", "vehicles" and "motor" for the same thing (FORS, MOT, telematics, motor
insurance), so this is a likely real-world over-block, not a corner case.

The "cyber" word behaves well in its non-insurance sense. Cyber Essentials, "cyber security accreditation", IASME Cyber Assurance and
ISO 27001 rows do not change from main. A Cyber Essentials claim always shares "cyber" with a Cyber Essentials passage, and an
ISO 27001 passage has no type words.

## Probe (reviews/T-376-probe.py, all examples new and invented by the reviewer)

Each row has two versions: `:whole`, where the claim span is the whole sentence, and `:own`, where the span stops before the verb and the quote is the date clause.
Run with `/usr/bin/python3 reviews/T-376-probe.py <backend>` against main's claimcheck.py (copied into a scratch tree with
`git show main:...`) and against the branch's working tree. "Exports" means not blocked.

| Set | Rows | main exports | branch exports | Proposed fix exports |
|---|---|---|---|---|
| Honest | 66 | 48 | 35 (13 export->block flips, 0 block->export) | 48 (0 flips) |
| Invented | 30 | 20 | 8 (12 newly blocked, 0 newly exported) | 8 (same 12 blocked) |

The T-301b round-2 probe (`reviews/T-301b-probe-r2.py`) also changes only the 6 motor, vehicle and cyber vs PL invented rows
(export->block), on both the branch and the proposed fix. No other row changes.

Honest export->block flips on the branch (all export on main):

| Row | Kind |
|---|---|
| fleet_vs_motorvehicle (whole, own) | insurance paraphrase: "fleet insurance" vs "Motor vehicle insurance" |
| vehicle_vs_motoronly (whole, own) | insurance paraphrase: "vehicle insurance" vs "Motor insurance" |
| fleet_vs_motoronly (whole, own) | insurance paraphrase: "fleet insurance" vs "Motor insurance" |
| motor_vs_fleetins:own, vehicle_vs_fleetins:own | insurance paraphrase: "motor/vehicle insurance" vs "Fleet insurance ... the policy expires" |
| fleet_mot_vs_vehicle_mot:whole | **non-insurance**: "fleet MOTs" vs "Vehicle MOTs due" |
| fors_fleet_vs_vehicles:whole | **non-insurance**: FORS Gold, "fleet" vs "vehicles" |
| fors_vehicles_vs_fleet (whole, own) | **non-insurance**: FORS Gold, "vehicles" vs "fleet" |
| tracking_fleet:whole | **non-insurance**: "fleet tracking system" vs "Vehicle tracking ... certificate" |

Several-insurances-in-one-sentence rows (list3_*, listcy_*, veh_pl_same_*, ce_with_pl_*, prod_ce_*) do not change from main. Where
they block, they block on main too, so that is earlier behaviour and not caused by this branch.

Invented rows that still export on both main and the branch (not regressions, see F3): cyber_ins_vs_ce_cert (whole, own) ("cyber
insurance" lent the date of a "Cyber Essentials certificate"), vehicle_ins_vs_fors (whole, own), vehicle_ins_vs_tracking
(whole, own), cyber_ins_vs_pl_in_cepl:whole, fleet_ins_vs_fleet_mot:own.

## Critical issues

### C1. The new type words fire on non-insurance claims, and fleet, motor and vehicle are treated as different types (claimcheck.py:1051, used at 1079, 1089 and 1102)

Why it matters: honest FORS, MOT and telematics claims, and honest motor-insurance paraphrases, that export on main now block (13 of
66 honest rows). The writer then has to reword true statements, and the export gate looks unreliable on the evidence councils most
often ask fleet operators for.

Fix (reviewer-tested on a scratch copy only, no product code edited):

1. Keep `_T301B_LIAB_WORDS` as on main, and add `_T301B_INS_TYPES = "motor fleet vehicle cyber".split()`. These count as types only when
   the claim subject is an insurance claim:
   `liab = {_stem(w) for w in _T301B_LIAB_WORDS + (_T301B_INS_TYPES if "@ins" in _t301b_groups(sub) else [])}`
2. Treat fleet and vehicle as motor when comparing types:
   `_mv = {_stem("fleet"), _stem("vehicle")}; _c = lambda ws: {_stem("motor") if w in _mv else w for w in ws}`, then
   `seg_liab = _c(_t301b_words(" ".join(segs)) & liab)` and
   `liab_clash = bool(want & liab and seg_liab and not _c(want & liab) & seg_liab)`.

Measured effect: honest 48/66 (same as main, 0 flips), invented 8/30 (same as the branch, all 12 new blocks kept), the T-301b r2
probe is the same as the branch, and `test_tender_claimcheck_t376.py` passes 23/23 against the patched copy. On main it fails 11 of 23,
so the new tests do test the change. Add the 13 honest flip rows above to the T-376 test file as honest twins, so the over-block
cannot come back.

## Suggestions

- S1. The name `_T301B_LIAB_WORDS` no longer fits once insurance types are added, and so do `liab` and `liab_clash`. If the words stay
  in one list, rename it to something like `_T301B_TYPE_WORDS`. The trailing comment on line 1051 also runs past 130 characters.
- S2. F2 from T-301b still stands: `liab_clash` does not depend on the loop variables, so compute it once before `for seg`.
- S3. The test docstring says "comma step-back must not lend 'insurance'". It would help to also say that this is the `liab_clash`
  path, so the next reader knows which branch of `_date_subject_unbacked` the tests cover.

## Follow-ups (not blocking this branch, except as noted under C1)

- F1. Apply C1 (insurance-only gating plus the motor/fleet/vehicle synonym class) and add the 13 honest rows as tests.
- F2. Cross-group lending on "cyber": "Our cyber insurance is valid to 1 November 2027" exports against "Cyber Essentials
  certificate valid to 1 November 2027" on both main and the branch, because "cyber" is shared. In the same way, "vehicle insurance"
  borrows a FORS or tracking date because "vehicle" is shared. Suggested rule: when the claim subject is in the @ins group and the date
  clause (after step-back) is in the @cert group only (or has an MOT, FORS or certificate word and no @ins word), block. Probe rows
  cyber_ins_vs_ce_cert, vehicle_ins_vs_fors and vehicle_ins_vs_tracking are ready-made tests.
- F3. Several-insurances lists still block some honest rows on main and the branch (list3_pl:whole, listcy_cyber whole and own,
  listcy_pi:own). These come from earlier rules, not T-376. Worth a look when rule e is next revised.

## Evidence

- `git diff main...p/sme-council-tender-drafting/T-376`: 2 files, +60/-1.
- Probe outputs: main and branch JSON produced in the reviewer's scratch directory. The counts and flip lists above are copied from
  that output.
- `pytest tests/test_tender_claimcheck_t376.py`: branch 23 passed; proposed fix 23 passed; main 11 failed and 12 passed. As
  instructed, the full suite was not run (the lead is running it).

## Re-check 1 (b1b77697): PASS

**What changed.** The diff from 52f202a6 to b1b77697 in `claimcheck.py` makes the same change as the C1 fix I tested:
- `_T301B_LIAB_WORDS` is back to main's list.
- `_T301B_INS_TYPES` is used only when the claim's own groups include `@ins`.
- `_t301b_type_canon` reads fleet and vehicle as motor. It is applied to `seg_liab` and to `want & liab` in `liab_clash`.

Computing the stems lazily inside the helper is correct, because `_stem` is defined later in the module. The only cost is a tiny
recomputation on each call. The `HONEST_C1` tests (13 rows) and `test_type_words_only_for_insurance_claims` match the review rows.
`test_tender_claimcheck_t376.py` gives 37 passed when I run it alone on b1b77697. I did not run the full suite.

**Numbers checked independently.**
- `T-376-probe.py`: honest 48/66 and invented 8/30 exporting. All 96 rows match my scratch-tested fix row for row.
- `T-301b-probe-r2.py`: matches the first cut exactly. The only change from main is the 6 motor, vehicle and cyber vs PL invented rows, which now block.

**New probe: `reviews/T-376-probe-r1.py`.** It has 44 rows, all invented by the reviewer. It covers claims with both @ins and @cert
words, the motor trade vs motor vehicle swap, "vehicles are insured", commercial vehicle insurance, cyber liability vs Cyber
Essentials, and PL plus fleet mixes.

| Set | Rows | main | first cut (52f202a6) | b1b77697 |
|---|---|---|---|---|
| Honest exporting | 20 | 18 | 11 | 18 (0 flips vs main) |
| Invented exporting | 24 | 17 | 8 | 12 (5 newly blocked, 0 newly exported vs main) |

Compared with main, b1b77697 is never worse on either side: no honest row is newly blocked and no invented row is newly exported.
Compared with the first cut, it lets 4 invented rows export again. Both of these export on main as well, so they are not regressions
against main. They are what the first cut caught by over-blocking:
- `fleet_ins_cert_vs_fors` (whole, own): "Our fleet insurance certificate is valid to 30 Sep 2027" against "FORS Gold accreditation for
  all our vehicles, valid to 30 Sep 2027". Fleet is read as vehicle, so the types match and the insurance claim takes the FORS date.
  This is the cross-group gap already logged as follow-up F2.
- `fleet_pl_vs_motor` (whole, own): "Our fleet's public liability insurance expires ..." against a Motor insurance passage. The claim's
  "fleet" matches "motor", so the missing "public" is never checked.

Swaps that still export on all three versions:
- motor trade vs motor vehicle insurance, in both directions. "Trade" is not a type word, and both sides share "motor".
- cyber insurance vs a Cyber Essentials certificate. This is F2.

**New follow-ups (not blocking):**
- F4. When the claim names a liability type (public, employers, professional, product), require that liability type to be among the
  sentence's types. Otherwise a fleet, motor or vehicle word in the same claim can satisfy the check on its own (`fleet_pl_vs_motor`).
  Suggested rule: compare liability types and insurance types as separate sets, and block if either set clashes.
- F5. Optionally add "trade" (motor trade) and "road risks" as motor subtypes. Low value. On main they export as well.
- F2 and F3 from the first review still stand. Fold `fleet_ins_cert_vs_fors` into the F2 tests.
