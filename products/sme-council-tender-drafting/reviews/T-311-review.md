# T-311 code review: linear year cues in strict `_years` (T-309 security S3)

- Branch: `p/sme-council-tender-drafting/T-311`
- Reviewed head: `91e00a34`. The code is the same as `6cc1e6c0`; `91e00a34` only adds `reviews/T-311-security.md`. The first head, `355307e8`, was also reviewed (see C1).
- Reviewer verdict: **PASS** (on `6cc1e6c0` / `91e00a34`)

## Summary

The change replaces three full-prefix `$`-anchored searches with helpers: `_year_word_cue`, `_year_bound_cue` and `_fy_head_before`. Each helper walks back over only the characters a match could span, then runs the same regex on that short tail. It also replaces `re.match(..., text[end:])` with a precompiled `pattern.match(text, end)`. I proved the new code gives the same results as the old code for every input (argument below). An adversarial differential check (about 49M probes) found no mismatches. The work over a span is now linear. The new tests count work, not wall-clock time, and fail on the old code.

## Critical issues

**C1 (first head `355307e8`, FIXED in `6cc1e6c0`): name clash changed rule results.**
The first head added a module-level `_FY_TAIL = re.compile(r"\s*/\s*\d\d(?!\d)")` near line 1044. The module already binds `_FY_TAIL` at line ~2269 to `(?i)(?:\s+(?:...year|period))?\s*,?\s*`, which can match an empty string. `_is_year` looks up the global name when it runs, so it got the later regex. That made `fy` always True, so `_is_year` returned True for every 19xx/20xx count. My check script printed this:

```
'We have 2000 bins'              2000 new True old False
'We emptied 2025 bins last week' 2025 new True old False
'Our 2000 staff'                 2000 new True old False
```

So `_counts_ok_in` and `_figures_backed` skipped those counts. This is a fail-open in the claim checker, and `tests/test_tender_claimcheck_t245.py::test_reviewer_false_passes_flag` failed. Commit `6cc1e6c0` renames it to `_FY_YY_TAIL` and adds `test_no_module_level_name_defined_twice`. I scanned every module-level `def`, `class`, `Assign` and `AnnAssign` with AST. The only other name bound twice is `_FF_SHAPES` (lines 2956 and 2968). It is already on main and rebinds on purpose (it rewrites itself from its own earlier value), so it is not a clash. None of the nine new names collide with anything.

There are no open critical issues at the reviewed head.

## Equivalence argument (old full-prefix search vs new tail search)

**`_year_word_cue`** (pattern `(?i)\b(?:cue|month[a-z]*)\.?,?\s*$`)
- After the cue word, a match can only contain an optional `.`, an optional `,`, then whitespace to the end. The walk takes these off from the right: all `\s` first (the same `\s` class as the regex), then one `,`, then one `.`. Since the regex fixes the order `.` before `,`, this split is unique. `in,.` and `in .` fail in both versions.
- Every cue character is a letter that `(?i)[a-z]` accepts. `_CUE_LETTER` is exactly that class with the same flags, so U+017F, U+212A, U+0130 and U+0131 are treated the same by the walk and by the literal alternatives. An exhaustive test over every code point confirmed this.
- Every character in that letter run is `\w`, so `\b` can only hold at the start of the run. The tail starts one character earlier, at `i-1`, so `\b` at `i` sees the real preceding character. Example: `éin` and `1in` fail in both versions.
- A match cannot start at `i-1`: that character is not a cue letter, otherwise the walk would have taken it. So reading `\b` at the start of the tail string can never differ.
- The tail has the same end as the full prefix, so `$`, including "before a final `\n`", behaves the same.

**`_year_bound_cue`** (pattern `(?:^|[|(\[;\n]\s*|[.!?]\s+)$`)
- The walk strips the trailing whitespace. If `i == 0` (the prefix is empty or all whitespace), the tail is the whole prefix, so the result is the same.
- Otherwise `text[i-1]` is not whitespace. Any match must start with punctuation at `i-1`, or with a `\n` inside the whitespace run, and both are inside the tail.
- `^` only allows a match when the prefix is empty or `"\n"`. A tail that starts with a non-whitespace character matches neither, so the `^` alternative cannot give a false match.

**`_fy_head_before`** (pattern `(?:19|20)\d\d\s*/\s*$`)
- The walk goes back over whitespace, one `/`, then whitespace. A match must have exactly 4 characters (Unicode `\d` included) directly before that, so the tail `text[i-4:]` holds every match.
- When there is no `/`, the walk does not take the branch. The tail is a suffix of the prefix and the pattern has no look-behind context, so a tail match is always an old match, and no `/` means no old match.

**`_NEXT_WORD.match(text, end)` and `_FY_YY_TAIL.match(text, pos)` vs slicing:** neither pattern uses `^`, `\b` or look-behind, so `pattern.match(s, pos)` gives the same result as matching `s[pos:]`.

## Evidence

All commands were run from `app/backend` with `/tmp/claude-0/V/bin/python`. The check scripts were in reviewer scratch space and were not committed.

1. **Differential check, `diff2.py`, seeds 1 and 2:**
   - (a) Every Unicode code point (1,112,064 of them) was inserted into 15 templates around the cue, punctuation, `/` and digit positions, then checked at 2 or 3 split points each: **47,818,753 probes, 0 mismatches**.
   - (b) Random strings of up to 16 tokens, checked at every split point. The tokens included `ſ`, `K` (Kelvin), `İ`, `ı`, `é`, Arabic-Indic digits, NBSP, U+2028, U+0085, `\x1c`, `\x0b`, `\r`, `\n`, `.,;|([!?/`, cue words in mixed case, and `ſince`: **about 1,077,000 probes per seed, 0 mismatches**.
   - (c) Whole `_years(strict)` and `_is_year` compared with verbatim copies of the old code on random claim-like spans: **about 117,600 probes per seed, 0 mismatches**.
2. **Work count (`work.py`)**, using the same counter method as the T-311 test (characters given to the cue regexes plus walk steps):

   | Unit | Version | Work at 10k / 40k chars | Ratio | `_years` time at 40k |
   |---|---|---|---|---|
   | `"in 2025 we did 1. "` | old | 5,537,790 / 88,844,448 | 16.0 (quadratic) | 7.15 s |
   | `"in 2025 we did 1. "` | new | 7,213 / 28,884 | 4.0 (linear) | 0.011 s |
   | `"\| 2025 "` | old | 14,270,004 / 228,531,430 | 16.0 | 11.0 s |
   | `"\| 2025 "` | new | 12,852 / 51,426 | 4.0 | 0.019 s |

   On the old code the test's limits `w_big <= 5*w_small` and `w_big <= 20*len` both fail, so the test would catch a regression.
3. **Full suite at `91e00a34`:** `pytest -q -n 4` gave rc=0, with 8914 passed, 1 skipped and 46 xfailed. At `355307e8` the suite failed in `test_tender_claimcheck_t245.py` (C1).

## Linearity

Each walk only goes over whitespace, `,`, `.`, `/` and letters, never digits. Every `_YEAR` match ends in a digit, so the walk regions of different years do not overlap. The tail regex then scans only that region, plus one character in `_year_word_cue` and four in `_fy_head_before`. `_NEXT_WORD` can read forward over the same gap that the next year's walk reads back over, so each gap is read at most twice. Nothing in strict `_years` is still O(n) per year.

## Suggestions (not blocking)

- **S1:** Other helpers that `_is_year` callers use still slice or search the whole prefix for each number, so they are also O(n) per figure and can be quadratic on long claims:
  - `_column_fit`, line 1141: `re.search(r"\d\s*/\s*$", s[:m.start()])` and `s[m.end():]`
  - `_near_words`, lines 1107-1113: `re.split(sep, text[:m.start()])` and `re.search(...$, text[:m.start()])`
  - line 655: `finditer` over `text[:m.start()]`
  - lines 1274, 1280, 1562-1574

  These are outside S3 (strict `_years`), but security should check whether the claim-span length cap bounds them. If it does not, open a follow-up task.
- **S2:** `test_no_module_level_name_defined_twice` only guards the nine T-311 names. A module-wide version with an allow-list (`_FF_SHAPES`) would catch the next clash of this kind cheaply.
- **S3:** `_FY_HEAD`, `_FY_YY_TAIL` and the helper `_fy_head_before` are defined after `_is_year`, which uses them. That works because the names are looked up at call time, but it is the same ordering that hid C1. Moving them above `_is_year` would make the dependency easier to see.
- **S4:** The `_skip_back` loop runs one `re.match` per character. That is fine at these sizes. A `str.isspace`-based loop would be faster, but it must not replace the regex unless `\s` and `isspace` are shown to agree. Keeping the regex is the safe choice and needs no change.

## Verdict

**PASS** on head `6cc1e6c0` (code) / `91e00a34`: no rule results change, the work is linear, the tests check behaviour and work counts, and the suite is green.
