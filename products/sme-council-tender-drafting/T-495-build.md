# T-495 build: unread bln/grand/thou scale words fail closed

Closes F-1, S-1, S-2 of reviews/T-493-review.md.

## Change
- `app/backend/app/tender/claimcheck.py`: `_UNREAD_UNIT` gains `bln|bns|bil|bill?|grand|thou|mrd|lakhs?|crores?|mi`. Same T-493 mechanism: after a pound figure (glued, space, NBSP, any case) the figure is unreadable, so a claim blocks and evidence backs nothing. Whole words only (`\b`). `bn` is NOT in the list (still read, so "£5 bn" = "£5bn"); `bns` is, `bn` would have broken it. Values are not read (bln, grand), failing closed is enough.
- New `tests/test_tender_claimcheck_t495.py` (326 rows; corrected from 362 in T-496): each new word x 3 spacings x 3 casings, both directions vs "£5"; vs other spellings (m, 5,000,000, bn, k, thousand, million); honest restatements still export; S-2 pins.
- TESTPLAN.md line.

## Honest cost
Still export (identical text both sides): £5 per hour, £5m of turnover, £250 each, £5 by, £5 bonus, £5 miles, £5 mileage, £5 to be paid, £5 billing, £5 grandparents, £5 thousand, £5 million, £5 billion, £5 bn vs £5bn, £12.5m turnover, £5 million in mill fees, £5 bonds, £5 thousand miles.
New deliberate fail-closed blocks (pinned): "£5 bill" (an invoice, now blocks), "£5 mi", plus the S-2 rows "£5 b/f", "£5 b", "£5 mill hire" (pinned as asserting block, with a comment).

## Grid (main vs branch, apply_rules, claim "We hold insurance of X [E-1]." vs same sentence with Y)
217 spellings of "£5<unit>" (28 existing units/phrases, 12 new words, upper and capitalised new words; glued, space, NBSP) = 26,569 pairs.
- main exports 10,234; branch 1,399. 8,835 export->block, 0 block->export.
- All 8,835 involve a new word; 0 changes between pairs without a new word (no new honest blocks except the new words). 0 branch exports involving a new word (main: 8,835).

## Tests (venv from requirements-dev.txt plus pytest-xdist)
- t495 + t493 + t490c + t492: 636 passed.
- `-k "claimcheck or tender"` full from app/backend: 14,883 passed, 72 skipped, 55 xfailed, 0 failed.
- Remainder of tests dir (`-k "not (claimcheck or tender)"`): 1,008 passed, 1 skipped.
- Environment: local Postgres was down; started it and created a local `studio` role (superuser) as conftest needs.

## Not done
The extra-figure check (`_UNIT_ALT`, e.g. "(excess £5 bln)") does not know the new words; same as main (F-2 area). Noted in the test file.
