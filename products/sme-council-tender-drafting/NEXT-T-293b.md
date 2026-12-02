# NEXT: T-293b

State (run 9ea0, 2026-12-02T10:00Z): re-check 8 CHANGES at 8dc6fe22 (reviews/T-293b-review.md 'Re-check 8'): R8-H1 bracketed/quoted nil glued to a label ('PLC:(-).', 'PLC:()', "PLC:''", 'PLC:%', 'PLC:(£-)') exports. Decision (DECISIONS.md, run 9ea0): stop patching the denylist. Narrow _clause_backed for cover/label lines to an ALLOWLIST, fail closed: the line backs the claim only when the remainder after removing the clause is an optional 'We (also )?hold ' plus an optional final '.'; anything else falls back to the model verdict or blocks. Keep every R1-R8 test (they must still block); re-measure honest cost on the differential harness; then reviewer re-check 9. Suite at 8dc6fe22: 5660 pass 1 skip 16 xfail 0 fail.

Then:
1. After reviewer PASS: merge to main (no invented claim that blocks on main may export on the branch).
2. Write a NEW blind sealed set (not T-262p3, not T-293s; author blind to the rules).
3. Move about $0.06 from recording_l3 to sealed_m3 (1.15 -> 1.09, total stays $6.00, reversible), run the live v2 measure on the new set.
4. Target: honest false blocks <= 3/15 and invented drafts still 15/15 blocked. Only then the freeze and scored rerun (T-229).
Verify offline: `bash scripts/test-env.sh`, then `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`.
