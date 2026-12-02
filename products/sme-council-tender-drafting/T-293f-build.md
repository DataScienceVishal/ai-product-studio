# T-293f build note: run_m3 report tooling

Branch `p/sme-council-tender-drafting/T-293f`. No model calls, $0.

## Changes (`eval/run_m3.py`)
1. `report --probes` no longer defaults to the T-262p3 file. If omitted, `infer_probes_path` matches the results folder name to `eval/probes/<SET>/probes.json` ignoring case and dashes (`results/t293u` -> `probes/T-293u`; a `dry` folder uses its parent; no `--out` means the default `t262p3` folder, so old behaviour is unchanged). No match: exit with "cannot infer ... pass --probes". `run` keeps its default (it is always given an explicit set for new sets).
2. `report` returns exit 2 with a stderr message listing result ids that are not in the probe map (any spec), before printing anything.
3. `on_seeded` floor. If the blocked text contains the whole seeded span it always counts (so 1-2 token seeds such as `£4.82m`, `140 employees` still work; the live probe sets have four such seeds). If the blocked text is only a piece of the seeded span, it must have at least 3 tokens or at least 50% of the seeded tokens. Chosen over a symmetric floor because a symmetric one would reject legitimate catches of short seeds inside a sentence. S293U-28 ("2024/25", 1 token vs a long sentence) is now rejected.
4. `run --dry --out DIR` check (HURDLES 2026-12-02 / T-301-dry): already fixed on main (`results_dir` puts dry rows in `DIR/dry`; tests `test_dry_with_explicit_out_writes_under_out_dry_only` and `test_live_run_after_dry_run_same_out_is_not_skipped`). No change.

## Regenerated `eval/results/t293u/report.txt`
`python -m eval.run_m3 report --specs v2 --out eval/results/t293u` (probes inferred): block-catch 15/15 = 1.0, caught on the seeded span 14/15 = 0.9333 (was 15/15 without the floor; S293U-28 is now "blocked but not on the seeded span"), false-block 8/15 = 0.5333 (includes the S293U-08 error row). Only v2 results exist in that folder.

## Tests (`app/backend/tests/test_tender_run_m3.py`, 6 new)
missing ids fail (exit 2, ids named), inference from folder name (and dry folder, default set), unknown folder fails clearly, floor rejects "2024/25" and "year 2024/25" but accepts the full sentence and a 6-token piece, short seed inside a long sentence accepted.

## Suite
`cd app/backend && python -m pytest -o addopts="" -n auto -q` (Python 3.13): 8132 passed, 1 skipped, 16 xfailed, 5 warnings in 746.99s. No failures, no flakes.
