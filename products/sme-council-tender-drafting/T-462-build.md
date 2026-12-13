# T-462 build note: names_in leftovers L6, L7, L8 (T-395 review)

Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t462.py` (27 tests).

## What changed
- Review round 1 (M1, M2, S1, S2, S3, S4): `_cf_context` is now one `re.sub` over runs of Cf / No / TM SM R characters (linear; a run is deleted when a letter precedes and a lower-case letter follows, so `Tom<SHY><ZWSP>kins`, `Tom²kins`, `As™da`, `Tom Jones²kins`, `Tom²son Jones` block again) and runs before the mark mapping; `_NO` covers the astral plane; `_CAPS_RUN` unions main's pattern; `or True` asserts removed; tests added for every M1 probe, S1 and timing (100k ZWSPs).
- L6 (fail-open): new `_cf_context` reading. A format character (Cf) is deleted when a lower-case letter follows it (after a letter), else read as a space. `names_in` now unions four readings: raw+Cf-as-space (as before), NFKC+Cf-as-space (as before), and the context fold of raw and of NFKC. Readings are only added, so it never checks fewer names than before. `As<SHY>da` now yields `Asda` (and still `As`), `Tom<ZWSP>kins` yields `Tomkins`.
- L7: U+2122, U+2120, U+00AE are mapped to a space before NFKC, on the claim side (`names_in`) and the evidence side (`_fold_names`, used by `names_missing` and so by `names_in_quote`). `Tesco(TM)` vs evidence `Tesco` passes; `Asda(TM)` and `x(TM)Asda` still block.
- L8 and L3: `_NAME_W` excludes category No characters from name letters and ends with `(?!letter)` instead of `\b` (the two `\b{_NAME_W}\b` uses lost their trailing `\b`). `Trustpilot²` reads `Trustpilot`; `Asda2` and `Asda¹` now read `Asda` (before: nothing extracted on main, so L3 was a fail-open and is now closed).
- T-395-build.md: stale "Leftovers" P2 line rewritten.

## Tests
- t462 + t395 + t382 files: all pass (counted from dots; no summary line with the repo's -q config).
- Full backend suite (`pytest tests -n 3 -q`, local Postgres 16, db starter_test), final tree after review round 1: 13818 passed, 73 skipped, 31 xfailed, 0 failed (main: 13772; +46 new). t462+t395+t382+t290 files pass.

## Known behaviour to look at
- The context fold can false-block an honest text where a Cf character is glued between a name and a lower-case word ("Jones<ZWSP>and" reads "Jonesand"). Fails closed; the other readings still run.
- `_CAPS_RUN` is now a wrapper that unions the new pattern with main's pattern at every call site (fact_triggers, _uncovered_invented and the others), so it never triggers less than main. (An earlier draft of this note wrongly said it matched "Asda2 Foo"; it does not, same as main.)

## Not done
- L1 (`_UC` coverage), L2 (combining marks), L5 (un-folded `masked` text at the other `_CAPS_RUN` uses) are still open.

## Round 2 fixes

M3 (review re-check 1): No characters and (TM)/(SM) before an upper-case letter or between capitalised words made an invented name export.
- `_cf_context.fix`: a run that is not deleted becomes one space when a letter follows it directly or after whitespace (`Tom²Smith` reads `Tom Smith`, `Sarah² Jones` reads one run).
- New `_frag_join` reading in `names_in`: a one- or two-letter capital fragment, junk, then a lower-case letter reads as one word (`T² omkins` reads `Tomkins`). Longer words are not joined, so `Trustpilot² today` stays honest.
- `_uncovered_invented`: each hit run is also checked up to the end of its whitespace-delimited token (and across junk plus spaces into a following lower-case fragment), once per token, so it stays linear.
- Tests: 20+ M3 rows added to `tests/test_tender_claimcheck_t462.py`.
- Fuzz (24 junk sequences x 8 names x every offset, alone and after `Tom Jones`, plus word-pair joins; 4,123 claims, branch vs origin/main, both `names_missing` and `_uncovered_invented`): new exports 3 on `names_missing`, 0 on `_uncovered_invented` (round 1 head: 174 and 40). The 3 are `Tom² kins`, `Tom½ kins`, `Tom™ kins`: a full evidence name, a mark, a space and a lower-case fragment, which cannot be told from the intended honest `Trustpilot² today` without a dictionary. Branch-only blocks: 377 (fail closed). No regression against the round 1 head.
- Timing (names_missing plus `_uncovered_invented`, 16 KB vs 64 KB): ratio 3.9 to 4.2.
- Full backend suite: 13836 passed, 73 skipped, 31 xfailed, 0 failed (1257 s).
