# NEXT: T-293b

State (run 9ea0, 2026-12-02): built the fail-closed ALLOWLIST for cover/label lines (R8-H1) in `_unit_is_bare_clause` (claimcheck.py, called from `_clause_backed`); the R5-R7 denylist is removed from the unit path (`_dash_like` stays only for neighbour qualification). Allowlist: after removing the clause, before = optional 'We (also )?hold', after = optional final '.', no tabs. Differential (rebuilt harness, not committed): recorded 5009 inputs: main-block/branch-export 27, all honest (26 prior + 1 new honest control), 0 invented; prev(8dc6fe22)-block/branch-export 0; prev-export/branch-block 69, all nil/junk shapes (0 honest newly blocked). Fresh grid 2100: main-block/branch-export 54, all honest controls, 0 invented; prev-block/branch-export 0. Suite: 5706 pass 1 skip 16 xfail 0 fail. Next = reviewer re-check 9 (see git log for the sha). Then the steps below.

Then:
1. After reviewer PASS: merge to main (no invented claim that blocks on main may export on the branch).
2. Write a NEW blind sealed set (not T-262p3, not T-293s; author blind to the rules).
3. Move about $0.06 from recording_l3 to sealed_m3 (1.15 -> 1.09, total stays $6.00, reversible), run the live v2 measure on the new set.
4. Target: honest false blocks <= 3/15 and invented drafts still 15/15 blocked. Only then the freeze and scored rerun (T-229).
Verify offline: `bash scripts/test-env.sh`, then `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`.
