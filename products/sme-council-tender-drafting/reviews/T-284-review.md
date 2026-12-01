# T-284 review: FLAG_TEXT coverage for NOTE_CODES, plus T-281 suggestions 3 and 5

Branch `p/sme-council-tender-drafting/T-284` at `9ad1a6fc`, diff `main...HEAD` (3 files, +30/-4). Reviewer: reviewer agent.

## Summary

- **T-284 test** (`app/backend/tests/test_tender_caps_t253.py:357`): `test_every_note_code_has_plain_english_flag_text_in_the_frontend` reads `frontend/src/pages/tender.tsx`, pulls out the `FLAG_TEXT` object, and checks that every `runner.NOTE_CODES` code has a non-empty entry that is not just the code with spaces. That is exactly what the board task and T-282 suggestion 2 asked for.
- **T-281 suggestion 5** (`:350`): the identity check `extract.runner is runner`, which was always true, is replaced by `test_note_codes_values_are_the_wire_codes`. It pins `CAP_REACHED`/`BACKSTOP_REACHED` and the `NOTE_CODES` set to their wire strings. The builder chose not to add a grep-on-source test because the cap and backstop tests in the same file already cover what extraction does. I agree: those tests catch a wrong code on the task or the rows, and a grep test would only catch a matter of style.
- **T-281 suggestion 3** (`app/backend/app/routes/tender.py:394`): the backstop 409 now opens with the same clause as the extraction notice (`tender.tsx:413`, "This pack has reached its limit of stored items, including removed ones"). It then gives advice that fits the add flow ("Edit or restore a removed item instead, or start a new pack for this tender"). The two live-cap 409s (`:389`, `:420`) are a different limit and correctly stay as they are. No backend or frontend test asserted the old sentence, and the existing assertion (`"removed" in message`, `test_tender_caps_t253.py:286`) still holds.

## Parser robustness (mutation checks on a scratch copy; the worktree was never edited)

| Mutation in `tender.tsx` / `runner.py` | Result |
|---|---|
| none (baseline) | 2 passed |
| delete the `backstop_reached` line | FAIL: `backstop_reached has no FLAG_TEXT entry` |
| rename `const FLAG_TEXT` (block moved or renamed) | FAIL: `FLAG_TEXT block not found` |
| switch the block to single quotes (parser sees zero keys) | FAIL on the sanity assertion `{"cap_reached","quote_unverified"} <= set(entries)` |
| value set to `"backstop reached"` (jargon) | FAIL |
| add `"page_skip"` to `NOTE_CODES` with no FLAG_TEXT | FAIL (both tests) |
| comment out the line with `// backstop_reached: "..."` | **passes** (see suggestion 1) |

So the parser fails loudly when the block moves, is renamed or changes quoting. It cannot pass silently with zero keys.

## Evidence

- Backend full suite on the head tree `9ad1a6fcdf547f332b256202ce4818810b821288` (clean worktree, local Postgres, ephemeral per-run DB): `4703 passed, 1 skipped, 8 xfailed in 751.28s (0:12:31)`, exit 0. The T-257 pytest was running at the same time from `/tmp/claude-0/v257`. The conftest gives each run its own database, and there were no collisions, so no reruns were needed.
- `tests/test_tender_caps_t253.py` alone: 44 passed.
- Frontend: `vitest run` gave 7 files and 271 tests passed. `tsc -b` is clean.

## Critical issues

None.

## Suggestions (non-blocking)

1. **A commented-out entry gives a false pass.** `re.findall(r"\b([a-z_]+):\s*\"...\"")` also matches inside `// key: "..."`. Strip `//` line comments from `m.group(1)` before parsing, for example `re.sub(r"//[^\n]*", "", m.group(1))`. The risk is low: the T-282 frontend test checks the rendered `backstop_reached` text, but not that of any future code.
2. The new test takes the `client` fixture but never uses it, so it builds the app and DB for nothing. Drop the parameter.
3. No test pins the new backstop 409 advice ("start a new pack"). Consider asserting `"new pack" in message` next to `:286`, so the wording stays in line with the extraction notice.

## Verdict

**PASS**
