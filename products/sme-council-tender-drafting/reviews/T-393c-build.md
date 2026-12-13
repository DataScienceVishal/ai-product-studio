# T-393c build note: test hygiene

Branch `p/sme-council-tender-drafting/T-393c`, test-only, no product code changed.

## Changes
1. `app/backend/tests/test_migrations.py`, `test_pack_is_sample_migration_backfills_old_sample_packs_and_downgrades`:
   removed both `SET LOCAL session_replication_role = replica` (superuser only). The test now inserts a real
   `tenants` row (id, name, created_at) at revision 0021 and uses that tenant_id for all packs, including the
   post-upgrade insert (rolled back as before). No other `session_replication_role` use exists in the backend.
   Downgrade to 0021 still passes: tenants predates 0021, and the pack count assertion (3) holds.
2. `app/frontend/src/pages/tender.test.tsx`, "clears the upload notice when sample data is loaded...": `uploadWait.scale = 0`
   is now reset to 1 in try/finally.

## Verification
- Postgres 16 local, role `tnosu` (rolsuper = f, CREATEDB), `TEST_DATABASE_URL=postgresql+psycopg://tnosu:tnosu@localhost:5432/tender_test`.
- `pytest tests/test_migrations.py`: 6 passed as non-superuser. The old test, stashed back in, FAILED as that same role (proves the fix).
- `npx vitest run src/pages/tender.test.tsx`: 137 passed. Full `npx vitest run`: 14 files, 459 passed. `npx tsc --noEmit`: clean.
- Full backend `python -m pytest` on the committed tree (f3b2902f), non-superuser role: 13900 passed, 77 skipped, 31 xfailed, 0 failed/errors (~27 min).
  Counts taken from the progress dots because pyproject `addopts = "-q"` plus `-q` suppresses the summary line.
