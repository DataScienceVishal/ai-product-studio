# T-398 slice 1: e2e for export (L4, U3, L5 probe, C10)

## Finding on the premise
No change to `e2e_app.py` or `ScriptedFakeAI` was needed. The heuristic fake already produces only supported claims when each evidence passage is one clean sentence with no capitalised words missing from it (that is how `tender_flow.cjs`, `tender_unicode.cjs` and `tender_refusal.cjs` already sign off and export). The "always one unsupported claim" case is the sample pack, whose evidence is multi-sentence prose. The real claim check and export gate are untouched, and production AI code is untouched.

## What changed
- `app/tests/e2e/tender_export.cjs` (new, wired into `app/scripts/e2e.sh`), three scenarios:
  - "tender export indic and double click": L4 and U3. Signer `अनीता कुमारी – கார்த்திகா` and company `भारत ग्राउंड्स लिमिटेड – சென்னை பசுமை` are found as exact strings in word/*.xml (header and body); Hindi and Tamil answer text intact. U3 decision: double-click Export sends exactly 1 export request and gives 1 download (the busy button stops the second click); a later fresh export has identical word/*.xml.
  - "tender urdu direction (L5 probe)": Urdu draft shown intact; the page has no `dir` attribute (no auto/rtl handling). Pins current behaviour; recorded as GAP, no feature added.
  - "tender sample pack to export (C10)": sample pack redrafted and rechecked by the fake: all 12 questions answered and checked, but unsupported claims remain, so no sign-off and no Export button. C10 stays blocked, pinned by the test.
- `app/tests/e2e/make_fixtures.py`: `indic/` fixtures (Hindi+Tamil tender and evidence, Urdu tender and evidence).
- `app/tests/e2e/helpers.cjs`: checklist-confirmed wait accepts "1 item" (was plural only).
- `TESTPLAN.md`: C10, L4, L5, U3 rows and section 6 updated. `NEXT-T-398.md` lists the remaining HUNT-RUN rows.

## Results
- `NODE_PATH=$(npm root -g) bash app/scripts/e2e.sh`: all scenarios PASS (tender_flow, refusal, limits, unicode x2, layout, export x3, core_flow) = 11 scenario PASS lines, 0 FAIL.
- Backend full suite (`.venv/bin/python -m pytest -x -q -n auto`): 13557 passed, 65 skipped, 31 xfailed, 0 failed (counted from the progress lines; the summary line is suppressed by the repo's pytest config).
- Frontend and backend source untouched, so vitest not run.
- Environment note: this session had no venv or Postgres running; I created `backend/.venv` (git-ignored), ran `npm ci` in frontend, started the Postgres 16 cluster and created role `studio`.
