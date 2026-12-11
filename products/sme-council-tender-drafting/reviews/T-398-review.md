# Review: p/sme-council-tender-drafting/T-398 (head 458e5bd9)

Reviewer: reviewer agent, 2026-12-11. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-398` (7 files, +188/-7).

## Verdict: PASS

## Summary
Test-only slice. Adds `app/tests/e2e/tender_export.cjs` (L4, U3, L5 probe, C10 pin), Indic fixtures in `make_fixtures.py`, wires the scenario into `e2e.sh`, makes the confirmed-checklist wait in `helpers.cjs` accept the singular, and updates TESTPLAN / build / NEXT notes. No production code changed (`git diff --name-only` shows only `tests/e2e/`, `scripts/e2e.sh` and `.md` files).

## Evidence
- Independent run in a separate worktree (ports 8398/4398, DB `rv398_e2e`): `bash scripts/e2e.sh` printed 11 `E2E PASS` lines, 0 FAIL, including the 3 new scenarios. L5 probe logged `[]` (no `dir` attributes).
- `node --check tender_export.cjs` OK; `make_fixtures.py` parses.
- Backend suite not rerun: no backend file changed, so the builder's 13557/0 is not affected by this diff.
- C10 probe (scratch script, not committed) on the sample pack after fake redraft + recheck: `export.allowed=false`, reasons include `claims_blocked` for 4.2(a), 4.3, 4.4(b), 4.5, 4.6, 4.8, plus `pack_not_ready` (state 'drafting'). So the docs' claim that unsupported claims block the sample is true.

## Checks against the brief
- **U3 sound.** `Button` sets `disabled={busy}`, and React 18 commits a discrete-event state update before the second click of `dblclick`, so the second click hits a disabled button. The test counts real network requests to `/api/packs/{id}/export` (exact suffix; a URL mismatch would give 0 and fail, not pass silently) and `download` events, then waits 1.5 s. Asserting exactly 1 and 1 is a real check. The repeat-export comparison of word/*.xml is deterministic per the run.
- **L4 sound.** It checks exact strings in the raw word/*.xml (header `reviewed by <signer>`, company, both answers), checks there are no U+FFFD or `???`, and cross-checks with `readDocx` header and body.
- **helpers.cjs safe.** `\(${n} items?` still needs `(n item`, so `(1` cannot match `(12 items`. It only adds the singular form the UI actually renders (`item${n === 1 ? "" : "s"}`, tender.tsx:497). It does not loosen any existing caller (n = 2, 3, 8).
- **Docs honest** in substance. Small inaccuracies are listed below.

## Critical issues
None.

## Suggestions (fix in a later slice; none block merge)
1. `tender_export.cjs:120`: the assertion `Sign off this pack ... isDisabled() === true` passes no matter what. The submit button is always disabled until the box is ticked and a name is typed (`disabled={!canSign || !ticked || !name.trim()}`, tender.tsx ~1077), and `.catch(() => true)` also passes when the button is missing. Replace it with an assertion on the blocker box: `getByText("Sign-off is not possible yet")` visible, and a `claims_blocked` reason in `cov.export.reasons`.
2. `tender_export.cjs:107-108`: the diagnostic log is misleading. Every row is `covered: true`, so it prints `not covered: []`, and `cov.blockers` does not exist, so it prints `blockers: undefined`. Log `cov.export.reasons` instead. Better still, assert `cov.export.allowed === false` and that some reason starts with `claims_blocked`. That makes the pin assert the real cause rather than relying only on the `/unsupported/i` badge text.
3. `tender_export.cjs:110-113`: the `goto` and heading wait are duplicated, followed by a fixed 2 s sleep. Wait for a concrete element instead, such as the `cov-1` row or the blocker box. The `/unsupported/i` match depends on coverage loading within 2 s. If it is slow, the test fails rather than passing falsely, but it can be flaky.
4. `tender_export.cjs:91`: the comment says "Not asserted either way", but the next line asserts `hasRtl === false`. Reword it to "pins current behaviour".
5. TESTPLAN C10 / build note: the sample also reports `pack_not_ready` (state 'drafting') after the fake redraft, besides `claims_blocked`. Mention it so the T-393 follow-up knows there are two blockers.
6. `docxXml` uses `h.PYTHON`, which helpers.cjs does not export, so it always falls back to system `python3`. This is harmless because it uses only stdlib `zipfile`, but either export `PYTHON` or drop the reference.
