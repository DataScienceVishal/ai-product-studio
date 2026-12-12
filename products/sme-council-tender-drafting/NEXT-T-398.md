# NEXT: T-398 (after slice 1)

Slice 1 done: L4, U3 covered; L5 recorded as GAP; C10 sample pinned as blocked. See `T-398-build.md`.

## Remaining: rows still HUNT-RUN with no automated regression test (TESTPLAN)
The brief said 12; the plan has 13 rows whose status is exactly HUNT-RUN:
T2 (B-7), F1 (B-3), F3 (B-4, B-5), F4 (B-4), F5 (B-6, B-8, B-9), F6, F7, L2, L3, U1 (B-1, B-8), U2 (B-10), U4 (B-11), U5 (B-11).
F6 and F7 found no bug; they are the cheapest to automate (Playwright offline / route delay). Rows tied to open bugs (T2, F3, F4, F5, U1, U2, U4, U5) need the fix first, then a regression test.

## Other
- L5: decide whether Urdu text should get `dir="auto"`. If yes, change the probe in `tender_export.cjs` to assert it.
- C10: sample pack export needs recorded drafts whose claims all pass the check (T-393). Do not weaken the gate.
- B-2 (UUIDs in sign-off blockers) still open.

## Verify
`cd app && NODE_PATH=$(npm root -g) bash scripts/e2e.sh` (needs Postgres, `backend/.venv`, `frontend` npm ci).

## After slice 3 (T-398c)
Done: F1, F5, U5 (`tender_inputs.cjs`), L2 (`test_tender_indic_evidence.py`), L3 (already covered by `tender_export.cjs`).
Left: F3, F4 (stop Postgres under a running API; needs a test hook or a separate harness that can restart the DB), C2, C8, C9, T1 browser parts.
Open: GAP-F5a (whitespace pack title shows raw validator wording; fix `api.ts` message mapping, then change the soft GAP log in `tender_inputs.cjs` into an assertion). F1 note: a plain TimeoutError becomes code `internal`, so the reader sees "something went wrong on our side"; only coded timeouts say "took too long" (the Azure adapter's mapping is not exercised without live calls).

## After slice 4 (T-398d)
Done: F3, F4 (`app/tests/e2e/tender_outage.cjs`). The API reaches Postgres through `app/tests/e2e/db_proxy.py`; a flag file (`E2E_DB_DOWN_FLAG`) cuts and refuses connections, so the real cluster is never stopped. `E2E_AI_HOLD_FLAG` (hook in `e2e_app.py`) holds AI calls so a draft task stays running. `E2E_ONLY="tender_outage"` runs just that scenario through `scripts/e2e.sh`.
Left: C2, C8, C9, T1 browser parts (see slice 3). Open finding: see `reviews/T-398d-build.md` (a task whose model call returns after the DB dropped ends `failed (internal)` instead of retrying).
