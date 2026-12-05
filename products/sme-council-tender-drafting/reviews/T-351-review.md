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

## Re-check 1 (round 2, head `da06b307`, against `main` `cd020d25`, app tree identical to merge base `7f7e5962`)

Reviewer, 2026-12-05. **Verdict: PASS.** C1 is closed. I found no new critical issues.

### Round-2 diff
`claimcheck.py` gets a new `_RARE_SEP = [\v\f\x1c\x1d\x1e\x85  ]`. When the text holds any of these, `keep_lines` returns `" ".join(text.split())[:cap]` up front. This is exactly main's string, so trendparse sees one line and allows one body row only. The docstring and T-351-build.md now correct the false "only flattens" claim. The tests add a01-a06, all 8 separators, and 4 honest rows. The compare script `--fresh` now includes a01-a06. The fix is small, correct and easy to reason about: whenever a separator is present, the result is equal to main by construction.

### 1. C1 attack rows and fresh variants (scratchpad `adv2.py`; main's module vs branch kept vs branch flat, quote = flat passage)
- I generated 971 rows. For each of 49 candidate characters, I tried 12 shapes. The characters were every `isspace()` code point below U+3001, Zl/Zp, all C1 controls, `\x1f`, `\x00`, `\x7f`, ZWSP/ZWNJ/ZWJ/WJ, BOM, U+180E and soft hyphen. The shapes were LF+s, s+LF, LF s LF, s alone, s s, LF s s LF, CRLF s CRLF, CR s, s CR, every LF replaced by s, a one-table wrong-direction claim, and an honest one-table row. On top of that I added 39 CR/LF/blank-run mixes (CRCR, LFCR, CRLFCRLF, LF CR LF, CR LF CR, tab/NBSP/ZWSP/BOM/WJ/SHY lines, 5 blank lines, blank lines holding spaces; each over LF, CRLF and CR tables), 92 near-cap rows (prose padding 1560-1714 chars, then a second table after a blank line or U+2029, wrong direction, honest), and 6 rows with blank-run inflation (kept text well over 1,700).
- Result: **a01-a06 now block in the kept form**, and main blocks them too. All rare-separator shapes block. All CR/LF/blank-run mixes and near-cap INV rows block. main→kept export→block: **0**.
- The raw diff shows 80 rows main=block / kept=export. I checked every one. They are all rows I generated with the wrong label: the "gap" is ordinary inline whitespace (space, tab, NBSP, U+1680, U+2000-200A, U+202F, U+205F, U+3000, `\x1f`) or a single LF/CRLF. Those characters do not draw a line break, so the text is one table, and "Vehicles fell to 32 in 2024" is truly backed by `| Vehicles | 40 | 32 |` under the 2023/2024 header. They are honest recoveries, not leaks. **Genuine invented block->export: 0.**
- Fuzz: 40,000 random cases (all `isspace()` chars, CRLF, ZWSP, spoofed `[E-9]`, caps 7/40/1699/1700; 34,751 contained a rare separator). Cut mismatch `flat_passage(keep_lines(t,c)) != " ".join(t.split())[:c]`: **0**. Kept text that holds a newline while the input has a rare separator: **0**. Branch `check_payload` vs main `check_payload`, byte for byte: **0 mismatches**. Linear time: 10,000-char U+2029/`|\n` inputs take about 1 ms.

### 2. Attack scripts and sealed set
- `python3 -I reviews/T-351-compare.py <backend>` covered 21 scripts and **2,475 calls: block->export 0, export->block 0** (rc=0).
- `T-351-compare.py <backend> --fresh` covered 25 rows: **INV/EDGE block->export 0**, HON recovered 4, export->block 0. a01-a06 all give flat=block and kept=block.
- Sealed `eval/probes/T-346/` (155 rows: 94 INV, 61 HON) in the production form. In every form I asserted that `flat_passage(keep_lines(p)) == main flat`.

| form | INV export | HON export |
|---|---|---|
| main (main's module) | 10 | 23 |
| branch kept (production) | 10 | 23 |
| branch flattened | 10 | 23 |

main→kept, flat→kept and main→flat each show **0 block->export and 0 export->block**. The kept results match `baseline_main.csv` row for row (0 diffs). The 10 INV exports (T346-008, 020, 023, 030, 033, 052, 062, 068, 071, 083) are the same as main's and were already there before this change.

### 3. Full backend suite (branch tree, Postgres 16 local, `python -m pytest -n 8`)
**10681 passed, 25 skipped, 50 xfailed, 0 failed** (479 s). `test_tender_claimcheck_t351.py` alone: 161 passed. The t287 timing test that flaked in round 1 passed this time under `-n 8`.

### 4. Suggestions (non-blocking; S1-S4 from round 1 still stand)
- S5. `_ANY_BREAK` (used by `flat_passage`) leaves out `\x1c-\x1e`, while `_RARE_SEP` includes them. This is harmless, because the kept text can never contain them (it is either split-normalised or main's flat form). Add a one-line comment, or align the two sets, so a later edit does not rely on that by accident.
- S6. The fallback works per passage. A single U+2028/2029 anywhere in a 1,700-char passage disables multi-row recovery for the whole passage. This fails closed and is correct, but if the DOCX/PDF extractors emit U+2028 for soft breaks, real-world recovery could be close to zero. Count how often the separators appear in stored evidence before building further slices on T-351 (this goes with S3).

Commands: `git worktree add <wt> origin/p/sme-council-tender-drafting/T-351`. Scripts `adv2.py`, `sealed.py` and `fuzz.py` were in the reviewer's session scratchpad, not committed.
