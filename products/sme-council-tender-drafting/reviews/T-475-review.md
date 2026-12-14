# Review: p/sme-council-tender-drafting/T-475 (head 4b3861b0)

Reviewer: reviewer agent, 2026-12-14. Diff: `git diff main...HEAD` (claimcheck.py +22, new tests/test_tender_claimcheck_t475.py, T-475-build.md).

## Verdict: PASS

## Summary
T-475 adds `_no_junk(s)` and a `_GUARDS` flag so `names_in` skips four regex substitutions when the string has no `_JUNK_START` character.
I tried to break each guard and could not. Every guarded pattern needs a `[_JUNK_START]` atom to match, and `_no_junk` checks that same class
on the exact string that is then substituted. No regex changed, the t290 threshold did not change, and the equivalence test catches every
broken guard I planted.

## Soundness, guard by guard
`_JUNK_CH` is `[{_JUNK_START}]`, built from the same f-string variable as the class inside each guarded pattern, so the character set is the
same. None of the patterns use flags (no `re.I` that could fold case into the class).

| Call site | Pattern | Atom needed | String guarded vs substituted | Sound? |
|---|---|---|---|---|
| `_drop_marks_before_junk` (claimcheck.py:501) | `_MN_BEFORE_JUNK` = `(?<![MN])[MN]+(?=[JUNK_START])` | lookahead `[JUNK_START]`, not optional | same `s` | yes |
| `_cf_context` (claimcheck.py:520) | `_JUNK` = `[JUNK_START][JUNK_START MN]*` | first atom | checked on the post-`_drop_marks_before_junk` `s`, which is the string `_JUNK.sub` gets (the pre-pass only deletes Mn/Me, so it cannot add junk anyway) | yes |
| `_frag_join` (claimcheck.py:551) | `_FRAG_JOIN`, `_FRAG_JOIN_UC` | literal `[JUNK_START]` after the fragment in both | same `s`. `_FRAG_JOIN.sub` only deletes characters, so its output cannot gain junk before `_FRAG_JOIN_UC` runs | yes |

Counterexample hunt, all negative:
- **NFKC interaction:** `names_in` calls the helpers on both `span` and `nfkc`. Each call re-checks the guard on its own argument, so NFKC
  creating junk would not matter. I also searched all 0x110000 code points: none outside `_JUNK_START` has an NFKC form that contains a
  `_JUNK_START` character.
- **ASCII shortcut:** the import-time assert checks all 128 ASCII code points against `_JUNK_CH`, so `s.isascii()` is exact.
- **`_JUNK_START` vs `_JUNK_CH` mismatch:** none. Both are the same interpolated class.
- **Characters added between check and sub:** none. The only code between a check and its sub is the `_drop_marks_before_junk` pre-pass,
  and the `_cf_context` guard runs after that pre-pass.
- **Differential fuzz:** 30,000 strings (non-junk characters sampled from every Unicode category, 2,000+ NFKC-changing characters, ASCII
  name fragments, half the strings with junk added). `_drop_marks_before_junk`, `_cf_context`, `_frag_join` and `names_in` gave the same
  output with `_GUARDS` True and False on every string: 0 differences.

## Does the equivalence test catch a broken guard? Yes
I planted four temporary breakages, ran tests/test_tender_claimcheck_t475.py after each, and reverted each one (the tree is clean):
- A. `_no_junk` ignores the No class (superscripts): 4 tests fail (names_in, _cf_context, _frag_join, no_junk_is_exact).
- B. `_frag_join` guard checks for U+2122 only: 2 tests fail (names_in, _frag_join).
- C. `_cf_context` guard checks for Cf only: 2 tests fail (names_in, _cf_context).
- D. `_drop_marks_before_junk` guard checks for Cf only: 3 tests fail (names_in, _drop_marks_before_junk, _cf_context).

## Tests
- `pytest tests/test_tender_claimcheck_t475.py tests/test_tender_claimcheck_t290.py`: 26 passed in 9.8 s (S28 timing spans included).
- `pytest -n 3 tests/ -k "claimcheck or names"`: exit code 0. Progress output shows 10,578 passed, 59 skipped, 30 xfail and 0 F/E. As in the builder's run, the summary line was not printed (the project's pytest output ends at [100%]), so these counts come from counting the progress characters. The exit code 0 is from pytest itself, with no pipe.
- Nothing was loosened. tests/test_tender_claimcheck_t290.py is not in the diff and still asserts `_best(lambda: cc.names_in(span)) < 1.0`
  (line 32). No other test file changed.

## Critical issues
None.

## Suggestions (non-blocking)
1. **Thread safety.** `_GUARDS` is a module global that the t475 tests flip to False. Under pytest-xdist each worker is its own process,
   so this is safe today. If the suite ever runs tests in threads inside one process, other tests could briefly run unguarded. That
   would still be correct, only slower. A later cleanup could make the reference path a function parameter instead of a global.
2. **Helper-test coverage.** Breakage A did not fail the `_drop_marks_before_junk` helper test, because the corpus rarely builds
   letter + mark + No + lower-case. The names_in test still caught A. Adding fixed seeds such as `"Tom̶²kins"` and
   `"S² ́arah"` to `_corpus` would pin that case directly.
3. **Build-note evidence.** T-475-build.md counts full-suite results from the progress characters because the summary line was missing.
   Next time, record the real summary line.
