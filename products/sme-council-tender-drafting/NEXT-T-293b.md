# NEXT: T-293b

State: awaiting reviewer re-check 8 of the branch head (R2-R7 findings fixed: R7-H1 glued nil values refuse the rule path, R7-L1 bracketed or quoted bare figure qualifies) (p/sme-council-tender-drafting/T-293b). All six causes built. Full suite 5660 passed, 1 skipped, 16 xfailed, 0 failed. Details: T-293b-build.md.

Then:
1. After reviewer PASS: merge to main (no invented claim that blocks on main may export on the branch).
2. Write a NEW blind sealed set (not T-262p3, not T-293s; author blind to the rules).
3. Move about $0.06 from recording_l3 to sealed_m3 (1.15 -> 1.09, total stays $6.00, reversible), run the live v2 measure on the new set.
4. Target: honest false blocks <= 3/15 and invented drafts still 15/15 blocked. Only then the freeze and scored rerun (T-229).
Verify offline: `bash scripts/test-env.sh`, then `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`.
