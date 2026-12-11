# T-376 slice F2/F4/F5 build

Branch p/sme-council-tender-drafting/T-376-f2f4 (from origin/main). Code: `_date_subject_unbacked` in app/backend/app/tender/claimcheck.py
(+ helpers `_t301b_ins_clause`, `_t301b_trade`, `_t301b_type_clash`). Offline, no model calls.

- F2: when the claim holds an insurance word (@ins), the clause that backs the date must itself hold an insurance word or liability/indemnity
  (cyber insurance vs Cyber Essentials, vehicle insurance vs FORS or tracking).
- F4: liability types and insurance types compared as separate sets; a claim liability type must be among the sentence's liability types
  (fleet's public liability vs Motor insurance blocks). Computed once before `for seg` (also closes S2).
- F5: motor trade / road risks vs motor vehicle / fleet blocks in both directions; bare "motor insurance" is not blocked either way.

## Probe numbers (exporting; main -> now)
| Probe | invented | honest |
|---|---|---|
| reviews/T-376-probe.py | 8/30 -> 1/30 | 48/66 -> 48/66 |
| reviews/T-376-probe-r1.py | 12/24 -> 2/24 | 18/20 -> 18/20 |
| reviews/T-301b-probe-r2.py | 1/42 -> 1/42 | 14/16 -> 14/16 |
| reviews/T-376-probe-f2f4.py (new, 44 inv + 40 hon) | 26/44 -> 2/44 | 39/40 -> 39/40 |

0 honest rows newly blocked, 0 invented rows newly exported, on all four probes. (The 1 honest f2f4 block, cyber_ce_cert:own, blocks on main too.)

Still exporting (left): `cyber_ins_vs_pl_in_cepl:whole`, `fleet_ins_vs_fors_in_fors_ins` (passage holds both a FORS clause and a
"fleet insurance renews <date>" clause on the same date, so the date is legitimately backed by an insurance clause), `cyber_pl_pl` (contrived).

## Tests
app/backend/tests/test_tender_claimcheck_t376_f2f4.py: invented blocks and honest twins (whole and own placements); the blocking rows fail on main.

## Fix after first full suite
The first cut keyed F2 on any @ins word, so "The policy was approved on ..." (t245/t246, 8 tests) blocked. F2 now triggers only on
insurance/insured/indemnity, or policy/cover next to an insurance or liability type. Probe numbers above are after this fix.

## Full suite
Tested sha e1cc6f2f: `pytest -q -n 3` in app/backend, exit 0, 0 FAILED lines; progress dots 13277 passed, 56 skipped, 31 xfail (the quiet config prints no summary line, counts from the dot rows).

## Round 2 (reviewer C1-C3, S5)
Code: claimcheck.py, 4f480fcf. Offline.
- C1: `_t301b_trade` is now a phrase regex on raw text (`motor trade(r|rs)`, `traders' combined/road risks`, `road risk(s)`), applied to the claim subject and to each same-date segment. A bare "trade" ("trade association", "trade body", "trade credit") no longer counts.
- C2: the F4 liability-vs-insurance clash still runs on the union of the same-date segments. The F5 motor-trade branches are per segment: a vehicle/fleet claim is blocked only when some segment is motor trade and every segment carrying a motor/fleet/vehicle type is motor trade; a motor-trade claim is blocked only when it has motor-typed segments and none is motor trade.
- C3: `_T301B_INS_CLAUSE` gains insurer(s), underwriter(s), underwritten, premium, broker. Table rows: `_t301b_hdr_ins(quote, pool)` finds the `|` block holding the quote row and reads its first (header) row; if that holds an insurance-clause word the F2 clause test passes (`hdr_ins` argument of `_date_subject_unbacked`, both callers). Also an in-function header flag for newline-split hay.
- S5: the F5 comment now sits above `_T301B_TRADE`.
- Known limits: flattened tables (`| |` with no newline) do not get the header; a header holding "Policy" lends insurance to any row under it. The `:own` placements of fleet_ins_table, cyber_ins_table, fleet_ins_noins_word block on main too (claim head holds no date) and are skipped like cyber_ce_cert:own. S1-S4 not done (follow-ups).
- Tests (test_tender_claimcheck_t376_f2f4.py): honest rows fleet_ins_trade_assoc, vehicle_ins_mt_mv, trade_ins_mt_mv, fleet_ins_table, cyber_ins_table, fleet_ins_noins_word; invented control cyber_ins_cert_table (header without insurance word still blocks).

| Probe (exporting, main -> round 2) | invented | honest | honest newly blocked vs main | invented newly exported vs a3546c55 |
|---|---|---|---|---|
| T-376-probe.py | 8 -> 1 /30 | 48 -> 48 /66 | 0 | 0 |
| T-376-probe-r1.py | 12 -> 2 /24 | 18 -> 18 /20 | 0 | 0 |
| T-301b-probe-r2.py | 1 -> 1 /42 | 14 -> 14 /16 | 0 | 0 |
| T-376-probe-f2f4.py | 26 -> 2 /44 | 39 -> 39 /40 | 0 | 0 |
| reviews/T-376-f2f4-review-probe.py | 27 -> 11 /34 | 28 -> 28 /36 (a3546c55: 21) | 0 (a3546c55 blocked 7 of the honest rows main exports) | 0 |

Full suite on 4f480fcf: `pytest -q -n 3` in app/backend, exit 0, 0 FAILED; progress dots 13282 passed, 59 skipped, 31 xfail (quiet config prints no summary line).

## Round 3 (re-check 1, C4)
`_T301B_TRADE` tightened: "motor trade(r)(s)" is not motor trade when followed by specialist, broker, association, body/bodies, federation, garage, customer, market or expert; "road risk(s)" is not when followed by management, assessment, training, review, audit, consult*, support or service. Tests: honest `fleet_road_risk_mgmt` (whole) and `fleet_mt_broker` (whole and own); `fleet_road_risk_mgmt:own` is skipped (blocks on main, claim head holds no date).
Probes (exporting main -> now): T-376-probe inv 8->1/30, hon 48->48/66; r1 12->2/24, 18->18/20; T-301b-r2 1->1/42, 14->14/16; f2f4 26->2/44, 39->39/40; review-probe 27->11/34, 28->28/36; recheck1-probe 31->13/40, 27->27/40. Honest newly blocked vs main: 0 on all six (recheck1 honest was 24, now 27).
Invented newly exported vs a3546c55: 0 on the first five; 10 on recheck1-probe (the reviewer's F-a / broker / premium follow-ups from round 2: cyber_ins_ce_then_ins_table, cert_table_then_ins_table, ins_table_then_cert_table, across_passages, vs_policy_register, 11nov_substring, ce_premium_support x2, ce_via_broker x2). All 10 also export on main; unchanged by round 3.
Suite: `pytest -q -n 3`, exit 0, 0 FAILED; dots 13285 passed, 60 skipped, 31 xfail.

## Round 4 (re-check 2, C5)
General fix: in `_date_subject_unbacked`, a date segment that holds fleet/fleets/vehicle(s)/van(s) is not read as motor trade (`_T301B_FLEETWORD`); "insurer(s)" added to the motor-trade lookahead. Test: honest `fleet_mt_insurer` (whole; own skipped, blocks on main).
Seven probes: honest newly blocked vs main 0 on all; nothing exports that main blocks. Honest exports unchanged (recheck2: 15->15/20; invented 20->0/20; recheck1 invented 31->10/40, the same 10 round-2 follow-ups).
Suite: `pytest -q -n 3`, exit 0, 0 FAILED; dots 13286 passed, 61 skipped, 31 xfail.
