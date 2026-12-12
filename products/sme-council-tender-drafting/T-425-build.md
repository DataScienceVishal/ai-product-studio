# T-425 build note

Branch `p/sme-council-tender-drafting/T-425`. Follow-ups S1 to S3 from the T-424 review. No merge to main.

## What changed
- S1: `app/backend/app/errors.py` maps pydantic `string_too_short` and `too_short` (using `ctx.min_length`) to plain sentences with the field label, as `string_too_long` already was: min 1 gives "<Label> can't be empty."; more gives "<Label> is too short (at least N characters)." (or "items" for lists). New `tests/test_errors_too_short_t425.py` (3 tests): the pydantic type/ctx premise, the mapped sentences for string and list fields on a tiny app (real pydantic output), and a real route (`POST /api/packs` with an empty title gives "Pack title can't be empty.").
- S1 client: `api.ts` `problemText` keeps only a fallback for pydantic's real string text ("String should have at least N character(s)"); the dead List/Value/Set/Tuple alternatives are gone. Vitest uses the real string text for the fallback, and the server's finished sentences (including the list ones) for pass-through.
- S2: `tests/e2e/tender_inputs.cjs` try body re-indented (whitespace only; `node --check` ok).
- S3: `test_within_one_script_the_better_match_ranks_first` in `tests/test_tender_indic_evidence.py`: two Hindi documents, weaker uploaded first; the document matching both query words ranks first.

## Verification (local Postgres 16 on port 5442, torn down afterwards; venv from requirements-dev.txt)
- Targeted: `pytest tests/test_errors_too_short_t425.py tests/test_tender_indic_evidence.py tests/test_field_labels_t417.py`: all passed.
- Full backend with `--junitxml`: tests=13697, failures=0, errors=0, skipped=96 (65 skip + 31 xfail in T-424), so 13601 passed (T-424: 13597, plus 4 new tests).
- Frontend: `npx vitest run` 12 files, 352 passed; `npx tsc --noEmit -p .` exit 0; `npm run build` ok.
- E2E (`PYTHON=<venv python> E2E_DATABASE_URL=...:5442/starter_e2e NODE_PATH=$(npm root -g) bash scripts/e2e.sh`): exit 0, 19 `E2E PASS`, 0 `E2E FAIL`, 0 `GAP`.
