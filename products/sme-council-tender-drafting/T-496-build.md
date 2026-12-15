# T-496 build: T-495 review follow-ups (F-1..F-4, housekeeping)

Branch `p/sme-council-tender-drafting/T-496`. Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t496.py` (72 rows).

## What changed
- F-2 (priority): `_SCALE`, `_UNREAD` and `_STACK` now take any whitespace run (str `\s*`, NBSP included) and an optional bracket or dash (`( [ - en-dash em-dash`) before the word. A READ word behind a bracket or dash ("£5 (m)", "£5 - bn") is unreadable (fail closed). `_NUM` takes spaces, tabs and NBSP between the pound sign and the digits ("£ 5 bln" is the pound figure £5; before, it was a bare 5 and leaked). Group numbers of `_NUM` are unchanged.
- F-3: plurals `blns`, `tns`, `grands`, `mrds` join the unread set.
- F-1 (decision): after a READ scale word (m, k, bn, million ...), `bill`, `grand` and `mi` no longer stack, so "£5m bill", "£2 million bill", "£5m grand total", "£5m mi" read as £5m and export when the evidence supports £5m. All other unread words still stack ("£5m bln", "£5m thou", "£5m bil", "£5m mrd" block). Implemented with a separate `_UNREAD_STACK_UNIT` list. "Grand Prix" is not a scale word (`grands?(?!\s+prix\b)`). Plain "£5 bill", "£5 grand", "£5 mi" stay the declared T-495 honest blocks.
- F-4: `_UNIT_ALT` knows blns?, bns, bil, bills?, grands?, thou, mrds?, tns?, lakhs?, crores?, so "(excess £5 bln)" is a different-role figure (blocks as for other unknown units). `b` and `mi` are left out of `_UNIT_ALT` on purpose (too short, would catch ordinary text after a stray comma).
- Housekeeping: T-495-build.md row count corrected (326); unused `sp` arg removed from `_spell`; NBSP written as ` ` in t495 SPACINGS.

## Grid (invented pairs must block): main vs branch
`grid_pairs()` in the t496 test file: 33 words x 9 whitespace runs (none, space, 2 spaces, 3 spaces, tab, NBSP, NBSP+space, space+NBSP, newline) x 9 separators (none, (), (, [], "- ", -, en-dash, "em-dash ", " ( )") x 3 pound prefixes ("£", "£ ", "£NBSP"), each against bare "£5" in both directions, honest read forms ("£5bn", "£5  m") excluded = 15,714 pairs.
- main: 10,230 exported (leaks), 5,484 blocked.
- branch: 0 exported, 15,714 blocked.

Wide comparison (168,653 pairs: 5 numbers x 5 scale suffixes x 10 separators x 40 unit words/phrases, both directions plus identical-text, against 8 plain figures; script not committed, run against a worktree of origin/main):
- export->block 10,170; block->export 944.
- All 944 block->export are intended honest changes: 720 F-1 (read scale then bill/grand/mi), 146 "Grand Prix", 66 whitespace-run read scales ("£5  m" = £5m, "£5  million" and so on, previously one space only, so "£5  m" vs "£5m" blocked), 12 "£5  thousand"/"£5,000  thousand" (same). I checked each category by value: none changes a figure's value.
- Honest cost: identical-text pairs 9,925, main exports 7,750, branch 4,220. Ordinary words are untouched (per hour, each, of turnover, miles, billing, bills, bonus, (per hour), - bonus: 1,950 of 1,950 export on both trees). The new blocks are scale-word variants: unread words after a wider separator, and read/unread words behind a bracket or dash ("£5-m", "£5 (b)", "£5-bn"), plus plain "£5-bill", "£5(grand)" style forms. These are fail-closed by design.

## Tests (venv from requirements-dev.txt + pytest-xdist, local Postgres started, role `studio`)
- t496 + t495 + t493 + t490c + t492: 708 passed.
- FULL `pytest -o addopts="" -q -p no:randomly -n 8 tests` from app/backend on the branch tree: **15,963 passed, 73 skipped, 55 xfailed, 0 failed** (419 s). Main was 15,891 passed; the +72 are the t496 rows.

## Decisions
- F-1: read scale then bill/grand/mi reads as the scaled figure (reviewer's recommended option). Invented forms still block because bill/grand/mi are not multipliers.
- "£ 5" (space after the sign) is now a pound figure. This widens recognition (more figures are checked), always in the stricter direction; the full suite is green.
- Bracket or dash before a read word makes it unreadable instead of read: choose fail closed over guessing "£5 (m)".

## Risky for the reviewer
- `_NUM` change (affects every caller): group indexes unchanged, but a figure's `m.start()` is now at the pound sign when spaces follow it.
- "£5-bill", "£5 (b)", "£5-m" style honest text now blocks (declared above).
## Not done
- Other currency signs and "5 pounds bln" spellings are unchanged.

## Re-check 1 fixes (reviewer CHANGES, reviews/T-496-review.md)
- C-1: `_SCALE` takes only horizontal whitespace (`[ \t ]*`), never a line break. A read word that `_SCALE` did not take (after a line break, or a spaced capital initial: `_scale_at` refuses `\s+M&S` and `\s+M. Smith`) is now UNREADABLE in `_UNREAD` (fail closed). So evidence `£5\n\nM. Smith`, `£5\n\nM&S`, `£5  M&S`, `£5 M&S`, `£5\nM&S`, `£5\r\n\r\nK. Jones` no longer back `£5m` (the last three single-gap forms also exported on main: F-5 closed). Decision: multiple spaces before a plain `m`/`k` still scale ("£5  m" = £5m), but not before `M&S` or `M.` + capital. Declared honest blocks: `£5 M. Smith` and `£5 \n million` on identical text.
- C-2: after a read scale, `bill`/`grand`/`mi` are skipped and `_STACK` is re-tried behind them (`£5m bill bn`, `£5m grand k`, `£5m bill bln`, `£5m grand thousand`, `£5m bill grand k`, `£5m bill (bn)` block both ways and against themselves). `grand` right after `k`/`thousand` stacks (`£5k grand`, `£5 thousand grand` vs `£5,000` block). `£5m grand total` and `£5m bill` still export.
- S-1: `_BR` refuses a parenthesised single letter (not k, not m) closed and followed by `£` or a digit: `(a) £5,000 (b) £6,000` now exports on identical text. `£5 (b)`, `£5 (m) £6`, `£5 (k) £6`, `£5 (bn) £6` still block.
- Tests: t496 now 98 rows; t496+t495+t493+t492+t490c = 736 passed. FULL suite on the exact tree: **15,991 passed, 73 skipped, 55 xfailed, 0 failed** (388 s). The 15,714-pair grid still exports 0.
