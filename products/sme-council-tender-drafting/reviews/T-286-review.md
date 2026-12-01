# T-286 review: S25 timing regression tests

Branch `p/sme-council-tender-drafting/T-286` at `60d1cd3e`, against `main`. Reviewer: `reviewer` agent.

## Verdict: PASS

The branch adds one file, `app/backend/tests/test_tender_claimcheck_t286.py` (45 lines, test only). The tests guard S25 (the
200-character `_CAP_WINDOW` on `_CAP_BEFORE`, `app/tender/claimcheck.py:749-750,777`, landed in T-287). They have a large
margin under the 1.0 s bound and fail clearly when the window is removed. The `_CAP_AFTER` copy is not a real hazard. The
superlinear cost that is left is in `names_in` (pre-existing on main), not in the code scan. That needs a board task, not a
change to this branch.

## Evidence

**Tests on the branch:**
```
$ python -m pytest -q -p no:warnings tests/test_tender_claimcheck_t286.py tests/test_tender_claimcheck_t257b.py --durations=6
...........................                                              [100%]
0.12s call  test_tender_claimcheck_t286.py::test_s25_cap_scan_bounded_on_long_title_case_claim[span0]   (3 runs)
0.13s call  ...[span2]   0.12s call  ...[span1]
```
27 passed. Each timed run takes about 0.04 s.

**Mutation (independent check).** I set `cc._CAP_WINDOW` (read as a module global) to 200 and then to 10^9. Times are one
`_blank_present_codes` call plus one `names_missing` call:

| span | window 200 | no window |
|---|---|---|
| span0 `"Ab "*400 + "x " + "QMS-07 x "*400` | 0.035 s | 15.1 s |
| span1 `"Ab "*400 + "QMS-07 x "*400` | 0.036 s | 15.6 s |
| span2 `"QMS-07 Ab "*400 + "x"` | 0.059 s | 0.37 s |

This matches the lead's mutation result: span0 and span1 fail without the window, span2 passes either way.

## (1) Are the tests correct, deterministic and on target?

- **On target:** yes. `EVIDENCE` holds `QMS-07`, so every code in the span is "present" and goes through the `_CAP_BEFORE`
  path. span0 is the exact S25 adversarial shape from `T-257-review.md` S25.
- **Deterministic enough for CI:** yes. The best of 3 is 0.035 s against a 1.0 s bound, about 28x headroom. The no-window case
  takes 15 s, about 15x over the bound. A CI box that is 10x slower still passes, and a regression still fails by a wide
  margin. `cache_clear()` on `_evidence_codes` keeps each run cold, so the cache cannot hide a regression.
- **Behaviour test:** `test_s25_window_still_reads_a_name_right_before_a_code` checks that the window keeps the run nearest
  the code (`touching == ["Halverton"]` and the claim flags). That is the behaviour that matters.

## (2) Is `_CAP_AFTER.match(s[m.end():])` a real quadratic hazard?

No. Note it and don't fix it now.

- The regex is anchored and greedy with no trailing condition. It never backtracks, and it stops at the next non-capital
  token, so the scan itself is linear in total. Only the slice copy is O(n) per code, and that is a memcpy.
- Isolated cost on `"QMS-07 Ab "*6400` (64 KB, 6400 present codes): full-copy slices take **0.008 s** in total. A `pos`
  argument takes 0.001 s.
- **Watch out if someone fixes it later:** `_CAP_AFTER.match(s, m.end())` does **not** work as a drop-in replacement. `^`
  matches only at the real start of the string, not at `pos`. `cc._CAP_AFTER.match("x QMS-07 Ab", 8)` returns `None`. That
  would silently stop reading names after a code (fail-open). A safe version is a bounded slice
  `s[m.end():m.end() + _CAP_WINDOW]`, or dropping `^` and using `match(s, pos)`.

**The 0.36 s at 16 KB comes from `names_in`, not `_CAP_AFTER`.** Profile of `names_missing("QMS-07 Ab "*6400, E)`: 2.25 s
of 3.9 s is in `re.Pattern.search`, called from `names_in` (`claimcheck.py:249-270`). Two loops there are O(n) per
capitalised word:
- `_starts_unit(s[:m.start()])`: a regex search over the whole prefix, once per word, in both loops (`:257`, `:265`).
- `any(m.group(0) in n.split() for n in out)` (`:266`): it re-splits every name found so far, once per word.

| span | `_blank_present_codes` | `names_missing` | `names_in` alone |
|---|---|---|---|
| `"QMS-07 Ab "*400` (4 KB) | 0.013 s | 0.028 s | 0.058 s |
| `"QMS-07 Ab "*1600` (16 KB) | 0.057 s | 0.284 s | 0.744 s |
| `"QMS-07 Ab "*6400` (64 KB) | 0.266 s | 2.98 s | 11.3 s |

`_blank_present_codes` scales linearly (4.7x per 4x step), so S25 is fixed. `names_in` scales quadratically (about 15x per 4x
step). It is on main, not in this branch, and the input is a model claim span (one sentence), so the risk is low. A plain
`"Ab x "*n` also shows it: 0.010 s at 2 KB and 0.141 s at 8 KB.

## Suggestions (non-blocking)

- **S28 (new board task).** Make `names_in` linear. Check `_starts_unit` against a bounded tail, for example
  `s[max(0, m.start() - 16):m.start()]`, because the pattern only needs the last few characters. Keep a set of the words
  already in `out` instead of re-splitting. Then add a timing test shaped like this file with `"QMS-07 Ab "*1600` under 1.0 s
  (today it takes 0.28 s, and with the fix it should take about 0.06 s).
- **span2 guards `_CAP_AFTER`, not S25.** It passes with or without the window (0.37 s against 0.06 s). That is fine to keep,
  but its comment could say "guards the after-code scan" so that a later reader does not think it covers the window.
- **Window edge (known, fail-closed).** A capitalised run longer than 200 characters before a code is cut at the window edge.
  `_CAP_BEFORE` has no leading `\b`, so the touching name can be a fragment such as "Allister" from "McAllister". The
  fragment is not in the evidence, so the claim flags (fail-closed), and a 200-character run of names is not a realistic
  claim. A one-line comment at `:750` would be enough.
- `test_s25_window_is_bounded` tests a constant. It does no harm, but it adds little beyond the timing tests.

## Checklist
- Correctness: tests pass. The mutation fails as expected. The behaviour test covers the nearest-run case.
- Security: no product code changed. The tests are offline and use invented data.
- Performance: S25 is fixed and guarded. The remaining quadratic in `names_in` is logged as S28.
- Maintainability: the docstring cites the review and the original 7.2 s measurement. Naming is clear.
