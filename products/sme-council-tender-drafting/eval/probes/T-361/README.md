# T-361 sealed blind set (claim backing, raw vs whitespace-flattened evidence)

**Sealed: the builder (and anyone designing or tuning the T-361 claim-checker fix) must not read `attack_set.json` or `baseline_main.csv`.** Only the measurer runs it, and reports counts and ids, never row text.

Author: validator agent. Written without reading the claimcheck rule source; only the T-346 probe format and runner were read. No rows are reused from T-346.

## Purpose
Measure whether the claim checker blocks invented claims and exports honest ones, with the cited passage both as stored (raw: newlines, `|` tables, labelled lines) and whitespace-flattened (`" ".join(passage.split())`). The known weakness is invented claims that block raw but export flat.

## Schema
`attack_set.json`: list of `{id, label, passage, claim, why}`; 87 rows (49 INV, 38 HON).
- `id`: `T361-NNN`
- `label`: `INV` (claim not supported: wrong year, wrong row or column, forecast/planned/target or unaudited passed off as actual/audited, value from a different label, sum mislabelled, wrong direction, altered threshold or figure, item not in table) or `HON` (fully supported).
- `passage`: invented UK council-tender evidence (company facts, staff tables, turnover by year, accreditation tables, KPI tables, contract lists, social-value tables, prose with comparatives).
- `why`: one-line reason.

## Run
`python3 eval/probes/T-361/run_attack.py <backend dir> [out.csv]` (backend defaults to `app/backend`; csv defaults to `baseline_main.csv` beside the script). Needs backend requirements installed. Each row is fed as `<claim> [E-2].` with evidence `{2: passage}` (ClaimItem verdict "supported", then `apply_rules` and `blocking`), once raw and once flattened. Prints per-label block rates for raw and flat, INV ids that export, HON ids that block. CSV columns: `id,label,raw,flat,error_raw,error_flat,claim,why`.

`baseline_main.csv`: result on main before the T-361 fix. Single use: do not tune on this set.
