# T-346 blind sealed attack set (trend-claim backing)

Author: QA agent. Written blind to the T-304/T-346 design, build notes, reviews and the claimcheck trend-rule source. Only the probe file format and the way T-347-variants.py feeds a row to the checker were read.

`attack_set.json`: list of `{id, label, passage, claim, why}`; 155 rows (94 INV, 61 HON). INV = invented or mis-backed trend/comparison (wrong direction, swapped or absent years, other metric/row/column, plan or forecast as actual, footnote figure, restated vs original, percent vs absolute, unit mismatch, invented third year, doubled/tripled, H1/YTD as full year). HON = fully backed trend claims in many phrasings. Passages use invented firms and figures.

`run_attack.py <backend dir> [out.csv]`: feeds each row as the one-sentence draft `<claim> [E-2].` with evidence `{2: passage}` (ClaimItem verdict "supported", then `apply_rules` and `blocking`). Prints per-label block/export counts and the INV ids that export; writes a per-row CSV. Needs the backend dependencies (requirements.txt) installed.

`baseline_main.csv`: result on the main tree before any trend recovery. Single use: do not tune on this set.
