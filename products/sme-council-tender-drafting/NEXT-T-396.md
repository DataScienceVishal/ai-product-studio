# NEXT T-396 (part 1)

Done
- B-2: sign-off blockers name the question by its number and a short title (`4.4(b) ("Describe how...")`, or `no. 3 (...)` when it has no ref) instead of the UUID. `GateReq` gained optional `ref`, `seq`, `text` (defaults keep old callers working); `qlabel()` in `app/backend/app/tender/gate.py`; `export.py gate_inputs` passes them. Reason codes and API shape are unchanged. The frontend needed no change (it shows the server text).
- B-1: the Coverage table was already inside `overflow-x-auto`, but gave no cue. Now the wrapper is a labelled, focusable region, the table has a min width, and a small-screen hint says to swipe sideways. No inline styles (CSP check ok). Not re-checked in a real browser at 375px.

Tests
- Backend: tests/test_tender_t396.py (3 new) with gate, t312, caps_t253, review, export: 124 passed.
- Frontend: `npm test` 301 passed (2 new); `npm run build` and check_built_html.py ok.

Left
- B-4 (DB outage shown as signed out) not started. B-7, B-10 and the other low items untouched.
- Needs reviewer gate, the full backend suite and the e2e run before merge.
