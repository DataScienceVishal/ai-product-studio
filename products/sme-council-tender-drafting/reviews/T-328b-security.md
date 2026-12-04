# T-328b security gate: claim-check regex slow paths M1, M2, M3, L1, L2

- **Branch:** p/sme-council-tender-drafting/T-328-regex, code at f9b4adb5 / 036402a4 (HEAD cfd2aa77 only touches state/BOARD.md).
  Base: origin/main ff2036ca (merge-base).
- **Scope:** `git diff origin/main...HEAD -- app/backend/app/tender/claimcheck.py` (`_CELL_END`, `_CELL_SIGN_R`, `quote_big_enough`,
  `_ELLIPSIS`, `_code_index` in `negated_by_evidence`, `_passive_matches` in `added_purpose_missing`).
- **Method:** two detached worktrees (branch and origin/main) in the session scratchpad, `sec/new` and `sec/old`; probe scripts
  `sec/probe/t1.py` to `t7.py`, `eq.py`, `eq2.py`. Times are `time.process_time()` CPU seconds, py3.12. No product code edited.

## 1. The listed attacks are fast now (PASS)

| case (30 KB) | main | branch | same result |
|---|---|---|---|
| M1 `quote_fragments("\| 12" + 29,000 spaces + "x [E-1].")` | 6.18 | 0.0017 | yes |
| M1 same input end to end through `apply_rules` (quote = span) | **43.5** | 0.18 | yes (supported) |
| M2 `quote_big_enough` on "£" x 30 K / "-" x 30 K / ".,'%" x 7.5 K | 5.8 / 6.4 / 6.9 | 0.0002 | yes |
| L1 `_CELL_END.match(30 K spaces + "x")` | 4.97 | 0.0007 | yes |
| L1 `_CELL_SIGN_R.match(30 K spaces + "x")` / 15 K sp + "-" + 15 K sp | 3.50 / 3.16 | 0.0006 / 0.0005 | yes |
| M3 `negated_by_evidence`, 3,300 distinct codes, six packed passages | 3.25 | 0.031 | yes |
| L2 `added_purpose_missing`, "x'liability'" chain | 2.17 | 0.011 | yes |

## 2. No new superlinear path in the rewrites (PASS)

144 adversarial 30 KB inputs against every changed regex and function on the branch; the slowest took under 0.05 s:
- `quote_fragments` on repeats of " ", "… ", ". ", "..", "[ ", "[ .", "[ ...", "[ " + 50 dots, "[ ... ]", NBSP, ideographic
  space, each also with a leading "[" and a trailing "x". The new `_ELLIPSIS` has no unanchored `\s*`; the only `\s*` sits after a
  literal "[", so its cost is bounded by the whitespace run after each "[".
- `quote_big_enough` on "£", "-", "x-", "-x", "£%'.,-", "x.", "a,b", "'", "x£", "£x", and 5,000 letters + "£". `[\w£%'.,-]+` is a
  single greedy class, and `rstrip` is linear.
- `_CELL_END` / `_CELL_SIGN_R` on repeats of " ", " %", "% ", "%", " -", "- ", "+ ", " |", "\n", " − " + "x".
- `negated_by_evidence` on 11 code spellings ("ISO 9001", "ISO-9001", "BS EN 1090", "Cyber Essentials Plus", "ISO 27001:2022",
  bare "ISO", "BS EN", ...), with same-text and negating six-passage evidence.
- `_passive_matches` and `added_purpose_missing` on 25 shapes: "x'", "'x", "-x", "x-", "'-", "a is ", "is then ", "x is reviewed ",
  "'is reviewed ", "a'b c'd ", "are are ", "-'-'-'x ", 1,000-letter words with and without a trailing "'", and 1,000 "'" + "x".

Reasoning check on L2: each token start costs at most the next three tokens plus the verb (`{1,3}?`), the lookbehind removes every
mid-token start except the one right after a previous match, and a long `['-]*` prefix backtracks once per token. That is linear.

## 3. No fail-open change (PASS)

- Differential fuzz, branch vs main loaded side by side (`eq.py`, seeds 1 to 4, 20,000 random texts over whitespace variants,
  ellipsis forms, brackets, signs, pipes, apostrophe and hyphen edges, Unicode letters and digits, codes and negators):
  `quote_fragments`, `quote_big_enough` (3 quotes each), `_CELL_END` / `_CELL_SIGN_R` match and span at starts 0 to 5,
  `negated_by_evidence`, `added_purpose_missing` at levels 1, 2 and 3, and the passive (group 0, `s`) sequence. **0 diffs.**
  1,026 non-empty `added_purpose_missing` results were exercised.
- Structured fuzz (`eq2.py`, seeds 11 to 14, 10,000 cases): codes in 19 spellings with negators, fillers, tables, ellipses and
  cites. `negated_by_evidence` was True in 1,137 cases, and `apply_rules` was run end to end on each case (both trees, full
  `CheckedClaim` repr compared). **0 diffs**, including the 43 supported and every unsupported verdict.
- All attack inputs in section 1 give the same result on both trees.
- `pytest tests/test_tender_claimcheck_t328b.py tests/test_tender_claimcheck_t321.py`: 96 passed in 17.2 s.
- I read the diff for exactness. `_code_index` uses the same key normalisation and span order as `_hits("code", ...)`. M2's
  `rstrip("£%'.,-")` strips exactly the non-`\w` members of the class. In L1, `$` behaves the same before a final "\n", and the
  callers only test `is not None`. M1's fragments keep edge whitespace, which `match_tokens` drops, and empty fragments are
  filtered as before.

## Follow-up (pre-existing on main, not a blocker)

- **M4:** `absolute_missing` (called from `added_purpose_missing` at level 2 and above) runs about 3.5 to 8 s when called directly
  on a 30 KB repeat of "all ", "each " or "every " with evidence that lacks the word. Main takes the same time. The cost is Python
  work (`_stem` on a window for each absolute, about 3 M calls), not regex backtracking. I could not reach it through `apply_rules`
  in two shapes (0.03 to 0.37 s), because the quote and size rules run first. Fix: stem the evidence tokens once, or cap the
  absolutes per span and fail closed. The L3 10 s guard bounds it in the meantime.
- I did not find any other slow path in the rest of the `_ADDED_CUES` / `_WIDE_CUES` list or in `purpose_phrase_missing`. I ran
  about 75 cue-shaped repeats, each against two kinds of evidence, and all took under 0.5 s.

Verdict: PASS
