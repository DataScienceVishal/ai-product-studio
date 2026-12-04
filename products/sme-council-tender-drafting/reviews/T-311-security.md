# T-311 security re-check (T-309 S3: quadratic strict `_years`)

- **Branch:** p/sme-council-tender-drafting/T-311, head **6cc1e6c0**. The base for "before" is merge-base 919085b5.
- **Verdict: PASS** for S3 scope. `_years`, `_year_ctx`, `_is_year`, `_strip_years` and the new cue helpers are linear, and the
  change matches the old code exactly at 6cc1e6c0.
- **Non-blocking new finding (N1, medium):** the public `apply_rules` entry point is still quadratic on adversarial 30 KB spans,
  through `_near_words` and `_claim_signed`. Both are outside S3. This needs its own board task (see below).
- **Interim head 355307e8 was CHANGES.** A name clash made the checker fail open. 6cc1e6c0 fixes it (details below).

Probe scripts are kept outside the repo, in the reviewer scratch space: `timing.py`, `equiv.py`, `e2e.py`, `e2efuzz.py`, `prof.py`.
"Old" is the claimcheck.py from 919085b5. "New" is the one from 6cc1e6c0. Both were loaded side by side in the venv
/tmp/claude-0/V. Other test suites were running on the host at the same time, so wall-clock times are noisy (about ±50%). The
growth rate is what matters.

## 1. Timings: S3 inputs and adversarial inputs (ms)

Each cell covers one call: `_years` (strict), `_strip_years`, and `_is_year` on every `_NUM` match of the span.

| input | size | old `_years` | new `_years` | old `_is_year` (all) | new `_is_year` (all) |
|---|---|---|---|---|---|
| "&#124; 2025 " repeated | 10 KB | 534 | 3 | 690 | 3 |
| "&#124; 2025 " repeated | 30 KB | 6,228 | 13 | 7,520 | 17 |
| "&#124; 2025 " repeated | 200 KB | ~333 s (T-309) | 141 | n/a | 156 |
| "in 2025 we did 1. " repeated | 10 KB | 417 | 2 | 456 | 2 |
| "in 2025 we did 1. " repeated | 30 KB | 3,683 | 6 | 3,988 | 10 |
| "in 2025 we did 1. " repeated | 200 KB | n/a | 51 | n/a | 90 |
| "2025 " repeated | 30 KB | 9,169 | 22 | 10,572 | 28 |
| "2025/26 " FY chain | 30 KB | 11 | 18 | 2,076 | 21 |
| "2025 / " slash chain | 30 KB | 5 | 10 | 7,929 | 25 |

New code only, 200 KB, all linear (`_years` / `_strip_years` / `_is_year`, in ms):

| input | values (ms) |
|---|---|
| 997 spaces + "2025", repeated | 128 / 168 / 149 |
| 999 "\n" + "2025", repeated (newline is both whitespace and a bound cue) | 154 / 132 / 151 |
| Unicode whitespace (U+2003, U+00A0, U+3000, U+2028) runs + "in 2025" | 30 / 47 / 30 |
| 997 letters + " 2025" | 61 / 78 / 48 |
| "septemberrr…" (900 letters, cue word with `[a-z]*`) + " 2025" | 85 / 55 / 51 |
| "in2025" chain (letters and years) | 121 / 79 / 125 |
| "2025.," chain (punctuation) | 9 / 15 / 141 |
| "2025/" chain | 11 / 14 / 194 |
| "2025 / " chain | 71 / 68 / 270 |
| "2025/26 " chain | 57 / 155 / 140 |
| "in FY 2025/26, " chain | 33 / 71 / 69 |
| "2025" + 500 spaces + "/" + 500 spaces + "26 " | 4 / 4 / 93 |
| 999 "." + " 2025" | 7 / 12 / 10 |
| all spaces + one year | 120 / 109 / 109 |
| all letters + one year | 41 / 61 / 61 |
| all digits | 16 / 17 / 1 |

From 30 KB to 200 KB (6.7 times larger), every function grows 5 to 10 times. That is linear growth. Each walk covers only the
gap since the previous digit, so no input made a walk cover shared text twice. `_NEXT_WORD.match(text, end)` and
`_FY_YY_TAIL.match(text, end)` are anchored at `pos`. This also removes the old `text[end:]` copy for every year.

## 2. Equivalence (the checker is not weakened)

- **Interim head 355307e8 had a regression (fixed in 6cc1e6c0).** The new module-level `_FY_TAIL = re.compile(r"\s*/\s*\d\d(?!\d)")`
  (line 1044) was rebound by the existing `_FY_TAIL` at line 2269, whose parts are all optional and so match anywhere. As a
  result, `_is_year` treated every 19xx/20xx number as a financial-year year. My differential found 26k `_is_year` mismatches in
  120k texts. End to end, invented counts passed. For example, "We employ 2000 staff [E-1]." against "We employ 2000
  contractors and 30 staff." was blocked on base and supported on 355307e8. The same happened for "2000 bins", "2025 trees" and a
  wrong-column "2010 vehicles". 6cc1e6c0 renames the regex to `_FY_YY_TAIL` and adds a duplicate-name test.
- **At 6cc1e6c0:**
  - **Helper and function differential, old vs new:** 4 seeds × 40,000 random texts. The alphabet covered cue words,
    months, FY forms, "/", Unicode whitespace (U+00A0, U+2003, U+3000, U+2028, U+0085, U+001C), "ſ", the Kelvin sign
    (U+212A), "é", "_", digits and punctuation. Compared at every position: `_year_word_cue`, `_year_bound_cue` and
    `_fy_head_before` against the old full-prefix searches. Also compared on each text: `_years` (strict and loose; spans and
    groups), `_strip_years`, and `_is_year` on all `_NUM` matches (about 405k calls). **0 diffs.**
  - **End-to-end differential:** `apply_rules` was run on 3,000 random claims against 4 passages (prose, an FY table, cue-heavy
    text, £ and %), with old and new verdicts and reasons compared. **0 diffs.** The 7 hand cases above now match base. 5 of
    them block.
  - **Scan for remaining name clashes:** an AST scan of module-level names finds only `_FF_SHAPES`. It is defined twice on
    purpose and was already like that on base. None of the new names collide.
  - **Tests:** test_tender_claimcheck_t311/t245/t246 give 219 passed, 1 xfailed.
- **Reasoning check:** `_CUE_LETTER` `(?i)[a-z]` uses the same case-folding as the cue regex, so "ſ" and the Kelvin sign are
  walked over in the same way. The order of the walk (strip ",", then ".") reverses the regex's `\.?,?`. The extra character
  in front keeps `\b` exact. In the bound cue, `^` can only match the whole prefix when it is all whitespace, which the tail keeps.

## 3. Public entry point and the slowest remaining function (N1, not S3, not a blocker for T-311)

`apply_rules` was run on one 30 KB claim span (new code, under load):

| span | old (base) | new 6cc1e6c0 |
|---|---|---|
| "&#124; 2025 " | 74 ms | 122 ms |
| "in 2025 we did 1. " | n/a | 373 ms |
| "2025 / " chain | 25,966 ms | 15,095 ms |
| "2025 " repeated | 51,781 ms | 41,298 ms |

Profile of "2025 " at 10 KB (3.7 s total):
- `_near_words` takes 2.5 s: `re.split(sep, text[:m.start()])` splits the whole prefix for every figure.
- `_claim_signed` takes about 0.75 s, through `_signed_cells_only` and `_counts_ok_in`: it runs a `$`-anchored `re.search` on
  `m.string[:m.start()]`.

Both are O(n) for each figure, so O(n²) for each span. `_column_fit`'s `re.search(r"\d\s*/\s*$", s[:m.start()])` has the same
shape but costs little. The S3 fix removed the `_years` share. These paths remain, and one 30 KB draft of "2025 2025 …" still
burns about 40 s of CPU.

**Recommendation (new board task, medium):**
- Apply the same bounded-tail approach to `_near_words`: take the last split piece by scanning back to the previous separator.
- Apply it to `_claim_signed` as well: check only the tail of the last few characters.
- Or cap the claim span or figure count before the rules run. One example: refuse or fail closed on more than about 200
  figures in a span.

Reachability is the same as in S3: a user-edited draft of up to 30,000 characters, or a model that returns the whole draft as
one span. The attacker is an authenticated tenant, and the cost is CPU time on a worker.
