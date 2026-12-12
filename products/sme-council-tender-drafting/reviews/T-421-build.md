# T-421 build: T-420 and T-419 review suggestions

Branch p/sme-council-tender-drafting/T-421 from main 198141b6. Tests only, no product code.

- `_broker_pid` (tests/test_tender_parse_broker.py): paths escaped for pgrep's POSIX ERE (only ERE metacharacters; `re.escape` would also escape `-`, which ERE leaves undefined), and it asserts exactly one PID.
- New `test_make_undumpable_carries_the_errno_when_refused`: fake CDLL asserts `use_errno=True`, sets EPERM, checks `OSError.errno == EPERM`.
- U4 (tests/e2e/tender_regression.cjs): the wait now needs a POST whose path is exactly `/api/packs/${packId}/draft` with status 401, so `PUT /api/requirements/{id}/draft` cannot satisfy it. Route confirmed at backend/app/routes/tender.py:503.

Evidence (root, uids 10001-10003, /usr/bin/python3 while PATH python3 is /usr/local/bin/python3):
- `python3 -m pytest tests/test_tender_parse_broker.py`: 47 passed, 0 skipped.
- e2e: temp copy of scripts/e2e.sh limited to tender_regression + core_flow, `PYTHON=/usr/bin/python3`, DB starter_e2e_t421: F6, F7, T2, U4, U2 x2 and core flow all E2E PASS, rc 0.
