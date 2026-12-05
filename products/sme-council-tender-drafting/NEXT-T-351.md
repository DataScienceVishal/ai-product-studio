# NEXT: T-351 (line breaks in live_passages)

Branch `p/sme-council-tender-drafting/T-351`, cut from main (includes T-346 slice A). Build note: `T-351-build.md`.

State: ROUND 2 applied (review C1 fixed), awaiting re-review. Round 1 was BUILT, reviewed CHANGES. Rules still read one-line passages; only `trendparse` reads the line-keeping text.
Remaining: reviewer code review; sealed `eval/probes/T-346/` run by the reviewer (kept vs flattened vs main; builder did not open it); full suite on the merged tree; merge.
Gate: reviewer PASS, 0 INV block->export on the sealed set in the new production form, suite green on the exact merged tree.
Not changed: draft.py's prompt input; eval harnesses `run_m3.py` / `t340_live.py` still build flat passages by hand (they match main's production form, not the new one; `eval/run.py` goes through `check_draft` and so uses the new form).

## Round 2 (review C1)
Done: `keep_lines` returns main's flat form if the text holds any of `\v \f \x1c \x1d \x1e \x85 U+2028 U+2029`; docstring and T-351-build.md corrected; rows a01-a06 (and 4 honest rows) added to tests and to `--fresh`.
Results: t351 file 161 passed; full backend suite (-n 8) 10681 passed, 25 skipped, 50 xfailed, 0 failed (t287 linear test passed under parallel and alone); compare over all scripts 2475 calls b2e=0 e2b=0; `--fresh` 25 rows: INV block->export 0, HON recovered 4, export->block 0.
Remaining: re-review, merge. Suggestions S1-S4 not done.
