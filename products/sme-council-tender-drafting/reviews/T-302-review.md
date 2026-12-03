# T-302 review: a signed table cell fails closed

**Branch:** `p/sme-council-tender-drafting/T-302` at c6ed169c, base origin/main a644304d (the app tree on origin/main a7930a5b is identical to the base).
**Verdict: CHANGES** (one small fix, below). Main is safe from this branch: it adds no new export path. But it leaves the T-302 hole open for the most common prose shape, an em or en dash used as punctuation before the figure.

## Summary

The diff adds `_SIGN`, `_claim_signed`, `_signed_cell` and a `_signed_cells_only` guard in `figures_supported`. It also makes `_bare_cell`, `_missing_in_context` and `_counts_ok_in` skip a signed whole cell when the claim figure is unsigned. Cell-side sign detection is correct for hyphen-minus, U+2212, en dash, em dash and plus, both leading and trailing, with or without a space, and with `%`. `2024-25`, `QMS-07`, `12-30` and `12 – 30` cells are not read as signed cells. The regression in r8 65-66 is closed. The remaining problem is on the claim side: `_claim_signed` counts any sign that follows whitespace, even with a space between the sign and the digits, so a dash used as punctuation makes the claim figure "signed". A signed claim figure is allowed to match the signed cell.

## Evidence

- New tests: `tests/test_tender_claimcheck_t302.py` gives **41 passed**.
- Full product suite (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""` in `app/backend`, branch c6ed169c): **8173 passed, 1 skipped, 16 xfailed, 0 failed** (761 s). This matches the builder.
- T-293d attack scripts, origin/main worktree vs branch worktree, both placements:
  - `T-293d-attack.py` (38 rows), `-r1` (63), `-r2` (66), `-r3` (37), `-r4` (90), `-r5` (85), `-r6` (124), `-r7` (104) and `-r10` (38): identical.
  - `-r8` (183): rows 166-169 flip.
  - `-r9` (66): rows 42, 53, 54, 59 and 60 flip.
  - All 9 flips are NOREF controls going from export to block (gains). **0 INV/EDGE rows go from block to export.** This matches the builder.
- New probe `reviews/T-302-probe.py` (116 rows: 11 cell shapes x 9 claim shapes, 5 `%`/`£` rows and 12 honest rows), main vs branch:
  - **0 invented rows block on main and export on the branch.**
  - 34 rows block on the branch and export on main. 30 of them are invented rows (gains). The other 4 are honest rows that now over-block (see S1).

## Critical issue

**C1. `_claim_signed` reads a spaced dash as a sign, so the hole stays open for dash-punctuated prose.** `app/backend/app/tender/claimcheck.py:1174-1177`, regex `(?:^|[\s(])(?:{_SIGN}|minus)\s*$`.
These invented rows export on both main and the branch. The claim figure is 30 and the only source 30 is a signed staff cell (`-30`, `– 30`, `−30`, `—30`, `+30`, `30-` or `30 –`):
- `Eastvale — 30 staff — is our largest site [E-2].`
- `Eastvale employs 12 – 30 staff [E-2].`
- `Eastvale employs 12 - 30 staff [E-2].`
- `Eastvale has a team of - 30 staff [E-2].`

That is 24 rows (4 claims x 6 cells), each exporting in both placements A and B. An em dash used as a parenthesis before a figure is everyday LLM prose. A spaced en dash between two figures (`12 – 30`) is a range, not a minus. Both are the bug T-302 was raised to fix ("a signed cell accepted as the unsigned figure"), reached through the claim side.

**Fix:** a symbol sign counts only when it sits directly against the digits. The word `minus` may still be followed by a space:
```python
pre = m.string[:m.start()]
return re.search(rf"(?:^|[\s(]){_SIGN}$", pre) is not None or re.search(r"(?:^|[\s(])minus\s+$", pre, re.I) is not None
```
Verified by monkeypatching the branch:
- All 24 rows above block.
- `test_tender_claimcheck_t302.py` still gives 41 passed.
- `Week -30`, `Week −30`, `Week –30`, `(-30)` and `minus 30` still match a `-30` cell.
- No other probe row changes.

Please add the four claim shapes above as tests and rerun the full suite and the attack scripts. I did not run the full suite with the patch.

## Suggestions (not blocking)

- **S1, over-blocking, acceptable fail-closed.** These honest claims now block where main exported:
  - `employs 30+ staff` and `employs over 30 staff` against a `| 30+ |` cell. `30+` usually means "30 or more" in tender tables.
  - `staffing rose by 30` against `| +30 |`, and `staffing fell by 30` against `| -30 |`.

  A follow-up could treat a trailing `+` as "at least" and let change words (`rose/increased by`, `fell/decreased by`) match a cell with the matching sign.
- **S2, pre-existing, unchanged.** An accounting-negative cell `(30)` and a tolerance cell `±30` still back `employs 30 staff` (exports on both). `(30)` is common in finance tables, so consider adding it to `_signed_cell`.
- **S3.** `_signed_cells_only` skips `£` claim figures (`m.group(1)`) and `£` source figures. `£30` against `-£30` happens to block on both trees, and against `£-30` it exports on both. Worth a test either way.
- **S4.** `_signed_cells_only` joins quote, evidence and passages with `" | "`. That creates an artificial cell edge at each join. It is harmless now, because a passage would have to start or end with a bare signed figure, but a comment saying so would help.

## Re-check 1 (head f862e06f, code fix 2655d1dd)

**Verdict: PASS.** C1 is fixed. The change cannot open a new export path, and a wider probe found none.

**Why it cannot open exports.** `_claim_signed` is used in 3 places: `_signed_cells_only`, `_missing_in_context` (l.859) and `_counts_ok_in` (l.913), plus `_bare_cell`. In every one of them, `True` is the permissive answer: a signed claim figure may match a signed cell. The new predicate is a strict subset of the old one. A symbol sign now needs `{_SIGN}$` where the old regex took `{_SIGN}\s*$`, and `minus` now needs `minus\s+` where the old one took `minus\s*`. So no claim that was blocked before can export now.

**Evidence**
- `tests/test_tender_claimcheck_t302.py`: **82 passed**.
- Full suite in my worktree (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`): **8214 passed, 1 skipped, 16 xfailed, 0 failed** (772 s). The builder's single failure did not recur.
- `test_tender_claimcheck_t287.py::test_code_scan_still_linear` is a timing flake and has nothing to do with this branch:
  - It asserts a wall-clock ratio `t(8000)/t(4000) < 3` on `_blank_present_codes`. That function calls none of the functions T-302 changed.
  - Run alone 3 times on each tree: the branch passed 3/3, and **origin/main failed 1/3**.
- Extended probe: 2497 rows, A and B placements. The claim shapes were sign in {`-`, U+2212, U+2013, U+2014, `+`, U+2012, U+2010, U+FE63, U+FF0D} x gap in {none, space, NBSP, thin, narrow NBSP, hair, tab, ZWSP} x {`employs S30`, `Eastvale S 30`, `12 S 30`}, plus `(-30)`, `(- 30)`, `minus30`, `minus NBSP 30`, `--30` and `-- 30`. The cells were the 7 original signed cells plus `- 30`, `− 30`, `– NBSP 30` and `- thin 30`. I ran main, the pre-fix branch c6ed169c and the head.
  - **main block -> head export: 0.** **pre-fix block -> head export: 0.** Gains: 2394 rows vs main and 1023 vs pre-fix.
  - A spaced sign blocks with every gap type. NBSP, thin, narrow, hair and tab all count as `\s`. With ZWSP the sign no longer touches the digits, so the figure reads as unsigned and the row blocks. `Eastvale—30` (a letter before the dash) blocks.
  - 93 rows still export. 8 are the out-of-scope `±30` / `(30)` / `-£30` / `£-30` cells, which behave the same on main. The other 85 are claims whose sign touches the digits (`-30`, `−30`, `–30`, `—30`, `+30`, `(-30)`, `: -30`, `minus NBSP 30`) against a signed cell. That is the intended design.
- T-293d attacks, main vs head, all 11 scripts: the same 9 NOREF flips as before (r8 rows 165-168, r9 rows 41, 52, 53, 58, 59). **0 block -> export.**

**Follow-ups (not blocking; each exports on main too, and on the pre-fix branch)**
- **F1, asymmetric spacing.** `Eastvale employs 12 –30 staff` and `12 -30 staff` read as signed, so they match a `-30` cell. These are sloppy ranges. `Eastvale —30 staff` also reads as signed. Possible fix: do not treat a sign as the figure's own when the token before the space is a number.
- **F2, polarity.** A signed claim matches a signed cell of the opposite sign: `+30` matches `| -30 |`, and `-30` matches `| +30 |`. Compare the sign classes (minus-like vs `+`).
- **F3.** `±30`, `(30)` and `-£30` / `£-30` cells (S2 and S3 above) are still open.
