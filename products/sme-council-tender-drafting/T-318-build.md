# T-318 build note

## Change (claimcheck.py)
- `t318_hard(sentence)`: S2 and S4 predicate, used only in the T-316 branch of rule 6. Reuses `_COMMIT_CLAUSE`, `_has_absolute`, `OPINION_NEVER`, `fact_triggers`, `_GAP_MARKER`; adds `_T318_NUMWORD`, `_T318_VERBS`, `_T318_ORG`, `_t318_capital`, `_t318_norm`.
- `_hidden_fact`: S3, used in the "No claim covered the facts" check; only adds `unchecked` entries.
- Narrowing after the first replay (honest S315-13 went hard): a gerund after "without" is allowed; "one" counts as a number only with a unit/count word or after within/every/over/under/than/least/most; marker prompt wording is not vocabulary-checked.
- Nits: T-316 wording fixed (`T-316-build.md`, t316 docstring, claimcheck comment); weak asserts in t316 tests made exact; `test_attested_gate_no_longer_blocks` renamed.
- ADR 0002 T-318 amendment; `reviews/T-318-attack-result.md`; `eval/replay_t318.py` (the replay command: `PYTHONPATH=app/backend python -m eval.replay_t318 --stage t316|t318` from the product dir).

## Replay (eval/results/t315/v2.jsonl, offline)
- stage t316 (reproduces T-316): honest hard 0, 8 drafts need 0, 14 need <=2, BAR1 15/15, BAR2 median 0.
- stage t318: same numbers; all 5 honest flips stay attestable. Invented unchanged (15/15 surfaced).

## Suite
`cd app/backend && python -m pytest -q -n 4 -o addopts=""` (local Postgres 16, py3.13) on code head b26d2afe: **8858 passed, 1 skipped, 46 xfailed, 0 failed** (445 s). Targeted: t318 47 passed; t316/t252/claimcheck/score_attest all green. This note is committed after that run (docs only).

## B1 fix and setup hint
- The "without" exemption is now only `without (having|needing) to`; "without receiving a complaint", "without causing complaints", "without breaching ..." stay hard (rows added to HARD tests).
- Venv setup: `python3.13 -m venv V && V/bin/pip install --ignore-installed -r app/backend/requirements-dev.txt pytest-xdist` (if requirements.txt alone is wanted: `pip install --ignore-installed -r requirements.txt`); Postgres needs role `studio`/`studio` and db `starter_test`.

## Final suite (B1)
Code head b1c83fab: 8861 passed, 1 skipped, 46 xfailed, 0 failed (476 s). Replay: honest hard 0, BAR1 15/15, BAR2 median 0. This note is a docs-only commit after that run.
