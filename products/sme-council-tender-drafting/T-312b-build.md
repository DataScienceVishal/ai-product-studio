# T-312 slice 2 build note: attestation tick UI

Branch `p/sme-council-tender-drafting/T-312b`, from main `1edea97d` (slice 1 backend `ce4ec0c1`).

## What changed
- `app/frontend/src/pages/tender.tsx`: new `AttestationsCard` on the coverage screen (`/coverage?id=`), above Sign-off.
  - Each `attestable` unsupported claim: owner-only "Attest" button, form with the source note, client mirror of `attest_note` (trim, 12 to 500 visible characters, 3 letters, no Cc/Cf/Zl/Zp). The backend stays authoritative; its message is shown on 422.
  - Submits `{note (trimmed), draft_text_sha256}` to the attest route, reloads the coverage read.
  - Attested claims show note, signer email, date and a Withdraw button (owner, confirm dialog, `DELETE`). Withdraw also works on a signed pack, as the backend allows; Attest is hidden when the pack is signed.
  - Members and a missing `me` mapped like sign-off: members see everything read-only plus an owner-only notice.
  - Errors: 403 owner-only text; 404 and 409 show the server message and reload the screen; 422 shows the server message. Other errors use `errorText`.
  - Text only: note, span, signer are plain React children (no innerHTML).
  - Warning text covers reviewer S7 (editing or re-checking cancels attestation).
- Backend (reviewer N1): coverage `attestable` skips requirements whose `kind != "question"` (`routes/tender.py`). Test `test_coverage_attestable_skips_a_requirement_that_is_no_longer_a_question`.
- 9 new vitest cases (12 with the 4-way status table) in `pages/tender.test.tsx`.

## N2 caveat
The coverage read has no "question was removed and restored" signal, so the "Previously attested" hint is a heuristic: it shows for any attestation that was already present when the screen opened and the pack is not signed. It is a prompt to re-check the note, not a precise detector. A precise one needs a backend field (for example the attestation's draft requirement `status` history).

## Tests
- Frontend: `npx vitest run` 284 passed (7 files); `npx tsc -b` clean; `npm run build` ok.
- Backend: `pytest tests/test_tender_t312.py` 96 passed (local Postgres 16). Full suite not rerun; the backend change is one condition.

## Not done
- Privacy notice DRAFT line about attestation disclosure (security slice-2 note).
- Superseded-row display (S3/S4), header size (S1).
