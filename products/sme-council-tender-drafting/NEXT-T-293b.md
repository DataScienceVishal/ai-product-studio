# NEXT: T-293b

State: awaiting reviewer re-check 7 of the branch head (R2-R6 findings fixed) (p/sme-council-tender-drafting/T-293b). All six causes built, review findings through R6-H1 fixed (empty table cells refuse the rule path; R6-L1 bare figure neighbour qualifies). Full suite 5620 passed, 1 skipped, 16 xfailed, 0 failed. Details: T-293b-build.md.

Then:
1. After reviewer PASS: merge to main (no invented claim that blocks on main may export on the branch).
2. Write a NEW blind sealed set (not T-262p3, not T-293s; author blind to the rules).
3. Move about $0.06 from recording_l3 to sealed_m3 (1.15 -> 1.09, total stays $6.00, reversible), run the live v2 measure on the new set.
4. Target: honest false blocks <= 3/15 and invented drafts still 15/15 blocked. Only then the freeze and scored rerun (T-229).
Verify offline: `bash scripts/test-env.sh`, then `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`.
