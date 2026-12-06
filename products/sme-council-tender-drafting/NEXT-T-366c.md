# T-366c: what is done and what remains

Done (branch p/sme-council-tender-drafting/T-366c, code in app/backend/app/tender/trendclaims.py):
- `_clause_pick()` (round 2: walks LEFT TO RIGHT, first non-adjunct clause with heads, else clause 0; so a mid-sentence absolute like "budget permitting" / "the budget being tight" is never the subject, r08b/r08f + honest twins s16): an isolated verb ("Budget aside, staff, remarkably, doubled") skips adjunct clauses (opening with a preposition, conjunction,
  relative pronoun, like/unlike/not/except..., ending in aside/too, or a lone -ly adverb) to the nearest subject clause (j03; also j01).
- Dashes (hyphen with spaces, en, em, --) are parentheticals exactly like commas (j04).
- `_heads()`: only the first content segment plus the PP directly after it count, not a chain: "in line with budget" no longer names budget (j05).
- Relative clauses (that/which/who/whom/whose) are cut off the subject (j06, also comma-wrapped).
- 'twice as many' / 'N times': subject = clause right before the phrase + the noun phrase after it, cut at the first verb/aux ("staff were funded from
  the budget" = staff). If the clause before has no content ("there were"), earlier adjuncts never count (i11, i24, j12).
- Row label modifiers before the head word ("Agency staff") must appear in the claim's subject phrase (i18). `_row_matches(label, subj, words)`.
- 'since/from/in/... + year' time adjuncts are stripped from the subject, so k01 "Since 2021 staff in the depots doubled" exports.
- Tests: tests/test_tender_claimcheck_t366c.py (each must-block with an honest twin, raw and flat).

Remaining / known gaps (all fail-closed or pre-existing, none newly opened):
- Reverse modifier case: claim "Agency staff numbers doubled" still matches a bare "Staff" row (claim has the extra modifier). Not in the reviewer list.
- j07 "During 2022 staff numbers in the budget line doubled" still exports at the raw trendclaims level (blocked later by another rule in apply_rules, as on main);
  the first PP head is admitted by design ("Staff in the depots", "Calls to the helpline").
- Flat multi-row tables are still unread (as on main), so honest multi-row twins skip in flat form.
- h03 'Staffing' vs 'Staff', h16/h17 (factor 3, '3 times as high') block on main and on the branch.

Verify (needs Postgres: pg_ctlcluster 16 main start; role studio/studio):
  cd app/backend && python3 -m pytest tests/test_tender_claimcheck_t366c.py tests/test_tender_claimcheck_t366b.py tests/test_tender_claimcheck_t366.py tests/test_tender_claimcheck_t357.py tests/test_tender_claimcheck_t350.py
  python3 -I reviews/T-366b-probe.py app/backend   (run on main and branch, diff the JSON)

Round 2 note: `_heads` `part is not text` left as is: `text` is never the casefolded string, so the test is always true (harmless); not changed to avoid behaviour drift.

## Round 3 (reviewer's required fix)
- `_clause_pick` walk is nearest-first again (`reversed(clauses[:-1])`), as in round 1.
- `_skippable` now also skips absolute phrases: clauses ending in permitting / allowing / willing / wise / notwithstanding / "or not" / "and all", or containing "being". r08..r08h all block (raw/flat/apply); honest s16/s16f export.
- Ambiguity fails closed: if two or more non-skippable candidate subject clauses with DIFFERENT head sets stand before the verb ("Budget, staff, remarkably, doubled", "Budget, staff - remarkably - doubled", "Despite cuts, budget, staff, remarkably, doubled"), `_clause_pick` returns an empty subject and the caller blocks. Honest twins of that shape (e.g. l12 / l14 on a table where staff really doubled) therefore block too; this is deliberate.
- Tests: new must-blocks l01, l14, l15 (SB), r08g/or-not/and-all/notwithstanding, plus a fail-closed twin and l09_ok, raw and flat in `test_case`, and a new `test_apply_rules_path` through `claimcheck.apply_rules`. With the fix reverted to round 2 the new l01/l14/l15 (raw + apply) and l09_ok fail.
- Probes vs main (origin/main 2e315fa5): T-366c-probe 90 rows, INV block->export 0, honest export->block 0; T-366b-probe 70 rows, 0 / 0; T-366c-probe2 36 rows, invented block->export 0. probe2 export->block vs main: 20 raw+apply entries on 10 rows; the SB ones are the leading-noun claims where staff did not double (correctly blocked now), the honest ones are l12 SB2 and l14 SB2 (ambiguity, fail closed).
- Targeted T-366 group (c, b, base, t357, t350) on the committed tree: 447 passed, 37 skipped, exit 0. The FULL backend suite was NOT run to completion on round 3 (stopped at the hand-off, it was ~99% through with no failures seen); it runs after the reviewer re-check.
