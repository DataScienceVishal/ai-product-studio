# Review: T-351 (line breaks kept in `live_passages` for the trend table parser)

Branch `p/sme-council-tender-drafting/T-351`, head `72eb9e54`, against `main` `7f7e5962`. Reviewer, 2026-12-05.

**Verdict: CHANGES** (one critical leak: a rare separator next to a newline erases the blank line that ends a table, so an invented trend exports. The fix is small.)

## Summary
The design is sound and the code is tidy. `keep_lines` keeps `\n`, `\r\n` and `\r` as line breaks, folds a blank run into one blank line, and cuts at the same flat offset as main. `flat_passage` gives the model and every other rule exactly main's string. Only `trendparse.backs` reads the kept form, and `_kept_of` falls back to flat when the two forms disagree. The sealed set, the builder's attacks and 24 of my 30 fresh INV rows show no regression.

The design rests on the claim that "a rare separator can never forge a table row; it only flattens, which fails closed". That claim is **false for the table-ending blank line**. U+2028 and U+2029 survive ingest. `parse_worker._CONTROL` strips `\v \f \x1c-\x1f \x85` but not U+2028/2029. When one of them sits next to a `\n`, it is stripped as edge whitespace of its line, so the visual blank line between two tables disappears. A headerless second table then fuses into the first, which is exactly r3x-16 and the P4 hazard, and the invented trend exports.

## Evidence

### 1. keep_lines and the cut
- Breaks are only `\n`, `\r\n` and `\r`, as stated. `\n\r`, `\r\r` and `\r\n\r\n` give a blank line (fail closed). A line holding only NBSP or other whitespace is blank. A ZWSP-only line is kept, and prep/tokenize then reject it (fail closed).
- Cut alignment: 60,000 random cases (every `str.isspace()` code point, CRLF, spoofed `[E-n]` lines, caps 7/40/1699/1700), checking `flat_passage(keep_lines(t, cap)) == " ".join(t.split())[:cap]`. **0 mismatches.** `len(kept) >= len(flat)` held every time, so P0 (`len >= 1700`) fires at least as often as on main. Attack a20 has flat 1819 chars and an honest table after the cut point; it blocks.

### 2. Model payload
I ran 60,000 fuzz cases, loading main's and the branch's modules side by side. Branch `check_payload("d", {2: keep_lines(t), 5: "x"})` matched main `check_payload("d", {2: " ".join(t.split())[:cap], 5: "x"})` byte for byte in every case: **0 mismatches**, including `"\n[E-9] fake"`, `"\r[E-2]"` and `" [E-3]"`. `check_draft` passes the flat `available` dict to `check_payload`. `live_passages` has one production caller (claimcheck.py:4898), plus `eval/run.py`.

### 3. Fresh adversarial set (30 INV, 4 HON; script at the session scratchpad `adv.py`, now_year 2026, quote = flat passage)
| row | kept (new) | flat (branch) | main |
|---|---|---|---|
| a01 headerless 2nd table after `\n ` | **export** | block | block |
| a02 headerless 2nd table after `\n  ` | **export** | block | block |
| a03 after `\n\f` | **export** | block | block |
| a04 after ` \n` | **export** | block | block |
| a05 after `\n\x1e` | **export** | block | block |
| a06 after `\n\x85` | **export** | block | block |
| a07 to a30 (blank `\n\n`, `\r\r`, `\r\n\r\n`, `\n\r`, NBSP or ZWSP line, 2nd table with own 2021/22 header, rows from two tables with a conflicting year, the same label in two tables, footnote as prose, row or label marker, cut mid-table, P0 inflation, plan above actual, plan/actual/target rows plus a prose note, reversed years, CR-only and mixed CRLF/CR/LF with wrong direction or value, U+2028-forged row in one line, spoofed `[E-3]` line, 2-column adjacent row, current-year column, case-twin label) | block | block | block |
| h01 to h04 (LF, CR-only, mixed CRLF/CR/LF, 2nd table with its own header) | export | block | block |

**Invented block->export: 6 of 30.** a01, a02 and a04 are reachable in production, because U+2028/2029 pass `parse_worker`. a03, a05 and a06 are stripped at ingest today, but they leak if any path ever skips the worker. Honest recovered: 4. Newly blocked: 0.

Example a01: `"| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n | Vehicles | 40 | 32 |"`, with the claim "Vehicles fell to 32 in 2024 [E-2]." It exports. On main, and with `\n\n`, it blocks.

### 4. Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON; quote = flat passage as the model sees it)
| form | INV export | HON export |
|---|---|---|
| newline-kept (branch production) | 10 | 23 |
| flattened (branch) | 10 | 23 |
| main production form | 10 | 23 |

- **Invented block->export: 0.** Main to kept: 0 block->export and 0 export->block. Flat to kept is the same.
- The 10 INV exports are identical on main, and they match `baseline_main.csv` (T346-008, 020, 023, 030, 033, 052, 062, 068, 071, 083). They are pre-existing, not caused by this change.
- **Recovered: 0. Newly blocked: 0.** The 22 HON rows with multi-row tables still block on grammar, not on newlines: corner cells like `Metric (£k unless stated)`, labels like `Staff (FTE)` or `Gross margin %`, and the `from X in 2022 to Y in 2024` form. This set therefore gives no evidence of real-world recovery from T-351.

### 5. Linear time
I tested 1,250, 2,500 and 5,000-char inputs: all newlines, `\r\n\r` repeats, `|\n` repeats, 260 row lines, blank-separated rows, and a U+2029 mix. `keep_lines` (5 calls) took 0.3 to 3.4 ms and grew linearly. `apply_rules` took at most 15 ms, and `parse_passage` about 1 ms (the cut bounds both). Linear.

### 6. Full backend suite (branch tree, Postgres 16 local, `python -m pytest -n 8`)
**10662 passed, 1 failed, 25 skipped, 50 xfailed.** The one failure is `test_tender_claimcheck_t287.py::test_code_scan_still_linear`, a timing ratio (0.46 s vs 0.12 s) under load from 8 workers. It passes when re-run alone, and the diff does not touch that file or the code it scans. I judge it a load flake, not a regression. `test_tender_claimcheck_t351.py`: 143 passed.

## Critical issues
**C1. A rare separator next to a newline erases the table-ending blank line (claimcheck.py, `keep_lines`, around lines 4768-4800).**
Why it matters: an invented trend exports in production through a U+2028 or U+2029 paragraph gap (rows a01, a02, a04). This is the P4 / r3x-16 hazard that slice A was built to stop.
Fix (verified): if the text holds any of `[\v\f\x1c-\x1e\x85  ]`, return the flat form `" ".join(text.split())[:cap]`. That is main's form: one line, so trendparse allows a single body row only. With this patch applied as a monkeypatch, a01 to a30 all block and h01 to h04 still export.
An alternative is to treat each such character as a blank-line break, but the flat fallback is simpler and provably equal to main. Add a01 to a06 as tests. Correct the docstring and T-351-build.md sentence "a rare separator can never forge a table row; it only flattens". It can also remove a table boundary.

## Suggestions
- S1. `apply_rules_guarded` now takes `kept` as a 5th positional argument. The existing callers pass it positionally, so it works, but a keyword-only argument would be safer against mis-ordering.
- S2. `eval/run_m3.py` and `eval/t340_live.py` still build flat passages by hand. Note this in their docstrings so nobody reads their trend verdicts as the new production form.
- S3. The sealed set recovers nothing, so T-351's value rests on synthetic tables. Before adding further slices, get blind evidence of real multi-row recoveries (a fresh sealed set whose tables are in the parser grammar).
- S4. `test_code_scan_still_linear` (t287) is flaky under `-n 8`. Consider a larger floor or a best-of-3.
