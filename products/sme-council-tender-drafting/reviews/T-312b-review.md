# Review: p/sme-council-tender-drafting/T-312b (head da2ef3ae)

Reviewer gate, 2026-12-03. Diff: `git diff main...origin/p/sme-council-tender-drafting/T-312b` (5 files, +240/-2). Reviewed in a worktree at /tmp/claude-0/rev312b.

## Verdict: PASS

There are no critical issues. The UI matches the backend contract from slice 1. It gates on the owner role the same way sign-off does, and the server stays authoritative. Everything from the server renders as text, the hash it sends is the right one, and the tests check behaviour. The suggestions below can be follow-ups.

## Evidence

- Frontend `npx vitest run`: **284 passed (284)**, 7 files. `npx tsc -b`: clean (exit 0). `npm ci` was run first.
- Backend `pytest tests/test_tender_t312.py` (local Postgres 16): **96 passed in 63.80s**. That includes the new `test_coverage_attestable_skips_a_requirement_that_is_no_longer_a_question`.
- Backend coverage-adjacent files `test_spa.py test_tender_caps_t253.py test_tender_export.py test_tender_review.py`: **241 passed, 1 skipped**. I did not run the full suite. The backend change is one condition, and every test file that touches `/coverage` or `attestable` passes.
- `grep innerHTML|dangerouslySetInnerHTML` in `pages/tender.tsx`: no matches. The XSS test (`tender.test.tsx`, "renders note, claim span and signer strictly as text") asserts on `textContent` and checks that no `<img>` or `<b>` element is created.
- No `state/` files are in the diff, so the S8 merge hazard from T-312 does not apply.

## What I checked

| Area | Finding |
|---|---|
| Owner and member gating | `owner={!isMember}` (`tender.tsx:936`). This is the same mapping as sign-off: a missing `me` counts as owner, and the server's `Depends(owner)` returns 403, which the UI shows as owner-only text. Members get no Attest or Withdraw buttons and see the `owner-only-attest` notice (tested). The backend routes `attest_claim` and `withdraw_attestation` both use `Depends(owner)` (`routes/tender.py:776,842`). |
| Hash sent | The UI sends `it.draft_text_sha256` from the `attestable` item. The backend builds that value as `latest[r_.id].text_sha256` (`routes/tender.py:723`) and the route compares it with `draft.text_sha256` (`:802-803`). It is the right value, and a stale screen gets 409 `draft_changed`. The test asserts the exact body `{note: trimmed, draft_text_sha256}`. |
| Errors | 403 shows owner-only text. 404 and every 409 (`attestation_disabled`, `pack_locked`, `claim_not_attestable`, `draft_not_latest`, `draft_changed`, `already_attested`, `already_withdrawn`) show the server message and reload. 422 and 429 show the server message through `errorText`. All four main codes are covered by `it.each`, and the test asserts the reload for 404 and 409. |
| Signed pack | Attest is hidden when `signed`. Withdraw stays available, as the backend allows (`:834`). |
| Flag off | When `ATTESTATION_ENABLED` is off, `attestable` is empty and `effective_attestations` returns `[]` (`tender/export.py:98`), so the card renders nothing. The UI does not need to read `attestation_enabled`. |
| Hooks | All hooks run before the early `return null` (`AttestationsCard`), so the hook order is stable. `useLoad` keeps the old data while it reloads, so the card is not remounted, and the `shown` ref is captured once with the first coverage read. |
| Backend N1 | `r_.kind != "question"` now skips the claim (`routes/tender.py:719`). This matches the route's own `req.kind != "question"` refusal (`:794`), and the test patches the kind to `mandatory` to prove it. |

### Client note check against backend `attest_note`

| Rule | Backend (`routes/tender.py:619-632`) | Client (`attestNoteProblem`) | Effect |
|---|---|---|---|
| trim | `str.strip()` | `String.trim()`; the trimmed note is sent | Same, or the client is cleaner (it also trims a leading or trailing BOM before sending). |
| control characters | `LINE_BAD` = `[\x00-\x1f\x7f]` | `\p{Cc}` (also covers C1 `\x80-\x9f`) | The client is stricter (see S4). |
| Cf, Zl, Zp | rejected | rejected | Same. |
| visible >= 12 | excludes whitespace and `_FILLERS` | excludes `\s` and Cf | The client counts the Hangul and Braille fillers as visible, so it is looser and the server's 422 is shown. Acceptable. |
| length <= 500 | code points | UTF-16 units (`note.length`) | The client is stricter for notes full of astral characters such as emoji. Minor. |
| letters >= 3 | `isalpha` | `\p{L}` | Effectively the same. |

The client never lets through a note the server must refuse for safety reasons. The server is authoritative either way.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1 (UX, medium-low): an error can disappear after a reload.** `tender.tsx`, in `fail()` and the per-claim `problem?.claim === it.claim_id` render. On 409 `draft_changed` or `draft_not_latest`, the re-check created new claim rows with new ids. On 404, or 409 `claim_not_attestable`, the claim leaves the list. In those cases the reload removes the `<li>` the alert is keyed to, so the owner sees the list change with no explanation. Fix: if `problem.claim` matches no item or orphan after the reload, show the message once at card level.
- **S2 (copy): the "Previously attested" hint shows too often.** Because of the heuristic (`shown` ref, `att-previous`), every attestation viewed in a later session shows "Previously attested. It counts again only because the text has not changed since." For the normal case (attested yesterday, opened today) "counts again" is wrong and will worry users. Either soften the copy ("Attested earlier. Check the note still holds before you sign off.") or add a backend signal for the real N2 case, for example whether the requirement was un-confirmed after `created_at`. The build note already flags this limit.
- **S3 (S7 only partly done):** the T-312 review asked for a warning *before a re-check* saying that N attestations will need redoing. This slice adds a general sentence on the coverage screen (`ATTEST_WARNING`) but nothing on the draft or re-check action. The build note says it "covers reviewer S7", which overstates it. Keep S7 open.
- **S4 (backend, existing from slice 1, low): C1 controls get through `attest_note`.** `LINE_BAD` only covers `\x00-\x1f\x7f`, so a note containing U+0085 (NEL, a C1 line break) passes the server. I checked: `unicodedata.category('\x85') == 'Cc'`, and it is not stripped when it sits mid-string. The UI blocks it, but a direct API caller can put a line break into the one-line note that goes in the exported header. Fix: reject `unicodedata.category(ch) == "Cc"` in `attest_note`, as the docstring already says ("Cc"), and add a test. This is a good item for the security slice-2 pass.
- **S5 (copy):** the withdraw confirm text says "will block export again until it is fixed or attested". On a signed pack, Attest is hidden, so the owner has to reopen first. Add "(reopen the pack first if it is signed)" when `locked`.
- **S6 (nit):** the 404 and 409 branches in `fail()` build the same string. They can be merged.
- **S7 (tests):** add one test that a missing `me` (`me={null}`) shows the Attest button and maps the server's 403, to pin down the "mapped like sign-off" decision. Add one that Attest is hidden on a signed pack while Withdraw stays.

## Still open from T-312

S1 (header size), S3/S4 (superseded rows), S5, S6, S7 (partial, see S3 above), the security S5 note, and the privacy-notice line on attestation disclosure. They are listed in the build note under "Not done".
