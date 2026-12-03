# Review: p/sme-council-tender-drafting/T-320 (block negated completion vs n/n cell)

Reviewer: reviewer agent, 2026-12-03. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-320` (commits 289cebeb..68cf693f).

## Verdict: CHANGES

The direction is safe: the rule can only add blocks, and no row in the grid went from block to export. It does what the task asked for the target leaks. But it also blocks 4 of 19 honest rows that export on main. They are common tender phrasings ("have not only completed", "never failed to pass", "none ... has failed to complete", "cannot work without training"). The fix is small, so this is CHANGES rather than PASS.

## Evidence

- Tests on the branch: `pytest -o addopts="" tests/test_tender_claimcheck*.py` (39 files, py3.13) gave **6755 passed, 46 xfailed, 0 failed** (413 s). The t320 file passes 17/17.
- Grid: `reviews/T-320-attack.py`, run with `PYTHONPATH=. python ../../reviews/T-320-attack.py` from `app/backend` on origin/main and on the branch. Raw output is in `reviews/T-320-attack-main.txt` and `reviews/T-320-attack-branch.txt`. It has 14 attack rows and 19 honest rows, all against the fictional E8 demo passage.
  - **block -> export flips, any row: 0.** Structurally, `figures_supported` only gains one more `return False`, so this was expected.
  - Attack rows fixed (export -> block): 9 of 14. They are haven't, curly haven't, never, did not, without, hadn't been trained, not yet, never trained (24/24), and a 2-word gap.
  - Attack rows still exporting on both main and branch (false negatives; acceptable as follow-ups):
    - "Sixteen officers haven't completed": the figure is a word, not a number.
    - "are failing to complete": only "failed to" is matched.
    - "8 aren't trained" against 8/8 (Working at height): E8 also has 4/8 and 3/8 cells, so the figure counts as partial.
    - "102 have not completed induction": the whole passage is in the source, so 97/102 makes 102 partial. The rule checks every n/m cell in the quote plus passages, not just the quoted row. That is conservative and safe, but it misses cases.
  - **Honest rows that export on main and block on the branch: 4 of 19.**
    | row | claim |
    |---|---|
    | H not only | "16 officers have not only completed conflict management but also lone working [E-1]." |
    | H never failed | "16 officers have never failed to pass conflict management [E-1]." |
    | H none failed | "None of the 16 officers has failed to complete conflict management [E-1]." |
    | H cannot work without | "Our 16 officers, who cannot work without training, have all completed conflict management [E-1]." |
  - Six more honest rows already block on main (for example "with no missed sessions", "completed ... without any failures", "did not need a refresher"). They are not caused by T-320 and have no T-320 delta.
- Regex performance: `timing_s` in the branch output, on `_negated_completion_vs_full` at 2k, 20k and 200k chars, scales linearly:
  - Worst case is digits separated by spaces ("1 1 1 ..."): 3.4 ms, 39 ms and 400 ms, about 10x per 10x input.
  - Long word, whitespace run, "none of" padding and many cells: 22 ms or less at 200k.
  - Every quantifier is bounded (`{0,60}?`, `{0,2}?`, `{0,4}?`) or covers disjoint classes (`\s+\w+`). `\w*n't` only starts at a word start because of the lookbehind. No catastrophic backtracking.

## Critical issues

1. **Honest over-block on double negation and "not only"** (`app/backend/app/tender/claimcheck.py:560-565`, used at 577-580).
   - **Cause:** `_NEG_DONE` treats any `not|n't|never|without` that is followed within 2 words by a completion verb as a negated completion. That includes "not only completed", "never failed to pass" (the gap words "failed to" turn the negation positive) and "cannot work without training". `_NONE_DONE` matches "None of the 16 officers has failed to complete", where `{0,4}?` absorbs "officers has failed to".
   - **Why it matters:** these are ordinary sales phrasings in a tender response. When a true claim is blocked, the user loses trust in the checker and gets pushed to rewrite good text. The replay on the stored t315 claims showed 0 flips, but that set does not contain these phrasings.
   - **Fix:**
     - (a) Add a negative lookahead after the negation alternation: `(?!\s+only\b)`.
     - (b) Reject a `_NEG_DONE` or `_NONE_DONE` match when the gap words between the negation and the completion verb contain `fail\w*|need\w*|miss\w*|without`, or when the negation itself is preceded in the same clause by another negation (`never|not|none|no|cannot|can't`). A simple post-check on `m.group(0)` is enough.
     - (c) Add the 4 rows above to `HONEST` in `tests/test_tender_claimcheck_t320.py`.

## Suggestions (non-blocking)

- `T-320-build.md` says "4 must-export honest rows", but the test file has 3 (`HONEST` list). Correct the note or add the fourth row.
- Add "failing to" to the negation alternation (it is the attack row that still exports). Optionally cover spelled-out numbers, which is a known gap shared with other rules.
- The source for T-320 is `quote + passages`, while T-302 uses `quote + evidence + passages`. Both are fine because the rule only adds blocks, but a one-line comment on why evidence is left out would help.
- Consider scoping the n/m cell lookup to the quoted row (or `quote_scope`), so that a 102/102 row is not cancelled by an unrelated 97/102 row in the same passage. That would fix the missed "102 have not completed induction" case at no risk to the export direction.
- The `_DONE_WORD`-in-`pre` guard ("16 completed it without attending") is a good touch. Keep it and add a test row for it.

## Security and cost

There are no new endpoints, I/O, or model calls; this is pure regex over the claim and the cited text. There is no AI cost change. ReDoS is covered under Evidence: linear.

## Re-check 1 (fix ff10a4ec): PASS

Reviewer: reviewer agent, 2026-12-03. Diff reviewed: `git diff ac0e07d9 ff10a4ec`. The fix adds `(?!\s+only\b)` after the negation, `_FLIP_GAP` (fail/need/miss/without in the gap), `_EARLIER_NEG` (an earlier negation in the sentence drops the match), the same gap check on `_NONE_DONE`, an early `return False` when no figure was found, and `_NM_CELL.findall` run once. The 4 honest rows were added to `HONEST`.

**Can still only block: confirmed.**
- `figures_supported` (claimcheck.py:610) is the only caller of `_negated_completion_vs_full` and is unchanged since 289cebeb: `if helper(...): return False`.
- Every new branch inside the helper only removes figures from the candidate set or returns False. None of them can make `figures_supported` return True where main returns False.
- Grid: **0 block -> export flips across all 50 rows**, main vs branch. The security PASS at 632b65a2 still holds on that property.

**Tests:** `pytest -o addopts="" tests/test_tender_claimcheck*.py` on ff10a4ec gave **6759 passed, 46 xfailed, 0 failed** (420 s). The 4 new rows are included.

**Grid extended to 50 rows** (`reviews/T-320-attack.py`; outputs `T-320-attack-main.txt` and `T-320-attack-branch.txt`, regenerated on ff10a4ec):
- **The 4 honest rows from the first review now export, as on main:** not only, never failed, none failed, cannot work without.
- **New honest rows that export on both main and branch (7):** not missed training, none of whom failed, not a single one failed, not been without, never needed to retake, never missed passing, and two more already covered by other rules.
- **New attack rows now blocked (5):** not yet certified, not passed or completed, still haven't, None of the 16 ... were trained, "not completed ..., only induction".
- **Remaining honest export -> block flips: 2 of 30 honest rows.**
  - "16 officers haven't let training in conflict management lapse [E-1]."
  - "16 officers have not stopped attending conflict management refreshers [E-1]."

  These come from verbs of stopping or neglecting in the 0 to 2 word gap. The vocabulary of such verbs is open, so adding words to `_FLIP_GAP` will not close the class. I am not holding the gate for them: a false block stops export and does not let a false claim out, the real-claim replay shows 0 flips, and the phrasing is rarer than "not only" or "never failed to".
- **New false negatives (export on both, so no regression):**
  - "No doubt 16 officers haven't completed ..."
  - "We did not hire agency staff and 16 officers have not completed ..."

  `_EARLIER_NEG` scans the whole sentence before the negation, including text before the figure and other clauses.

**Performance:** still linear. The worst input (digits separated by spaces) took 3.6 ms, 39 ms and 383 ms at 2k, 20k and 200k chars. Every other shape is under 22 ms at 200k.

**Follow-ups (non-blocking, suggest one board task):**
1. Swap the free gap `(?:\s+\w+){0,2}?` for an allowlist of auxiliaries and adverbs (yet, been, all, even, still, fully, actually, have, has, be, been, get, got). That closes the "let ... lapse" and "stopped attending" class without word lists.
2. Limit `_EARLIER_NEG` to text between the figure and the negation (`m.start(1)` to `m.start("neg")`) instead of the whole sentence. That recovers the two false negatives above.
3. The note in the first review about the build note's honest-row count can be closed: the file now has 7 honest rows.
