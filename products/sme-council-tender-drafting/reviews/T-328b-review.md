# T-328b review: regex slow paths M1, M2, M3, L1, L2

Branch `p/sme-council-tender-drafting/T-328-regex` at head 036402a4, compared with `origin/main` (`git diff origin/main...`).
Reviewer: reviewer agent. Findings source: `reviews/T-321-security.md`. Build note: `T-328b-build.md`.

**Verdict: PASS**

## Summary
The branch rewrites five regex paths in `app/backend/app/tender/claimcheck.py` so they stop backtracking quadratically on long runs.
It keeps the same outputs. It also switches five single-shot timing asserts (t277, t278 x2, t279, t321) to best of three with the same
bounds. No test was deleted or loosened beyond that, and no state/ files were touched.

| Fix | Where (branch file) | Equivalence argument | Checked |
|---|---|---|---|
| M1 `_ELLIPSIS` | l.1593 | Edge `\s*` removed. Fragments keep edge whitespace, which `match_tokens` (strip_cites, NFKD, norm, `_TOKEN`) drops | fuzz, 0 diffs on `quote_fragments` and `quote_in` |
| M2 `quote_big_enough` | l.1575-1587 | For each maximal run of `[\w£%'.,-]`, the old greedy `...*\w` is the run minus its trailing non-`\w` class chars, and nothing when the run has no `\w`. `rstrip("£%'.,-")` strips exactly the non-`\w` members of the class | fuzz, 0 diffs |
| L1 `_CELL_END`, `_CELL_SIGN_R` | l.1486-1487 | `\s*%?\s*` and `\s*(?:%\s*)?` are the same language. The greedy-first order gives the same span with `.match` (`$` before a trailing `\n` included) | fuzz on spans at pos 0-5, 0 diffs |
| M3 `_code_index` | l.1831-1836, 1878-1880 | Same `_CODE.finditer` and the same key normalisation as `_hits("code")`, grouped by key, in the same order | fuzz plus 20,000 structured cases (7,707 True), 0 diffs |
| L2 `_passive_matches` | l.1967-1990, 2062-2068 | A start inside a `[\w'-]` token has the same tail as the token's first `\b` start, because the first word must run to `\s+`. So only token starts need trying, plus the old mid-token resume point after a match ending before `'`/`-` | exhaustive, 0 diffs |

## Evidence (run by the reviewer, py3.12 venv, worktrees of both trees)
- **Tests:** `pytest tests/test_tender_claimcheck_t328b.py t277 t278 t279 t321` gave **220 passed in 31.4 s**, 0 failed.
- **My own differential fuzz** (`old` = main's claimcheck.py loaded alongside the branch's): 4 seeds x 15,000 iterations. Each iteration
  draws random quote, span and evidence strings from two generators:
  - tokens: codes (ISO 9001/ISO-9001/ISO9001/BS EN/CHAS/Cyber Essentials Plus...), negation cues, passive cue words, `'`, `-`, `reviewed-foo`, `%`, `£`, signs, `[E-1]`, ellipsis forms, `ﬁ`, `²`, combining accents;
  - characters: ASCII plus NBSP, U+2003, U+3000, `\x1c`, `\x85`, U+2028, `\r\n`, empty, `%|-+£'.,[]…:_é`.

  Compared on each: `quote_fragments`, `quote_in`, `quote_big_enough`, both cell regex spans at positions 0-5, `negated_by_evidence`,
  `_passive_matches` vs `_PASSIVE_RX.finditer`, and `added_purpose_missing` at levels 1, 2 and 3. **0 differences.**
- **Exhaustive L2 check:** every string of 1 to 4 tokens from {x, is, reviewed, then, `'`, `-`, a'b, é}, each followed by a separator from
  {space, none, `-`, `'`, `.`, `\n`}. That is 5,421,360 strings, 29,088 of them with matches. Old `finditer` and new `_passive_matches`
  gave the same (group 0, s) sequences, **0 differences**. This covers a cue at the string start, after punctuation, mid-token after `-`/`'`,
  and back-to-back matches.
- **Attack timings** (best of 3, s):

| Attack | old | new |
|---|---|---|
| M1 `"\| 12"` + 29 K spaces | 6.28 | 0.0014 |
| M1 30 K NBSP | 5.95 | 0.0016 |
| M2 30 K `£` | 5.75 | 0.0001 |
| M2 30 K `-` | 4.80 | 0.0002 |
| L1 `_CELL_END` 30 K spaces | 4.69 | 0.0007 |
| L1 `_CELL_SIGN_R` 30 K spaces | 3.35 | 0.0006 |
| L2 `added_purpose_missing` `"a-"` x 15 K | 6.60 | 0.018 |
| M3 3,300 distinct codes | (built-in test) | < 1.0, passes |

- **Extra adversarial passive inputs on new code:** all of these run in 0.001-0.035 s for `_passive_matches` and the whole
  `added_purpose_missing`:
  - `"a is reviewed-"` x 2000 (exercises the mid-token resume path);
  - `"a is reviewed'"` x 2000;
  - 100-char `x-` tokens;
  - `'` runs and `--a` runs;
  - `"is "` x 10 K and `"then "` x 7 K;
  - CJK-space-separated `éé-` tokens.

## Critical issues
None.

## Suggestions (non-blocking)
1. `claimcheck.py` l.2002 and l.2062: the `("passive", re.compile(...))` entry in `_ADDED_CUES` is now dead. The loop ignores `rx` for
   `kind == "passive"` and always calls `_passive_matches`, which uses `_PASSIVE_RX`/`_PASSIVE_FAST`. If someone later edits that tuple
   entry, or adds a second "passive" cue, nothing changes and nothing warns them. Use `_PASSIVE_RX` itself in the tuple, or a `None` with
   a comment, or assert at import that the passive cue's pattern equals `_PASSIVE_RX.pattern`.
2. `negated_by_evidence` l.1878: `_code_index(seg)` runs for every segment even when every key is a name key. It is linear and cheap, but
   it could be skipped when no key is `"code"`.
3. The L2 proof is good but lives only in the comment at l.1969-1972. One more sentence would help: "the first `s` word must run to
   whitespace, so every start inside a token shares its continuation". The next editor of `_PASSIVE_TAIL` needs to know that the
   invariant breaks if the first word can end mid-token.
4. The build note says the rest of the cue list was not audited for quadratic paths. Track that as a follow-up. The L3 10 s guard still
   bounds it.
