# T-475: names_in speed (t290 S28 timing tests)

## What changed
`app/backend/app/tender/claimcheck.py`: added `_GUARDS` flag and `_no_junk(s)`. `_no_junk` is True when `s` holds no `_JUNK_START` character
(Cf, invisible Mn, No, U+2122/2120/00AE). All of those are non-ASCII (asserted at import), so `s.isascii()` answers it; otherwise one scan of
`_JUNK_CH`. Used to skip, only when it is provable that nothing can match:
- `_drop_marks_before_junk` (`_MN_BEFORE_JUNK` needs a junk char after the marks),
- `_cf_context` second half (`_JUNK.sub` starts with a junk char),
- `_frag_join` (`_FRAG_JOIN` and `_FRAG_JOIN_UC` both need a junk char after the fragment).
No regex was edited. Test threshold untouched.

## Timings (best of 3, names_in, seconds)
| span | before | after |
|---|---|---|
| QMS-07 Ab x4800 | 0.827 | 0.090 |
| Ab Cd x8000 | 1.154 | 0.109 |
| Ab x x9600 | 0.849 | 0.069 |
| x. Ab x8000 | 0.845 | 0.069 |
| S1 114 KB | 1.308 | 0.070 |

## Equivalence evidence
`app/backend/tests/test_tender_claimcheck_t475.py`: 4000 random strings (ASCII, accents, composed/decomposed, combining marks, junk chars,
Cyrillic look-alikes, Title Case, format chars) give identical `names_in` with `_GUARDS` True and False; the three helpers are compared
on 1500 strings each; `_no_junk` is checked exact against `_JUNK_CH.search`.

## Full backend suite
`python3 -m pytest -n 3 -q -p no:cacheprovider` in app/backend: 14167 tests collected; the progress output reached 100% with
14057 passed (dots), 73 skipped (s), 37 xfail (x), 0 F/E. The final "N passed in ..." summary line was not written to the log
(output ended after the [100%] line), so the counts come from counting progress characters, not from the summary line.
Includes the 5 t290 S28 cases and the 6 new t475 tests (all green when run alone: 26 passed for t475+t290).
