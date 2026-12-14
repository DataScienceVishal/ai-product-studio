# T-482 build: export reason after a failed claim check (B-481-1)

- Change: `app/backend/app/tender/gate.py` export_allowed. When pack.status is "drafting", there are confirmed questions and each has a latest draft, the pack_not_ready reason now reads "The last claim check did not pass. Fix the flagged claims and check the claims again before exporting." Code `pack_not_ready` unchanged. A missing draft keeps the old "Drafting is still running..." text.
- Tests: `app/backend/tests/test_tender_gate.py` (old-text assertion moved to the missing-draft case, new case added). test_tender_gate.py: 9 passed.
- Frontend: no string match on the old text (grep of src and tests); no frontend change.
- Full backend suite (pytest -n 4 -q): 14823 passed, 0 failed, 75 skipped, 52 xfailed (counted from the progress dots, since -q printed no summary line). No t462 flake.
