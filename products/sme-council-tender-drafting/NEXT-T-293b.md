# NEXT: T-293b

State: awaiting reviewer re-check 3 of the branch head (re-check 2 R2-H1, R2-L1 fixed) (p/sme-council-tender-drafting/T-293b). All six causes built, review H1-H4/M1/L1 and re-check 1 (R1-H1, R1-H2, R1-L1) fixed. Full suite 5556 passed, 1 skipped, 16 xfailed, 0 failed. Details: T-293b-build.md.

Then:
1. After reviewer PASS: merge to main (no invented claim that blocks on main may export on the branch).
2. Write a NEW blind sealed set (not T-262p3, not T-293s; author blind to the rules).
3. Move about $0.06 from recording_l3 to sealed_m3 (1.15 -> 1.09, total stays $6.00, reversible), run the live v2 measure on the new set.
4. Target: honest false blocks <= 3/15 and invented drafts still 15/15 blocked. Only then the freeze and scored rerun (T-229).
Verify offline: `bash scripts/test-env.sh`, then `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`.
