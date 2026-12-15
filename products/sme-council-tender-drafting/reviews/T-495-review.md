# T-495 review: unread bln/grand/thou scale words fail closed

Branch `p/sme-council-tender-drafting/T-495`, head `9e084815`, reviewed against `origin/main` (`git diff origin/main...9e084815`).
Closes F-1, S-1 and S-2 of `reviews/T-493-review.md`.

**Verdict: PASS**

## Summary

One regex change. `_UNREAD_UNIT` in `app/backend/app/tender/claimcheck.py:345` gains
`bln|bns|bil|bill?|grand|thou|mrd|lakhs?|crores?|mi`, plus a new test file `tests/test_tender_claimcheck_t495.py` (326 rows). The words
fail closed after a pound figure through the same T-493 mechanism (`_unreadable_end` gives a unique token). This works in both
directions: a claim with the word blocks, and evidence with the word backs nothing. It applies glued, after one space, NBSP, tab or
newline, and in any case. Because `_STACK` is built from `_UNREAD_UNIT` (line 349), the words also make a stacked figure unreadable
("£5m bln", "£5m grand"). That is correct for invented figures, but it also causes the undeclared honest blocks listed under F-1 below.

- F-1 from T-493 is closed. Every word in the finding blocks against "£5" both ways on the branch, and exported on main.
- S-1 is closed: the behaviour is pinned both ways, against other spellings, and with honest rows.
- S-2 is closed: "£5 b/f", "£5 b" and "£5 mill hire" are pinned as deliberate blocks with a comment, together with "£5 bill" and "£5 mi".

## Evidence

### Tests (exact tree 9e084815, from app/backend, fresh venv from requirements-dev.txt + pytest-xdist, local Postgres up)
- `pytest -o addopts="" -q -p no:randomly -n 8 tests`, run 1: **1 failed, 15,890 passed, 73 skipped, 55 xfailed** in 554 s.
  The failure was the timing test `test_tender_claimcheck_t346.py::test_slice_b_adversarial_inputs_are_fast[raw-5000-comparative-repeat]`
  (0.82 s against a 0.5 s limit). It happened while I was running two other pytest processes on the same machine. It is load, not the change:
  - The same 106 `adversarial_inputs_are_fast` rows, rerun alone 3 times on each tree: 106 passed every time, on branch and on main.
  - The failing input timed directly, min of 5 runs: main 0.0252 s, branch 0.0257 s.
- Run 2, the same command on an idle machine: **15,891 passed, 73 skipped, 55 xfailed, 0 failed** in 447 s. This is the gating result.
- `tests/test_tender_claimcheck_t495.py` alone: **326 passed** on the branch. Copied onto main: **182 failed, 144 passed**, so the new
  tests do catch the bug they pin. (The build note says 362 rows; collection gives 326.)

### Probe grid (my own, `apply_rules`, claim "We hold insurance of X [E-1]." against the same sentence with Y, main vs branch)
- **Invented figures:** 21 spellings of the new words (bln, bil, bill, bns, mrd, grand, thou, lakh(s), crore(s), mi; glued, NBSP,
  capitalised, upper case, trailing `.`, `,`, `)`, `-`) against 9 other figures, both directions: 378 pairs. Main exports 378 of them;
  the branch exports **0**. No pair goes from block to export.
- **Word boundaries hold (identical text both sides, export on both trees):** £5 miles, £5 mile, £5 mileage, £5 billing, £5 billable,
  £5 bills, £5 bilateral, £5 bonds, £5 grandparents, £5 granted, £5 grands, £5 thousand, £5 thousands, £5 billion, £5 bn, £5bn,
  £5 bn's, £5 though, £5 thoughts, £5 minimum, £5 mid-year, £5 mrds, £5 thousand miles, £5 million in bills, £5 million phone bill,
  £5 per bill, £5 a bill, £5 off your bill, £5-bill. Bare (non-pound) "5 bln" and "5 grand" also stay as on main.
- **Declared honest blocks confirmed:** "£5 bill" and "£5 mi" changed from export to block; "£5 b/f", "£5 b" and "£5 mill hire" block on both trees.
- **Regex safety:** every alternative is a literal, behind an optional `\s?` and anchored `.match` at a fixed position. There are no nested
  quantifiers, so matching is linear. `_UNREAD.match` and `_STACK.match` at 2,000 offsets of 100k-char adversarial strings ("mmm...",
  " mill"x20k, " bill"x20k, "bln "x20k) take 1.6 to 2.0 ms in total. `fact_tokens` on a 2,000-repeat "£5 bln grand thou mi" text takes 29 ms on the branch and 32 ms on main.
  Note: `bil|bill?` is redundant (`bill?` already matches "bil"). It does no harm.

## Critical issues

None. Every behaviour change is in the fail-closed direction, and no invented figure exports with a new word in any form I tried.

## Findings

- **F-1 (low, honest cost, not declared): more honest blocks than the build note lists.** The note says the only new honest blocks are
  "£5 bill" and "£5 mi". Because `_STACK` (claimcheck.py:349) reuses `_UNREAD_UNIT`, a read scale followed by "bill" or "grand" also
  blocks. A standalone "grand"/"mi" before an ordinary noun blocks as well. Each of these blocks on the branch with identical text on both sides, and exported on main:
  - `£5m bill`, `£5 million bill`, `£5bn bill`, `£5 billion bill`, `£5k bill`, `£5m bill-paying`, `£5m bill`
  - `£5 grand total`, `£5,000 grand total`, `£5m grand total`, `£5 million grand prize`, `£5 grand prize`, `£5 Grand Prix`
  - `£5m mi`, `£5 million thou`, `£5 mi amigo`, `£5 mi-`
  "a £2m bill" (for example, "saved the council a £2m repair bill") is the realistic one. It is more likely in a tender than a bare
  "£5 bill". "£X grand total" is next. Both are the same decision as the declared "£5 bill", so the change is acceptable. But they should
  be declared and pinned, so that a later change is a decision and not a side effect.
  Fix: add `£5m bill`, `£5bn bill` and `£5,000 grand total` to `test_accepted_honest_fail_closed_blocks` and to the build note's honest
  cost. Alternatively, if the studio prefers, keep `bill` out of `_STACK` after a read scale (an invented "£5m bill" would still not export, because
  "bill" is not a multiplier, so "£5m bill" reads as £5m and is honest). The second option is a real choice. I recommend it for `bill` only, since
  "£5m bill" means £5m.
- **F-2 (low, already on main, not made worse): whitespace and punctuation variants bypass the whole unread set.** `\s?` allows only one
  whitespace character, so "£5  bln" (two spaces) exports against "£5" on both trees, as do "£5  mil", "£5  tn" and "£5  b". So do "£5 (bln)",
  "£5 - bln" and "£ 5 bln". These are the T-493 mechanism's limits, not T-495's. Fix: `\s*` (or `[\s ]{0,3}`) in `_UNREAD`,
  `_STACK` and `_SCALE` together, with a grid, because `_SCALE` changes what is read.
- **F-3 (low, new gap in the new list): plurals are not covered evenly.** "£5 blns" exports against "£5" (lakhs/crores are covered, bln is
  not). "£5 tns" is the same on main. Fix: `blns?`, `tns?`. Check "£5 grands" while doing it; it currently exports and is harmless English.
- **F-4 (low, declared, from T-493 F-2 area):** the extra-figure check (`_UNIT_ALT`, line 1138) does not know the new words, so
  "(excess £5 bln)" is handled as on main. The test file notes this correctly.

## Suggestions
- S-1: Correct the build note's row count (326, not 362).
- S-2: `_spell(w, sp, case)` in the test file never uses `sp`. Also, the third `SPACINGS` entry is a literal NBSP that looks like a space in
  most editors; write it as `" "` so the intent shows.
- S-3: Drop the redundant `bil|` from `_UNREAD_UNIT` (`bill?` covers it), or keep it and say in the comment that it is there for readability.

## Checklist
- Correctness: F-1, S-1 and S-2 of T-493 are closed. 0 invented-figure leaks across 378 grid pairs with the new words. The honest cost is
  fail-closed only and slightly wider than declared (F-1 above).
- Security: no new surface. This is a pure text check with no I/O.
- Performance: linear literal alternation. No measurable change (fact_tokens 29 ms vs 32 ms; t346 adversarial case 25.7 ms vs 25.2 ms).
- Maintainability: the comment on the change line is clear. The tests check behaviour (exported or not) in both directions and pin the deliberate blocks.

## Ranked follow-ups
1. F-1: pin "£5m bill", "£5bn bill" and "£5,000 grand total" as accepted blocks, or decide to exempt `bill` after a read scale (log the decision).
2. F-2: whitespace and bracket variants ("£5  bln", "£5 (bln)") bypass every unread word. This is pre-existing and the most realistic leak left.
3. F-3: `blns?`, `tns?` plurals.
4. F-4 (T-493 F-2): teach `_UNIT_ALT` the unread words.
5. S-1 to S-3: housekeeping.
