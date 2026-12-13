# T-445 + T-455 build note

Branch `p/sme-council-tender-drafting/T-445` (from origin/main). Not merged.

## Changes
- F-1: one rule for "confirmed question with no draft": `app/backend/app/tender/draft.py:519-541` (`confirmed_questions`, `undrafted_clause`, `count_undrafted`, `draftable`). The check route uses `count_undrafted` (`routes/tender.py:648`).
- F-2: the tenant drafts subquery is a correlated `NOT EXISTS` (`draft.py:524`), not `NOT IN`.
- F-3: `checkDescribedBy` (`frontend/src/pages/tender.tsx:55-57`, used at ~420): the check button points at every visible hint (`ai-hint`, `check-hint`).
- F-4: the steps list already shows written numbers ("1.", "2.", "3." spans, so preflight's list-style none does not matter); both `<ol>` get `role="list"` (tender.tsx:412, 436).
- F-5: no code change needed. `runner.claim_next` takes over a `running` task with an expired lease (and fails it as `attempts_exhausted` once attempts hit MAX_ATTEMPTS), so a dead worker's draft task stops blocking the check. Proven by three tests in `tests/test_tender_t445.py` (takeover finishes the task; past attempts it is failed; a live lease is left alone). Note: it needs a worker polling (always true while the API runs with AI_WORKER_THREADS > 0).
- T-455: the source-order test is now a behaviour test on the JSON log output (`test_tender_trial_allowance_t447.py:112`, captures stdout from `create_app`, parses the JSON line, logger `app.config`).
- T-455: runner success path records `usage` (`runner.py:203, 232-238`); a mismatch with the handler's tally logs a warning (counts only). Existing fake handlers in `tests/test_tender_ai.py` now note usage through a `_billed` helper (4 tests adjusted).
- T-455: `scripts/e2e.sh:61` refuses a CR as well as LF; tested by running the extracted line in bash (`test_t455_e2e_sh_refuses_cr_and_lf_in_extra_env`).
- maintenance.py/demo_seed.py: no change, as agreed.

## Tests (final tree, Postgres 16 local, 4 shards on separate databases, `-o addopts=""`)
- Backend full suite: 13739 passed, 0 failed, 72 skipped, 31 xfailed (shards: 2774/8/13, 3262/36/6, 5359/0/0, 2344/28/12). The skips and xfails were there already; none added.
- Frontend: vitest 447 passed (13 files), 0 failed; `tsc --noEmit` clean; `npm run build` ok.
- New: `tests/test_tender_t445.py` (15 cases incl. parametrised), 3 new vitest cases in `tender.test.tsx`.

## Risk for the reviewer
- Success now records billed usage, so a handler that returns tokens without noting them in `TASK_USAGE` records 0. All real handlers go through `run_task`, which notes them.
