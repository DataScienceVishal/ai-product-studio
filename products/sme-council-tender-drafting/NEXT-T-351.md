# NEXT: T-351 (line breaks in live_passages)

Branch `p/sme-council-tender-drafting/T-351`, cut from main (includes T-346 slice A). Build note: `T-351-build.md`.

State: BUILT, not reviewed. Rules still read one-line passages; only `trendparse` reads the line-keeping text.
Remaining: reviewer code review; sealed `eval/probes/T-346/` run by the reviewer (kept vs flattened vs main; builder did not open it); full suite on the merged tree; merge.
Gate: reviewer PASS, 0 INV block->export on the sealed set in the new production form, suite green on the exact merged tree.
Not changed: draft.py's prompt input; eval harnesses `run_m3.py` / `t340_live.py` still build flat passages by hand (they match main's production form, not the new one; `eval/run.py` goes through `check_draft` and so uses the new form).
