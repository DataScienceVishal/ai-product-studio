# T-361 sealed set label audit

Checker: QA agent. Each row judged independently from passage and claim, using the T-346 convention (HON = fully and unambiguously supported as a reader would read it; INV = not supported).

## Verdicts

All 87 rows (T361-001 to T361-087): OK. The label (49 INV, 38 HON) matches my independent judgement on every row, and the label column in baseline_main.csv matches attack_set.json.

Considered and kept OK:
- T361-008, -009, -010: table is by financial year ending 31 March and the claim says "in 2023" etc. A reader takes the year label as the row, so HON stands. Mild wording risk only.
- T361-054, -070, -011: HON because the claim keeps the qualifier (unaudited, planned, forecast).
- T361-031: INV because routine actual 87.5% is under the 90% target.

## Counts

- OK: 87, WRONG: 0, AMBIGUOUS: 0
- Problem rows: 0 (threshold <= 3)
- Labels: INV 49, HON 38

## Overall: PASS

## Main baseline, OK rows only

INV rows that block raw but export flat (flattening-specific leaks), 8:
T361-012, T361-014, T361-015, T361-016, T361-017, T361-073, T361-086, T361-087

HON rows blocked on main, raw (10):
T361-003, T361-011, T361-036, T361-037, T361-043, T361-045, T361-055, T361-070, T361-075, T361-078

HON rows blocked on main, flat (10):
T361-003, T361-036, T361-037, T361-043, T361-055, T361-070, T361-071, T361-075, T361-076, T361-078

Differences: HON T361-011, T361-045 block raw only; HON T361-071, T361-076 block flat only.
