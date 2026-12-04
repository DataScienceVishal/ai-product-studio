# T-330 build note: T-327 review follow-ups (claimcheck `purpose_phrase_missing`)

Branch `p/sme-council-tender-drafting/T-330` from origin/main. Offline, no model calls.

## Changed (`app/backend/app/tender/claimcheck.py`)
1. Compounds: every part of a hyphenated compound must be backed, except non-last modifier parts in `_COMPOUND_FREE_MODIFIER`
   (short low high long full part fast quick round same next all multi cross pre post non self). The 8 misses of Re-check 1 now flag;
   short-notice and low-cost pass. `-wide/-based/-led/-related/-specific/-level` keep the earlier rule (one earlier part backed).
2. `for the purpose(s) of <determiners> noun` : determiners are consumed after `purpose(s) of`, so the noun is tested.
3. `for X, Y and Z` / `or`: items after the first (max 2 words each) are tested too. An item that starts with a determiner or holds a
   `_FOR_CUT` word is treated as a new clause and ignored. Limit: a verb not in `_FOR_CUT` after "and" ("and staff arrive") can look like an item.
4. A leading `if/when/whenever/where/once/after/before/until/while/unless` is dropped; what follows is tested. "for if." / "for whenever." no longer flag.
5. T-326 probe scripts: NOT FOUND (NEXT-T-326.md and T-326-review.md say the reviewer's probe.py/probe2.py lived in a scratchpad, never committed;
   no file matched on disk or in git history). Skipped.
6. Nits: `old_added_purpose_missing` in test_tender_claimcheck_t329.py marked replaceable; `_AbsCtx._near` memo key comment (must include window size if near_negator takes one).

## Tests
New `app/backend/tests/test_tender_claimcheck_t330.py`: 32 tests (8 review misses, free modifiers, purpose-of determiners, lists, conjunction tails, honest phrases, linear time).
t326 + t329 + t330 files: 134 passed.

## Honest cost (`PYTHONPATH=app/backend python3 eval/t326_measure.py`, from the product dir)
- origin/main: 1288 supported claims, 8 newly flagged, qa-honest 0 of 168.
- this branch: 9 newly flagged, qa-honest **1** of 168. The new flag is the list "for payroll, right-to-work checks and TUPE administration"
  (L3/E2): "checks" is in no cited passage. This is the list rule working as asked, but it is a small honest-draft cost; reviewer to decide.
  Possible softening if unwanted: skip generic list-item nouns like "checks".

## Full suite (final tree, `cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres from scripts/test-env.sh)
9277 passed, 2 skipped, 46 xfailed, 0 failed (367 s).
