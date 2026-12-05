# T-343 build note: T-342 review lows

No live model calls, no spend; everything offline.

- L1 (eval/ledger.py): a live `Ledger` must now be the committed file (`eval/<pinned name>`, compared after `resolve()`), not just carry the right name. A copy in another directory is refused. Test-only escape (T-356: now the module attribute `ledger._TEST_ALLOW_ANYWHERE`, was env `STUDIO_LEDGER_TEST_ANYWHERE=1`), set by an autouse fixture in `app/backend/tests/conftest.py`; the name check still applies. Dry ledgers stay exempt.
- L2 (eval/t340_live.py): `remaining()` returns 0.0 when the phase's group is closed, so `check_preflight` raises and `preflight` prints REFUSED (exit 7), never "OK to start".
- Nit: unknown approval now says "no ledger file is pinned for approval 'Q-99' in ledger.APPROVALS".
- Tests (tests/test_eval_ledger_q23.py): copy-elsewhere refused without the flag (incl. `..` path; symlink to the committed file allowed), closed-group preflight, unknown-approval message.
- Risk: any new test that builds a live Ledger in a temp dir relies on the conftest fixture; production code must not set the env var.
