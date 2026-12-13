# T-462 build note: names_in leftovers L6, L7, L8 (T-395 review)

Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t462.py` (27 tests).

## What changed
- L6 (fail-open): new `_cf_context` reading. A format character (Cf) is deleted when a lower-case letter follows it (after a letter), else read as a space. `names_in` now unions four readings: raw+Cf-as-space (as before), NFKC+Cf-as-space (as before), and the context fold of raw and of NFKC. Readings are only added, so it never checks fewer names than before. `As<SHY>da` now yields `Asda` (and still `As`), `Tom<ZWSP>kins` yields `Tomkins`.
- L7: U+2122, U+2120, U+00AE are mapped to a space before NFKC, on the claim side (`names_in`) and the evidence side (`_fold_names`, used by `names_missing` and so by `names_in_quote`). `Tesco(TM)` vs evidence `Tesco` passes; `Asda(TM)` and `x(TM)Asda` still block.
- L8 and L3: `_NAME_W` excludes category No characters from name letters and ends with `(?!letter)` instead of `\b` (the two `\b{_NAME_W}\b` uses lost their trailing `\b`). `Trustpilot²` reads `Trustpilot`; `Asda2` and `Asda¹` now read `Asda` (before: nothing extracted on main, so L3 was a fail-open and is now closed).
- T-395-build.md: stale "Leftovers" P2 line rewritten.

## Tests
- t462 + t395 + t382 files: all pass (counted from dots; no summary line with the repo's -q config).
- Full backend suite (`pytest tests -n 3 -q`, local Postgres 16, db starter_test, venv from requirements.txt + requirements-dev.txt + pytest-xdist): 13799 passed, 73 skipped, 31 xfailed, 0 failed (main: 13772 passed; +27 new).

## Known behaviour to look at
- The context fold can false-block an honest text where a Cf character is glued between a name and a lower-case word ("Jones<ZWSP>and" reads "Jonesand"). Fails closed; the other readings still run.
- `_CAPS_RUN` (also used elsewhere) now ends on the new lookahead, so it matches words followed by a digit ("Asda2 Foo"); this only widens matches (stricter).

## Not done
- L1 (`_UC` coverage), L2 (combining marks), L5 (un-folded `masked` text at the other `_CAPS_RUN` uses) are still open.
