# T-383 build note: tender Help/FAQ and first-run empty states (DOD section 5)

Branch `p/sme-council-tender-drafting/T-383`. Frontend only; backend untouched, so the backend suite was not run.

## What changed
- `app/frontend/src/pages/app.tsx` `Help()` (served at `/help`): 11 questions in three groups (How it works, Files and limits, Your data). Covers the 7 steps, NEEDS FIRM INPUT, attest, blocked export, sign-off, accepted files and scanned PDFs, what the tool will not claim, sample data (offline scripted), what the AI sees, separation, deletion. The three original answers keep their facts. No prices. Sources: `gtm/LIMITS.md`, `SPEC.md`, `gtm/DEMO-SCRIPT.md`, and labels in `tender.tsx` ("Find the requirements", "Draft the answers", "Check the claims", "Attest this sentence", "Reopen for edits", "Try with sample data", "Add evidence").
- `app/frontend/src/pages/tender.tsx`: empty states with test ids `packs-empty` (first task, 2-step list, link to the Evidence library where the existing "Try with sample data" button lives; the button itself was not duplicated, T-393 plans that), `evidence-empty`, `checklist-empty`, `coverage-empty-checklist`, `coverage-empty-drafts`. Existing "Nothing here yet." text kept.
- Tests: `tender.test.tsx` (new describe "first-run empty states (T-383)", 5 tests), new `help.test.tsx` (2 tests).

## Verify
In `products/sme-council-tender-drafting/app/frontend`: `npm ci`, `npm test`, `npm run build`, `python3 ../scripts/check_built_html.py dist/index.html`.
Result after review fixes: 8 files, 299 tests passed; build OK; built-HTML check OK. Review fixes: C1 export wording, owner-only sample data, anyone can fix, 60-page cap, aria-labelledby.

## Notes for reviewer
- FAQ claims "at least 12 characters" for the attest note (client mirror allows 12 to 500). Contradicted and not-checked sentences can never be attested (LIMITS.md).
- Not done: mobile width, Hindi/Tamil/Urdu QA (separate DOD gap).
