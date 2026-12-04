# NEXT T-229 L4 (freeze prepared, no live run)

Done: L4 freeze prepared on branch p/sme-council-tender-drafting/T-229-l4-freeze (run.py phases L4E2-L4E4 gated, L3E2-L3E4 closed, budget group scored_l4, EVAL.md amendment 2026-12-04, tests). No model call, no spend.

Left (decision needed before any live L4 run): the preflight worst case for L4 is $1.92 (1.00 + 0.66 + 0.26) but only $1.076 is left in the whole $6.00 (ledger spent $4.924), and scored_l4 is $0.90. preflight_scored therefore refuses even L4E2 alone (worst $1.00). L3 spent $0.5825 on the same three phases. Options for the Studio Lead: (a) lower the reserve (a smaller worst-case for the L4 phases, since scored phases cap at the headroom-0 output cap, or run phases one at a time with the others marked complete); (b) free the slack of other closed groups (about $0.16: tuning, scored, recording, tuning_v3/v32/v34/v35, sealed_m3) to reach $1.00+; (c) accept a Q-19 total raise. Whichever is chosen is a budget.json + ledger.py APPROVED_GROUPS + tests change plus a dated EVAL.md note.

Verify: `cd products/sme-council-tender-drafting && python -m eval.run config` and `python -c "from eval import run; print(run.current_freeze_problems())"` (expect []); dry `python -m eval.run L4E2` needs the seeded local DB.
