# NEXT: T-350 slice 1 round 2 (branch p/sme-council-tender-drafting/T-350)

Round 2 done (see T-350-build.md "Round 2"): reviewer fixes 1-7 and S1 implemented; F1-F22 raw+flat tests with honest twins; t350/t346/t304 777 passed; harness 2,475 calls 0 block->export, 0 export->block.

NOT DONE: full backend suite on this head (started, killed at 17% because the shared machine was at load 19; no failures seen up to there). Run `python -m pytest -n 8 -rA` from app/backend.

Remaining:
1. Reviewer re-check: F-rows (own fresh variants), sealed `eval/probes/T-346/` raw and flat (main vs branch; expect T346-062 now blocks, T346-103 now exports, 0 INV block->export), harness.
2. On PASS: merge onto main, full suite on the merged tree, then slice 2 (030 plan-as-delivered, 033 wrong FY column, 052 restatement, 068 '000 unit dropped); optional S2 polarity list.
