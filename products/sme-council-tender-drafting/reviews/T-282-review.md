# T-282 review: backstop_reached row flag

Branch `p/sme-council-tender-drafting/T-282` at `cc1b512b`, diff against `origin/main`. Reviewer: reviewer agent.

## Summary

Small, focused change that does what the T-281 review asked:

- `app/backend/app/tender/extract.py:459` decides the note with `room_total <= room_live`, so on a tie the code is `backstop_reached`.
- `extract.py:466` adds the same `note` as the row flag, so rows written by a run that hit the backstop no longer say `cap_reached`. `note` is only read under `if capped:`, and it is always set in that branch, so it can never be unbound.
- `app/frontend/src/pages/tender.tsx:341` adds plain-English text for the flag. It is consistent with the pack-level `backstopNoticeText` and differs from the "checklist is full" text.
- `DESIGN.md` (threat table, abuse and cost row) documents both codes, the tie rule and the row flag.

**Tie semantics are correct.** When `room_total == room_live`, both limits bind. Removing an item turns a live row into a removed row: that frees live room, but total room stays the same, so the next run would still stop at the backstop. Advising "remove items and run again" (the `cap_reached` text) would therefore be wrong, and choosing `backstop_reached` is right. When both rooms are negative or zero, `room = 0`, nothing is written and the pack note is the only signal. That is fine.

## Evidence

- `tests/test_tender_caps_t253.py`: 43 passed on the branch.
- With main's `extract.py` restored: `test_extraction_respects_the_total_rows_backstop` and `test_extraction_tie_between_limits_picks_backstop` fail.
- With only `<=` changed back to `<`: just the tie test fails, so the test pins the tie rule itself.
- Frontend `src/pages/tender.test.tsx`: 64 passed. With the `FLAG_TEXT.backstop_reached` line removed, the new T-282 test fails (1 failed, 63 passed). `tsc -b` is clean.
- Full backend suite (serial, local Postgres): 4683 test ids collected. The run exited cleanly and `.pytest_cache` lastfailed is `{}`, so 0 failed. This matches the build note: 4674 passed, 1 skipped, 8 xfailed.
- The worktree was restored after each mutation check (`git status` clean).

## Critical issues

None.

## Suggestions (non-blocking)

1. Rows written by earlier capped runs, before this change, still carry `cap_reached` even when the backstop was the binding limit. Untouched proposed model rows are deleted and rewritten on the next extraction run. Rows the user has confirmed or edited keep the old flag, but the wording still makes sense for them. No migration is needed; this is noted only for completeness.
2. Add a short comment or a `NOTE_CODES`-based assertion in a test so that any future note code also needs a `FLAG_TEXT` entry. The frontend fallback (`f.replace(/_/g, " ")`) would otherwise quietly show "backstop reached"-style jargon.

## Verdict

**PASS**
