# Review: p/sme-council-tender-drafting/T-425 (head e85cd562)

Scope: S1 to S3 from `reviews/T-424-review.md`. Reviewed `git diff origin/main...e85cd562` (7 files, +174/-72) in a temporary worktree.

## Verdict: PASS

## Summary

- **S1 server (`app/backend/app/errors.py:64-68, 102-103`).** `string_too_short` and `too_short` are mapped from `ctx.min_length`, the same way `string_too_long` already is. A minimum of 1 gives "<Label> can't be empty.". A higher minimum gives "<Label> is too short (at least N characters|items)." The label comes from `field_label(name)`, so:
  - known names use `FIELD_LABELS` ("title" -> "Pack title", "q" -> "Search");
  - unknown names are humanized ("items" -> "Items", "token" -> "Token");
  - an empty path gives "This field".

  The sentence is built only from the fixed label table, the field path and an integer, so no raw validator text gets through. If `ctx`/`min_length` is missing, the handler falls back to pydantic's `msg` as it did before. That is no worse than main, and the premise test guards it.
- **S1 client (`frontend/src/api.ts:51-57`).** The dead List/Value/Set/Tuple alternatives are gone. The regex is now anchored to pydantic's real string text and kept only as a fallback. Sentences that end in `.` (all server-mapped ones) pass through unchanged, and vitest checks both paths.
- **S2 (`tests/e2e/tender_inputs.cjs`).** `git diff -w origin/main...e85cd562 -- '*tender_inputs.cjs'` is empty, so the change is whitespace-only (126 +/- lines without `-w`). `node --check` passes.
- **S3 (`tests/test_tender_indic_evidence.py:71-81`).** The weak document shares only the first query word (सुरक्षा). I ran a throwaway probe (not committed) and both documents come back with real scores: `[('hindi_strong.txt', 0.5667), ('hindi_weak.txt', 0.1001)]`. So the test genuinely checks ranking within one script, not just match versus no-match.

## Tests that test behaviour

- `test_real_pydantic_types_are_the_ones_we_map` asserts the real pydantic `type` and `ctx.min_length` for string and list fields. If a future pydantic renames either, this test fails loudly instead of the mapping silently going dead. This is the right guard.
- The tiny-app test runs real pydantic output through the installed handler. The route test hits `POST /api/packs` end to end.

## Evidence (run by the reviewer)

- Postgres 16 started on port 5444, then torn down. The Postgres on 5441 was not touched.
- `pytest tests/test_errors_too_short_t425.py tests/test_tender_indic_evidence.py tests/test_field_labels_t417.py`: 18 passed.
- Full backend suite (13697 collected): **13600 passed, 66 skipped, 31 xfailed, 0 failed** in 18m15s. The builder reported 13601 passed and 65 skipped; one extra environment-dependent skip here, and no failures.
- Frontend: `npx vitest run`: 12 files, 352 passed. `npx tsc --noEmit -p .` exits 0.
- No backend or e2e test asserts the old raw "should have at least" text (grep is empty).

## Critical issues

None.

## Suggestions (non-blocking)

- **N1.** The grammar is awkward for plural labels: "Pairs is too short (at least 2 items)." No real field has a list `min_length` above 1 today, so this is cosmetic. Something like "<Label> needs at least N items." would read better if one is added.
- **N2.** `bytes_too_short` (and `bytes_too_long`) are still unmapped. No current model uses bytes fields with length limits, so there is nothing to do now.
- **N3.** The build note says "No merge to main". That is the process: the merge happens after this PASS.

## Security / performance

There are no new endpoints, queries or data paths. The messages are built from a static label table and an integer, and React escapes the output, so there is no XSS or injection surface. There is no performance impact.
