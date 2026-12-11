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
