# T-328b build note: regex slow paths M1, M2, M3, L1, L2 (T-321 security follow-ups)

Branch `p/sme-council-tender-drafting/T-328-regex`, code in `app/backend/app/tender/claimcheck.py`. Same language and outputs everywhere; no state/ files touched.

## What changed
- M1 `_ELLIPSIS`: no leading or trailing `\s*`. Fragments keep edge whitespace, which `match_tokens` ignores.
- M2 `quote_big_enough`: `[\w£%'.,-]*\w` replaced by `[\w£%'.,-]+` per run plus `rstrip("£%'.,-")` (the greedy match per maximal run is the run minus its trailing non-word characters).
- L1 `_CELL_END`, `_CELL_SIGN_R`: `\s*%?\s*` to `\s*(?:%\s*)?`.
- M3 `negated_by_evidence`: `_code_index(seg)` (one `_CODE.finditer` pass per evidence segment, key to spans) replaces per-key `_hits` for code keys. Name keys unchanged.
- L2 passive cue: `_passive_matches` tries only token starts (`(?<![\w'-])['-]*\b...`) plus the one mid-token start the old scan had (the search position after the previous match). Old pattern kept as `_PASSIVE_RX`.
- F3: the single-shot timing asserts in t277, t278 (x2), t279 and t321 (30 KB six passages) are now best of three with the same bounds. None deleted.

## Timings (CPU s, one quiet 4-core host, old = main before this branch)
| case | old | new |
|---|---|---|
| M1 quote_fragments "\| 12" + 29,000 spaces | 5.17 | 0.0015 |
| M2 quote_big_enough 30 KB "£" | 4.61 | 0.0001 |
| M2 30 KB "-" | 4.61 | 0.0002 |
| L1 `_CELL_END` 30 K spaces | 4.44 | 0.0008 |
| L1 `_CELL_SIGN_R` 30 K spaces | 3.15 | 0.0008 |
| M3 3,300 distinct codes vs packed passages | 8.62 | 0.071 |
| L2 added_purpose_missing x'liability' chain 30 KB | 2.10 | 0.011 |
(M1 was 11.5 s in the review on its host; this host is faster.)

## Equivalence evidence
`tests/test_tender_claimcheck_t328b.py` (19 tests) holds the old code inline and compares:
- M1 4,020 quotes (hand-picked plus random over ellipsis forms, whitespace, brackets, digits, cites): `quote_fragments` identical.
- M2 about 4,000 spans x 4 quotes: identical booleans.
- L1 6,000+ texts x start positions 0 to 4: same match/no match and same span for both regexes.
- M3 9,000+ pairs (hand, random, and 3,000 structured to hit the negating branch; more than 300 are True): identical booleans; plus the 400-code case.
- L2 about 8,000 random texts built from token-edge pieces (`'`, `-`, "reviewed-foo", "'is reviewed", ...) : identical (group 0, `s`) sequences vs `_PASSIVE_RX.finditer`; over 500 had matches.
- Attack timing tests (best of three, < 1.0 s) for every case above.
Offline replays, old tree (origin/main worktree) vs new tree, output byte-identical: `python -m eval.replay_checker --md /dev/stdout`, `python -m eval.replay_t318 --stage t316`, `--stage t318` (BAR1 PASS 15/15, BAR2 PASS). 0 verdict flips.

## Suite
Full backend suite on the final tree (py3.12 venv, local Postgres 16, `pytest -rA`): 9173 passed, 2 skipped, 49 xfailed, 0 failed, 0 errors (9154 before plus the 19 new tests).

## Notes
- Remaining quadratic risk elsewhere in the cue list was not audited beyond the passive cue.
- The L3 guard (10 s) stays as defence in depth.
