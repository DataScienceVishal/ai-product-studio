# T-293c differential harness (reviewer, re-check 1)

Committed so later re-checks rerun the same thing. Offline: it never calls a model and spends nothing.

```
bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh /some/empty/dir          # base = origin/main
```

What it does:
1. `recorder.py` (pytest plugin) records every distinct `apply_rules` input of this tree's `tests/test_tender_claimcheck*.py`.
2. `gen_cases.py` builds `cases.jsonl`: `grid` (T-293s, T-262p3, T-293t drafts x recorded live claims and synthetic labels; these
   sets are SPENT, replay only, never tune), `rows` (`rows.json` x the 6 placements), `slice2` (`slice2_cases.py`), `recorded`.
3. `run_tree.py` runs `apply_rules` + `blocking` on main and on this tree, `compare.py` prints the flips.

Bar: 0 rows marked INVENTED in the `m-blk/b-exp` column. `recorded` rows are `?`: judge each flip by hand.
`rows.json` FRESH is the re-check 1 adversarial set; add new shapes there (never remove one that blocked on main).
