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

## M4 fix (review re-check 2)

M4: a combining mark (Mn/Me: CGJ, VS16, accents, enclosing marks) after a No/(TM) run split an invented name (`Tom²<CGJ>kins` read as `Tom` plus nothing).
- `claimcheck.py`: new `_MN` class (Mn and Me). `_JUNK` is now `[start][start + _MN]*`, so a mark continues a junk run but never starts one (a decomposed `José` is untouched). `_FRAG_JOIN` uses the same class. The token-end check in `_uncovered_invented` uses `_ends_in_junk` (last char is junk, or marks directly before it lead back to junk), so it stays linear per token.
- Tests: 17 parametrised block rows (every repro in the review, plus `Tom²̶kins`, `Tom²⃞kins`, `Tom²<ZWSP><U+0301>kins`, `O'N²́eill`, `N²́úñez`, `Tesco E²́xtra`), the `_uncovered_invented` path (`Tom Jones T²́omkins`, with CGJ and VS16), and honest cases (`Tesco™`, `Trustpilot²`, precomposed and decomposed José and Zoë). `test_tender_claimcheck_t462.py`: 83 passed (was 64 plus new).
- Note: `_uncovered_invented("... Tom Jones T™<VS16>omkins ...")` is False on both main and branch (same as `T™omkins`), so it is not a regression and is not in the tests.
- Fuzz (12 names x 28 junk sequences incl. combining marks, CGJ, VS16, enclosing marks, mixed with ² ™ ZWSP, at every offset, 0/1/2 spaces or NBSP after, with/without space before, 3 frames; 74,592 claims; branch vs origin/main, `names_missing` and `_uncovered_invented`): main blocks and branch passes on 3,738 (`names_missing`) and 584 (`_uncovered_invented`). After deleting or spacing the junk, main still blocks: **0** of 3,738 on `names_missing`. On `_uncovered_invented` 132 are the known spaced residual class (junk, whitespace, then a capital or apostrophe: `A²<CGJ> SDA`, `O² 'Neill`); the branch gives the same answer for the ZWSP twin (`A²<ZWSP> SDA`, which is also False on the branch), `names_missing` still blocks every one of them, and the mark adds nothing beyond ZWSP. New `names_missing` exports vs main: 0. Branch-only blocks: 1,952 (fail closed).
- Timing (`names_missing` + `_uncovered_invented`, 16 KB vs 64 KB): ratios 3.6 to 4.3 over six shapes with combining marks.
- Full backend suite on the final tree (`python -m pytest -q`, local Postgres 16): 13855 passed, 73 skipped, 31 xfailed, 0 failed (previous 13836 passed; +19 new tests).

## Review re-check 3: M5 + S9 fix

- M5 (combining mark before TM/SM/superscripts splits an invented name): in `claimcheck.py`, (1) `_cf_context.fix` steps back over Mn/Me to the base letter (linear; no leading mark class on `_JUNK`); (2) new `_drop_marks_before_junk` pre-pass drops visible marks between a letter and a junk run that a lower-case letter follows (`Tom<U+0336>TMkins` reads `Tomkins`; guarded by `(?<![Mn])` so only run starts try, so linear); (3) `_FRAG_JOIN` allows `[Mn]*` after the fragment; (4) invisible combining marks (U+034F, U+17B4-17B5, U+180B-180D, U+180F, U+FE00-FE0F, U+E0100-E01EF) are format characters via `_is_cf` in `_CF`, `_fold_names`, `_cf_to_space`, `fix`; (5) `names_in` also reads the NFKC of the fixed text, so `Tom<U+0301>TMkins` composes to one word.
- Tests added (`test_tender_claimcheck_t462.py`): 20 M5 must-block rows, honest list (Tesco TM, +VS15/VS16, Trustpilot sup2, Zoe, decomposed Zoe, Nunez, O'Brien's, Zoe TM), S9 rows `T2<CGJ> omkins`, `T2<acute> omkins`, `A2<CGJ> sda` on names_missing and `_uncovered_invented`, a mutation test that fails if the `_ends_in_junk` walk-back is removed, and an M5 timing test (4x input, ratio < 8).
- Counts: t462+t395+t382+t290 files green; full backend suite (`pytest tests -n auto`, local Postgres 16) 13881 passed, 73 skipped, 31 xfailed, 0 failed.
- Not pinned: the `[Mn]*` class in `_FRAG_JOIN` cannot be shown load-bearing by a behaviour test (`T<acute>2 omkins` is the visible-mark L2 case, open on main too). Honest decomposed `Nunez` still false-blocks (fails closed, L2).
