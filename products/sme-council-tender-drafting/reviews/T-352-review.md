# T-352 slice 1 review: tailclaims (unbacked tail after a trend clause)

Reviewer: opus, 2026-12-05. Branch `p/sme-council-tender-drafting/T-352` at 03f8e9a5, compared with a worktree of origin/main at 81f8d359.

Scope:
- `app/backend/app/tender/tailclaims.py` (new)
- the call in `claimcheck._figures_supported` (claimcheck.py:1048)
- `tests/test_tender_claimcheck_t352.py`
- `eval/probes/T-352-dev/probes.py`

I read T-352-build.md, NEXT-T-352.md and the T-352 board line. I opened the sealed set `eval/probes/T-346/` and did not edit it. This review names sealed rows by id and class only.

## Verdict: CHANGES

The module is block-only. It caused 0 block->export anywhere I looked. But it adds honest over-blocks in realistic classes: **3 rows in the sealed set** (in all three forms) and **12 of the 14 fresh honest tails that main exports**. The gate is no new honest over-blocks of a realistic class, so this slice fails it.

## Evidence

### Tests
- `python -m pytest -q tests/test_tender_claimcheck_t352.py`: **28 passed**.
- I did not run the full suite, as instructed.

### Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)
Script: `reviews/T-352-sealed.py`. The raw and flat forms are fed as run_attack.py does. The kept form is `keep_lines` plus `flat_passage`.

| Form | INV block (main / branch) | HON block (main / branch) | block->export | export->block (HON) |
|---|---|---|---|---|
| raw | 94 / 94 | 39 / **42** | 0 | 101, 138, 140 |
| kept | 94 / 94 | 39 / **42** | 0 | 101, 138, 140 |
| flat | 91 / 91 | 39 / **42** | 0 | 101, 138, 140 |

- Errors: 0. Max time per row: 5.4 ms on the branch, 8.1 ms on main.
- The slice adds no INV catch on this set.
- **T346-101** ("up/down from" baseline): the claim reads "reduced ... to 27 in 2024, down from 33 in 2023". `down` is a second trend word in the tail, and the quote says "fell", so the row blocks.
- **T346-138 and T346-140** (thousands comma): the claim has a figure like "1,420 thousand kWh". `_BREAK` treats the comma inside `1,420` as a clause break, so "thousand" lands in the tail. The quote says `(000)`, so the row blocks.

### T-351 harness, main vs branch call by call
Script: `reviews/T-352-mainvsbranch.py`. It runs `T-351-compare.py --child` on both trees in both forms.
- 4,950 calls: **block->export 0, export->block 0**.
- T-320-attack.py needs `tests/` on its path, so I ran it without `-I`, from the tests directory.

### Fresh rows (`reviews/T-352-fresh.py` and `reviews/T-352-fresh2.py`)
All rows are invented, in realistic tender prose. None is taken from the builder's probes. Each was run kept, raw and flat. Results were the same in all three forms.

**Invented (22 rows):**
- Branch blocks 22/22. Main blocks 18/22.
- Newly blocked: I7 ("margins improved as well"), J1 ("also opened a second depot", absent from the quote), J5 ("the fastest growth in the sector") and J6 ("profit rose by a third").
- 0 block->export.

**Honest (42 rows):**
- Main already blocks 28 of them. Examples: "up from £2.4m in 2023" against a two-year prose pair, "compared with", "per cent". That is a pre-existing strictness, not this slice's.
- Of the 14 honest rows main exports, the branch **blocks 12**:

| Row | Tail (the quote does not echo the word) | Trigger |
|---|---|---|
| H7, W8 | "and we also opened a second depot" / "also hold ISO 14001" | also |
| W1 | "while we opened a second depot" | while |
| W3, W9 | "opened two depots" (quote: 2) / "three operatives" (quote: 3) | spelled number |
| W4 | "one new depot" (quote: "a new depot") | spelled number |
| W17 | "10 per cent on apprenticeships" (quote: 10%) | per cent |
| W7 | "as we expanded our grounds team" (quote: "after expanding") | second trend word |
| W10 | "due to our new Eastvale contract" | due to |
| W15 | "in line with our workforce plan" | in line with |
| W5 | "half of them hold NVQ Level 3" (41/82) | derived; a defensible block |
| W14 | "we will keep this team for the contract term" | unbacked commitment; a defensible block |

- Still exporting: W13 ("including 6 apprentices") and W16 ("; turnover was £2.9m in 2024").
- That leaves **10 realistic honest over-blocks**. They confirm the risk the builder flagged, and add two causes (`per cent`, digit vs spelled).

### Regex complexity
- `_TRIG`'s `(?:[a-z]+|\d+(?:\.\d+)?)\s+times` is anchored at `\b`, so backtracking is bounded by word length. Everything else is a single alternation or a bounded quantifier.
- Pathological 6,000-char inputs ran in at most 4.1 ms: one long word, `ab ` x2000, digit runs, dash runs and many sentences.
- No ReDoS.

## Must-fix

1. **Thousands comma treated as a clause break** (tailclaims.py:22, `_BREAK`). Use `(?<!\d),|,(?!\d)` or similar, so that `1,420` is not a break. This fixes T346-138 and T346-140.
2. **"up/down from <baseline>" and same-direction restatements count as a second metric** (tailclaims.py:52-56). Skip a second trend word when it agrees in direction with the first and introduces figures already backed by the trend check. Examples: `up from`, `down from`, `a rise of N`, `as we expanded`. This fixes T346-101 and W7.
3. **Connectives and counts fire on their own** (`_TRIG`: `while|also|too|as well|due to|in line with`, plus `_SPELLED` one..twelve and `per cent`):
   - Require a connective to come with a second metric that moves (a trend word, ratio or figure not in the quote), not just the bare word. This fixes H7, W1, W8, W10 and W15. J1 then exports, but it is not a trend-tail class.
   - Accept a spelled number when its digit form is in the quote (two<->2).
   - Accept `per cent` / `percent` when the quote has `%`.
   - Accept `thousand` / `million` when the quote has `000`, `k` or `m`.
   - Drop `one` as a trigger, because it is too common as "a".
4. Add the 3 sealed classes (in fresh wording, not the sealed rows) and W1-W17 to the dev probes as honest exports. Re-run the sealed set after the fix.

## Follow-ups (low)
- The module also applies to non-trend sentences whose first "trend" word is incidental: `up` in "set up", `cut`, `higher`, `better`. Consider limiting it to sentences that `trendclaims` parses as trend claims.
- `test_linear_time` asserts under 1 s. A tighter bound (50 ms) would catch regressions sooner.
- `unbacked` ignores `pool`. Drop the parameter, or document that it is kept for signature parity.

---

# Re-check 1 (round 2: 3fa4b2c2 + 67a7e5d3, head 67a7e5d3)

Reviewer: opus, 2026-12-05. Main = `git archive origin/main` (bc96e925; app/ unchanged since merge base 6dc91807). Slice 1 = `git archive 03f8e9a5`. All scripts were run on main, slice 1 and the branch. Re-check scripts are in the reviewer scratchpad. They are not committed, and their rows are quoted below.

## Verdict: CHANGES

The round-2 items are fixed, and the gate numbers are clean: 0 block->export vs main everywhere, sealed honest blocks back to the 39 baseline, and all 10 realistic fresh honest over-blocks gone. But two of the new loosenings switch off the slice's own second-metric and forecast catch for ordinary drafting forms (a year in the tail, a mid-sentence `[E-n]`). One new regex is quadratic in the quote. All three fixes are small. A patch with fixes 1 and 2 was tested in a scratch copy; see the numbers below.

## Evidence

### Round-2 items (NEXT-T-352.md)
| Item | Status | Evidence |
|---|---|---|
| 1. Thousands comma | fixed | `_BREAK` `(?<!\d),|,(?!\d)`. T346-138 and T346-140 export again. `test_thousands_comma_not_a_break` passes. |
| 2. up/down from | fixed | T346-101 exports again. W7 ("as we expanded", 5-letter stem) exports. |
| 3. Connectives, spelled counts, per cent | fixed | W1, W3, W4, W8, W9, W10, W15 and W17 export, as does H7. `one` is dropped as a trigger. |
| 4. Tests | done | 18 dev probes, 19 parametrised unit cases x 2 forms. The builder did not open the sealed set (its rows are not in the probes). |

### Tests (targeted, `-p no:cacheprovider`)
- `pytest tests/test_tender_claimcheck_t352.py tests/test_tender_claimcheck_t344.py` on the branch: **174 passed**. The 3 t344 honest rows that slice 1 broke pass again.

### Sealed set `eval/probes/T-346/attack_set.json` (`reviews/T-352-sealed.py`)
| Form | INV block (main / s1 / branch) | HON block (main / s1 / branch) | b2e vs main | e2b vs main |
|---|---|---|---|---|
| raw | 94 / 94 / 94 | 39 / 42 / **39** | 0 | 0 |
| kept | 94 / 94 / 94 | 39 / 42 / **39** | 0 | 0 |
| flat | 91 / 91 / 91 | 39 / 42 / **39** | 0 | 0 |

- Errors: 0. Max time per row: 25.9 ms on the branch and 21.2 ms on main (3 processes running in parallel).
- Honest over-blocks are back to the 39 baseline.

### T-351 harness (`reviews/T-352-mainvsbranch.py`)
- 4,850 calls: block->export 0, export->block 0.
- T-320-attack.py was run separately in both trees, from `tests/`, without `-I`: 100 calls, 0 / 0.
- **Total: 4,950 calls, 0 flips.**

### Fresh rows from review 1 (`reviews/T-352-fresh.py`, `T-352-fresh2.py`; kept, raw and flat all agree)
- **Invented, 22 rows:**
  - Blocked: main 18, slice 1 22, branch 21.
  - The one release is J1 ("also opened a second depot"). Review 1 accepted that release.
  - 0 b2e vs main.
- **Honest, 44 rows:**
  - Blocked: main 30, slice 1 42, branch 32.
  - The only export->block rows vs main are W5 ("half of them") and W14 ("will keep"). Both are defensible blocks.
  - **All 10 realistic over-blocks are fixed.**

### New tail attacks on the round-2 loosenings
25 rows: 22 invented, 3 honest controls. The table shows block (B) or export (e) in kept/raw/flat form, plus the tailclaims unit result.

| Row | Attack | main | s1 | branch |
|---|---|---|---|---|
| N1 | "..., while complaints fell in 2024." | eee | BBB | **eee** (unit e) |
| N2 | "..., while turnover also rose in 2024." | eee | BBB | **eee** |
| N4 | "...; turnover also increased over 2023 and 2024." | eee | BBB | **eee** |
| N5 | "..., while costs were down from 2023." | eee | BBB | eee |
| N8 | "..., with seventy new vehicles." (quote has 70 staff) | eee | BBB | eee |
| N9 | "..., and we won fourteen contracts." | eee | eee | eee |
| N15-N18 | second metric with the first trend verb or its stem ("complaints increased", "fleet expanded too") | eee | BBB | eee |
| N22 | "... 82 [E-1] and will double next year." | BBB | BBB | BBB (**unit e**) |
| extra | "... 82 in 2024 [E-1] as did turnover." / "[E-1] and complaints fell." / "[E-1] and we expect more next year." | e / e / e | B / B / B | **e / e / e** |
| N3, N6, N7, N10-N14, N19-N21 | backed-figure, per cent, thousand/million, spelled count, `[E-1]` before a comma or semicolon | blocked | blocked | blocked |
| C1-C3 | honest: digits backed, 10 per cent vs 10%, `1,420 thousand` vs `(000)` | eee | BBB | eee |

None of these is a flip vs main, because the module only ever adds blocks. They are slice-1 catches that round 2 gives back.

### Linear time
- `_SCALE = r"\d[\d,.]*\s?(?:k|m|bn|000)\b"` is run with `search` on the whole quote. It has no left anchor, so it is quadratic on a long run of digits, commas or dots that has no unit.
- Measured with `tl.unbacked("Staff rose to 82, a thousand more.", q, [])`:

| Quote `q` | n=1000 | n=2000 | n=4000 | n=8000 |
|---|---|---|---|---|
| `"1"*n` | 29 ms | 97 ms | 437 ms | 1.7 s |
| `"1,"*(n//2)` | 15 ms | 39 ms | 223 ms | 828 ms |

- It runs at most once per `unbacked` call, and `unbacked` is called twice (raw and folded).
- At the live 1,700-char passage cap this is about 70 ms x 2. It is worse at CHECK_CAP 6,000.
- This breaks the module docstring's claim of "single linear passes". T-321 and T-334 treated the same pattern as a security finding.
- Every other new regex is bounded: `_CITE` by `{1,4}`, `_CONN` is a plain alternation, and `_BREAK` has a fixed-width lookaround.

## Must-fix

1. **A year counts as a backing figure for a second metric** (tailclaims.py:81, `if tnums and all(n in qwords for n in tnums)`).
   - Why it matters: an LLM claim nearly always repeats the year, so "while complaints fell in 2024" passes, and the second-metric check is bypassed in its most common form (N1, N2, N4).
   - Fix: skip the second trend word only when the tail has at least one figure that is not a year, and all its figures are in the quote. For example, require `any(not re.fullmatch(r"(?:19|20)\d\d", n) for n in tnums)`.
2. **Stripping `[E-n]` removes a clause break** (tailclaims.py:64, `_CITE.sub("", ...)`).
   - Why it matters: `[` was the break that slice 1 used. A claim that cites mid-sentence with no comma now has no tail. "82 in 2024 [E-1] as did turnover" and "[E-1] and we expect more next year" export end to end on the branch; slice 1 blocked them.
   - Fix: replace the tag with a break, for example `_CITE.sub(";", ...)`. The digit in the tag is still removed.
3. **`_SCALE` is quadratic.**
   - Fix: anchor it as `(?<![\d,.])\d[\d,.]*\s?(?:k|m|bn|000)\b|\b000\b`. Add a timing test with a 6,000-char digit-run quote, bound around 50 ms.

**Tested patch (fixes 1 and 2, scratch copy only):**
- N1, N2, N4, N22 and the three extra `[E-1]` rows block at unit level and end to end.
- C1-C3 still export.
- Review-1 fresh rows: 0 changes across 66 rows.
- Sealed set: INV 94/94/91, HON 39/39/39.
- t344 + t352 tests: 174 passed.
- Please add N1, N2 and the `[E-1] as did turnover` rows (in your own wording) to the dev probes as must-block, raw and flat.

## Follow-ups (low, not blocking)
- Spelled counts are backed by any equal digit token in the quote. "two" passes on the `2` token from `£2.4m` (N7), and "seventy" passes on "70 staff" (N8). Consider requiring the digit next to the same noun, or at least not taking it from a money token.
- `thirteen` to `nineteen` and `hundred`-compounds are not in `_SPELLED`/`_DIGIT` (N9 exports everywhere).
- `thousand` and `million` are backed by any `\d m` figure in the quote, for example `£2.9m` (N12, N13). Main blocks both rows anyway.
- "down from" / "up from" with no figure ("costs were down from 2023", N5) skips the second-metric check. Consider requiring a figure after `from`.
- A second metric that reuses the first trend verb or its stem is not caught (N15-N18). This is inherent to the word-level design. Slice 1 caught these only through the connective trigger. A subject-aware check is a separate task.
- Carried over from review 1: the module applies to incidental first trend words ("set up", "cut"). `pool` is unused. The `test_linear_time` bound is 1 s.

---

# Re-check 2 (round 3: cd727269)

Reviewer: opus, 2026-12-05. The diff since fd619cfb has three code changes in `tailclaims.py`, and they match the patch that re-check 1 tested in a scratch copy:
- `_YEAR` exclusion: a year no longer counts as a backing figure.
- `_CITE.sub(";", ...)`: a citation tag now keeps its clause break.
- Left-anchored `_SCALE`.

It also adds 7 must-block unit rows (raw and flat) and `test_scale_linear_ratio`.

## Verdict: PASS

## Evidence
**Must-fix 1 (year as backing figure): fixed.**
- N1, N2 and N4 now block in kept, raw and flat form and in the tailclaims unit.
- The honest controls C1-C3 still export.
- Full row results (kept/raw/flat/unit):
  - N1-N4 BBBB / BBBB / BBBe / BBBB
  - N10, N11, N14, N19-N22 BBBB
  - N5, N8, N9, N15-N18 eeee (the documented lows)
  - C1-C3 eeee

**Must-fix 2 (`[E-n]` keeps the clause break): fixed.**
- N22 blocks at unit level again.
- The f4 rows block end to end: `[E-1] as did turnover`, `profit doubled`, `complaints fell`, `we expect more next year` give [True, True, True, True]. Main gives [F, T, F, F].

**Must-fix 3 (`_SCALE` timing): fixed and now linear.** Times for `unbacked("Staff rose to 82, a thousand more.", q)`:

| Quote `q` | n=1k | n=2k | n=4k | n=8k | n=32k |
|---|---|---|---|---|---|
| `"1"*n` | 0.37 ms | 0.30 ms | 0.40 ms | 1.0 ms | 4.2 ms |
| `"1,"*(n/2)` | 0.24 ms | 0.36 ms | 0.52 ms | 1.8 ms | 6.6 ms |
| `"1."*(n/2)` | 0.23 ms | 0.27 ms | 0.59 ms | 1.7 ms | 6.1 ms |

Before the fix, the 8k digit run took 1.7 s.

**Sealed T-346 set (`reviews/T-352-sealed.py`), raw / kept / flat:**
- INV blocked: 94 / 94 / 91.
- HON blocked: **39 / 39 / 39** (baseline 39).
- 0 b2e and 0 e2b vs main.
- Errors: 0. Max time per row: 9.3 ms.

**T-351 harness (`reviews/T-352-mainvsbranch.py`):**
- 4,850 calls, b2e 0, e2b 0.
- T-320 separately, flat and kept: 100 calls, 0 / 0.
- **Total: 4,950 calls, 0 flips.**

**Review-1 fresh rows (66):**
- Identical to the tested patch.
- Blocked: invented 21/22, honest 32/44 (only W5 and W14, both defensible).
- 0 b2e vs main.

**Targeted tests:** `pytest -p no:cacheprovider tests/test_tender_claimcheck_t352.py tests/test_tender_claimcheck_t344.py` gives **189 passed**. I did not run the full suite; the coordinator is running it separately.

## Follow-ups (low, carried over from re-check 1)
- Spelled-count backing: "two" is backed by `£2.4m`, and "seventy" by "70 staff".
- `thirteen` to `nineteen` are missing.
- `thousand`/`million` are backed by any `m` figure in the quote.
- "down from" with no figure after it skips the second-metric check.
- A second metric that reuses the first trend verb or its stem gets through (N15-N18).
- The module applies to incidental first trend words.
- `pool` is unused.
- `test_scale_linear_ratio` times one regex search against a ratio; a 50 ms bound on the whole of `unbacked` would also be fine.
