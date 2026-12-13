# T-393c review: test hygiene (is_sample migration test, uploadWait reset)

Branch `p/sme-council-tender-drafting/T-393c` vs `main`. Test-only diff: `app/backend/tests/test_migrations.py`, `app/frontend/src/pages/tender.test.tsx`, plus the build note. No product code changed.

**Verdict: PASS**

## Summary
Both T-393b asks are met.
1. `test_pack_is_sample_migration_backfills_old_sample_packs_and_downgrades` no longer uses `SET LOCAL session_replication_role = replica` (superuser only). It inserts a real `tenants` row at 0021 and points every pack at it, so the test now runs as a non-superuser and also goes through the real `tender_packs.tenant_id` foreign key.
2. The "clears the upload notice..." vitest case wraps its body in `try { ... } finally { uploadWait.scale = 1; }`, so a failing assertion can no longer leak `scale = 0` into later tests.

## Checks
- **Tenant insert matches the 0021 schema:** `tenants` is created in 0001 with `id` Uuid, `name` String(120), `created_at` timestamptz, all NOT NULL. No later migration up to 0022 adds columns to `tenants` (checked with grep for `add_column(...tenants`). The insert supplies all three columns. The `tender_packs.tenant_id` FK to `tenants.id` is from 0012.
- **Same assertions as before:** the column is missing at 0021; `nullable is False` after upgrade; the backfill flags are still `{"old sample": True, "real": False, "lookalike": False}` (exact match plus a trailing-space lookalike); the server default is still checked with a post-upgrade insert that omits `is_sample` and reads back `False`, then rolls back; `command.check`; after downgrade the column is gone and the pack count is still 3. The only removed lines are the two `SET LOCAL` statements and the `gen_random_uuid()` tenant ids.
- **Downgrade count:** the tenant row comes before 0021 and the downgrade only drops the column, so the count of 3 still holds. The rolled-back "new" row is not counted, as before.
- **try/finally:** `scale = 0` is set right before `try`, and the reset to 1 runs whether the test passes or fails. 1 is the module default (`tender.tsx:633`, `export const uploadWait = { scale: 1 }`), which matches the existing `afterEach` in the block at line 460. Behaviour is otherwise unchanged; the `names` helper was only moved above the assignment.

## Evidence
- Reviewer run: `npx vitest run src/pages/tender.test.tsx` on the branch head: **1 file, 137 passed**.
- Backend: there is no Postgres or psycopg in the review sandbox, so the migration test was not re-run here. I am relying on the builder's evidence in `reviews/T-393c-build.md`: `tests/test_migrations.py` 6 passed as non-superuser role `tnosu` (rolsuper = f); the old test fails as that same role, which shows the fix is real; full backend 13900 passed / 77 skipped / 31 xfailed / 0 failed on f3b2902f; full vitest 459 passed; tsc clean. The diff is small and fully traced above, so this is acceptable.

## Critical issues
None.

## Suggestions (non-blocking)
- The fixed tenant name `'Migration test tenant'` is fine because the scratch DB is per test. If tests ever share a DB, no unique constraint on `name` would break it, since the id is a fresh uuid4.
- The block at line 459 uses `afterEach` while this test uses try/finally. Both are correct. When this file is next touched, a file-level `afterEach(() => { uploadWait.scale = 1; })` would remove the need for per-test resets.
