# T-293f build note: run_m3 report tooling

Branch `p/sme-council-tender-drafting/T-293f`. No model calls, $0.

## Changes (`eval/run_m3.py`)
1. `report --probes` no longer defaults to the T-262p3 file. If omitted, `infer_probes_path` matches the results folder name to `eval/probes/<SET>/probes.json` ignoring case and dashes (`results/t293u` -> `probes/T-293u`; a `dry` folder uses its parent; no `--out` means the default `t262p3` folder, so old behaviour is unchanged). No match: exit with "cannot infer ... pass --probes". `run` keeps its default (it is always given an explicit set for new sets).
2. `report` returns exit 2 with a stderr message listing result ids that are not in the probe map (any spec), before printing anything.
3. `on_seeded` floor. If the blocked text contains the whole seeded span it always counts (so 1-2 token seeds such as `£4.82m`, `140 employees` still work; the live probe sets have four such seeds). If the blocked text is only a piece of the seeded span, it must contain a digit (a figure, year or code that is itself the seeded error, e.g. the blocked "2024/25" in S293U-28) or have at least 3 tokens or at least 50% of the seeded tokens. The first version lacked the digit rule and wrongly turned S293U-28 into a miss (reviewer CHANGES). Chosen over a symmetric floor because a symmetric one would reject legitimate catches of short seeds inside a sentence. Word-only short pieces of a long seeded sentence are rejected.
4. `run --dry --out DIR` check (HURDLES 2026-12-02 / T-301-dry): already fixed on main (`results_dir` puts dry rows in `DIR/dry`; tests `test_dry_with_explicit_out_writes_under_out_dry_only` and `test_live_run_after_dry_run_same_out_is_not_skipped`). No change.

## Regenerated `eval/results/t293u/report.txt`
`python -m eval.run_m3 report --specs v2 --out eval/results/t293u` (probes inferred): block-catch 15/15 = 1.0, caught on the seeded span 15/15 = 1.0 (S293U-28 counts through the digit rule), false-block 8/15 = 0.5333 (includes the S293U-08 error row). Only v2 results exist in that folder.

## Tests (`app/backend/tests/test_tender_run_m3.py`, 6 new)
missing ids fail (exit 2, ids named), inference from folder name (and dry folder, default set), unknown folder fails clearly, floor rejects word-only pieces ("councils", "across the"), accepts "2024/25" and the full sentence and a 6-token piece, short seed inside a long sentence accepted.

## Suite
`cd app/backend && python -m pytest -o addopts="" -n auto -q` (Python 3.13): 8132 passed, 1 skipped, 16 xfailed, 5 warnings in 746.99s. No failures, no flakes.

## Replay (no count change from main)
v2/v3 on-seeded: t262p3 17/18 and 18/18, t293s v2 15/15, t293t v2 15/15, t293u v2 15/15; block-catch and false-block unchanged.
