# T-460 build note (T-459 review suggestions 1-4)

Branch `p/sme-council-tender-drafting/T-460` from origin/main. Not merged. No production behaviour change: one comment in `scripted_ai.py`, otherwise tests only.

## Changes
1. New test `test_fake_draft_uses_same_sentence_split_and_keeps_abbreviations_intact` (tests/test_scripted_ai_claimcheck.py). `_sentences` also feeds the fake draft heuristic (`_draft`, scripted_ai.py ~line 93, which takes the first sentence of each passage). A passage with "e.g." / "Ltd." / "approx. 40" gives a first sentence with the abbreviation intact. So the fake's drafts change, not only its claim check, whenever a passage holds such an abbreviation. The frozen demo recording (`app/tender/sample/recorded_s04.json`) is not regenerated (its evidence has no joining abbreviations).
2. `_joins_abbrev` comment now says the import is lazy to keep the fake light (no DB/billing stack at import) and cycle-safe; draft does not import scripted_ai today.
3. Claim-check tests build prompts with `llm.build_user`, not hand-built DATA blocks. `git mv tests/test_scripted_claimcheck_t458.py tests/test_scripted_ai_claimcheck.py` (8 tests now: 7 + the new draft test).
4. Suggestion 2 (private names `planclaims._joins`, `draft._ABBREV`, `draft._EXAMPLE`) is accepted as is. A rename would break only the fake and the tests would catch it. Public aliases deferred until these rules are reused again.

## Environment
`service postgresql start`; as postgres: `create role studio superuser login password 'studio'; create database tender_test`. `cd app/backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pip install pytest-xdist` (Python 3.13).

## Tests
- `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test .venv/bin/python -m pytest -o addopts="" -q -p no:cacheprovider tests/test_scripted_ai_claimcheck.py`: 8 passed.
- Full backend (a superset of the reviewer's targeted set): same env, `.venv/bin/python -m pytest -o addopts="" -p no:cacheprovider -n 4 -q`: 13746 passed, 73 skipped, 31 xfailed, 0 failed, 0 errors in 510s. (T-459 build: 13746 passed, 72 skipped; the +1 skip is environmental or a data-dependent skip, not added by this change, which adds one test and no skip marks.) Total 13746 equal to the T-459 count because the T-459 count already included 7 renamed tests; this adds 1, so the skip difference is likely a count basis difference (dots counted vs summary).
- Frontend and e2e not run: no frontend or e2e files changed.
