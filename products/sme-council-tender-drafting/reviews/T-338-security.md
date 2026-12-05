# T-338 security gate: FY-style years in `_prior_cmp_conflict`

**Verdict: PASS.** No blocking items. Branch `p/sme-council-tender-drafting/T-338`, code commit c64a00bd (head 9161bb82 adds only the build note), compared with origin/main 9120fe9e. The app diff touches only `app/backend/app/tender/claimcheck.py` (+31/-7). The other change is the new test file.

## 1. ReDoS and cost: PASS (regex worst 2.9 ms, full route worst 0.33 s, bar < 1 s)

**Structure.** The new "to" lookup is `(?i)\s*(?:(?:in|during|for|fy|and|&|to)\s*)*?to\s+(?=£?\d)`. It is nested, but it cannot backtrack badly:
- Every group iteration must use a non-empty literal token.
- The tokens are distinct literals. No token is a prefix of another at the same position ("fy" and "for" split on the second letter).
- Whitespace can only belong to the `\s*` that comes straight before it.

So each position has one parse, and a failed match costs O(n). It is called with `re.match` (anchored), once per cue, and cues are capped at `_COVER_FIG_CAP` = 20.

`_YEAR_LIST` is anchored (`^`). Its quantifiers are bounded (`\W{0,3}`, optional groups), and it runs on a 40-character `tail`. `_FY_SHORT` has no nesting.

**Timings.** I used about 30 KB inputs against the new "to" regex directly, and also ran them through `_YEAR_LIST` and `_FY_SHORT`. Inputs tried:
- `in to and fy ` repeated
- `to ` repeated, `toto…`, `andto…`, `fy to ` repeated, `& ` repeated
- `to` followed by 30k spaces and then `x`
- `in`/`to` with 50-space runs
- the same words separated by NBSP, U+3000, U+202F/U+2003, or tab/newline/VT
- `to £` repeated, and `to ` repeated ending in `£x`

Results:
- Worst for the "to" regex: **2.5 ms** (`to` + 30k spaces + `x`, no match).
- Worst for any of the three regexes: 2.9 ms.

Full `apply_rules` + `blocking` on both trees: 8 crafted claims (about 30 KB each) × 3 quotes. The quotes were an FY24 table, an FY24 prose quote, and a 990-row FY table.

| | Branch | Main |
|---|---|---|
| Worst | 0.329 s (`in　to　` x5000 / prose) | 0.285 s (same case) |
| `in to and fy` x2300 | 0.18 to 0.20 s | 0.15 to 0.17 s |
| `FY24 and ` x3000 | 0.05 to 0.12 s | 0.07 to 0.12 s |

Overhead from the extra pass: the fy2 pass runs only when `_FY_SHORT` matches, and it at most doubles the cost of the T-333 rule. It is measured within noise of main.

Script: `/tmp/claude-0/-home-user-ai-product-studio/4741fc93-dea7-5c0f-864c-1521116d3b86/scratchpad/s338/redos.py`.

## 2. No main BLOCK now exports: PASS

**Structural argument.**
- `_prior_cmp_conflict` returns True if the unchanged-logic first pass returns True. The fy2 pass can only add a True.
- Inside `_prior_cmp_conflict1`:
  - The new `_YEAR_LIST` check only ever returns True.
  - The widened "to" lookup is a superset of main's language: it adds case-insensitivity, `fy`/`and`/`&`/`to` tokens and optional spaces. Because it is lazy and anchored, wherever main's pattern matched it ends at the same `to\s+` and so finds the same Y.
  - Finding Y where main found none can only lead to `return True` or the next cue. The function never returns False early.
- Exceptions from the new code propagate to `apply_rules_guarded`, which blocks the whole draft (unchanged from T-333).

**Differential grid.** Full `apply_rules` on both trees, 11,088 rows:
- 21 label styles: FY2024, FY 2024, FY24, FY 24, F.Y. 2024, F.Y.24, 2024–25, 2024—25, FY24/25, FY2024/25, FY'24, FY-24, fy24, FY+NBSP+24, FY+U+202F+2024, 2024/25, 2024-25, 2024, FY2024-25, FY 2024–25, FY24-25.
- 11 invented claims: wrong direction (rose/fell), swapped years, down-from (both value orders), X dated to the current year, year lists, year ranges, "fell from X to Y in C", reversed "rose from Y in C to X".
- 16 mutations: plain, bold X, backtick X, bold year, italic year, ZW in `from`, Cyrillic `о` in `from`, Cyrillic in the direction word, ZW in the year, ZW in `FY`, Greek `Υ` in `FY`, fullwidth `ＦＹ`, fullwidth digits, NBSP around `in`, upper case, soft hyphen in the year.
- 3 quote shapes: table, prose, newline rows.

Results:

| Change, main to branch | Rows |
|---|---|
| Block to export | **0** |
| Export to block | 891 |
| Exceptions | 0 |

Rows that export on the branch but not on main: 0. Script: `.../scratchpad/s338/grid.py`. Outputs: `sec-t338.json` and `sec-main.json` in the same folder.

T-338 and T-333 test files on the branch: **181 passed** (24 s). The full suite was not rerun, as instructed; the build note records 9634 passed.

## 3. Bypasses that still export: all pre-existing (same result on main), follow-up, not blocking

4,832 of the 11,088 invented rows still export on the branch. Every one also exports on main.

**a. Plain text, no tricks, in four FY spellings** (most important; the model could plausibly produce these). Spellings: `FY24/25`, `FY-24`, `F.Y.24`, `FY24-25`. Against a table in the same style, the following export on both trees:
- `Turnover rose from £3.82m in FY-24 to £3.41m in FY-25 [E-2].` (wrong direction)
- `Turnover in FY25/26 was £3.82m, up from £3.41m in FY25/26 [E-2].` (X dated to the wrong year)

Swapped years, year lists and ranges export the same way: 21 to 27 rows per style, across all three quote shapes.

Cause: `_FY_SHORT` excludes a following `/` or `-` and needs `FY` straight before the digits, and `_strip_years`/`_year_keys` do not read these forms. The leftover `FY-`/`F.Y.` then stops the "to" lookup, so Y is not found and the cue is skipped.

These spellings do block: `FY2024`, `FY 2024`, `FY24`, `FY 24`, `fy24`, `F.Y. 2024`, `2024–25`, `2024—25`, `FY2024/25`, `FY 2024–25`, `FY'24`, NBSP/U+202F variants, and `2024/25`.

**b. Markdown emphasis** (already reported in T-333 §residual 1, still open). In every style:
- `**£3.41m**` or a backtick around X: `Turnover in FY2025 was £3.82m, down from **£3.41m** in FY2024` exports.
- `**FY2025**` or `_2024_` around a year: `Turnover rose from £3.41m in **FY2025** to £3.82m in **FY2024**` exports.

**c. Zero-width and homoglyph characters** (T-333 residual 2, still open). These export where the plain form blocks: ZW or Cyrillic in `from`, Cyrillic `о`/`е`/`р` in the direction word (`dоwn from`), and ZW/Greek `Υ`/fullwidth `ＦＹ` inside `FY`.

ZW or soft hyphen inside the year digits mostly still blocks (198 exports vs 539 for ZW in `from`).

**Recommended follow-up (one board task).**
- Before the cue scan, fold the span with the existing NFKC + Cf-strip + confusable fold and strip `*`, `_` and backticks.
- Widen `_FY_SHORT`/`_year_keys` to read `FY-24`, `F.Y.24`, `FY24/25`, `FY24-25`.
- Fail closed when a `from X in <something year-like>` tail leaves an unparsed `FY`/`F.Y.` token.

## 4. Exceptions, secrets, I/O: PASS

- No new `try`/`except`, and the grid raised 0 exceptions.
- The diff adds no file, network or subprocess I/O, no logging and no environment reads.
- A `git diff origin/main` scan for key, token, secret, password, private-key, AKIA and `sk-` patterns, and for new I/O imports, found 0 hits.

**Verdict: PASS.** The change only tightens the rule, and its cost is linear. The remaining bypasses are pre-existing and belong in a follow-up board task (§3).
