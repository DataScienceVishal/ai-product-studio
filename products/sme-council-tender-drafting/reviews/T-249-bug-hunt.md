# T-249 bug hunt (offline, scripted AI, no model spend)

Tree: main (uncommitted new test file only). Env: Postgres 16 role studio/studio, python3.13 venv, AZURE_OPENAI_* unset.

## Suite
`cd app/backend && pytest -q -o addopts=""`: **2209 passed, 1 skipped, 1 xfailed, 0 failed** (452 s) before adding the new file.
New file `app/backend/tests/test_tender_bughunt_t249.py`: 7 cases (4 bugs), all xfail(strict=True): 7 xfailed.

## Flows tried (HTTP API through TestClient, scratch probes, deleted afterwards)
| Flow | Result |
|---|---|
| Sign up, create pack (blank, 201-char, NUL, RTL, past-deadline, bad-date titles) | OK; past deadline accepted (nit N1) |
| Tender upload: zero-byte, .txt/ wrong-extension, corrupt PDF, encrypted PDF, OLE/password DOCX, .docm, truncated DOCX, XXE, image-only PDF, empty DOCX, Hindi DOCX, weird filename (path, NUL, RLO) | all refused with a sane 4xx or accepted; filename cleaned. Messages misleading for some (L1, L2) |
| Evidence upload: Urdu, Tamil, BOM, CRLF text OK; UTF-16, Latin-1, NUL text, whitespace-only, 2-byte file refused | refusal wording wrong (L1) |
| Duplicates: same bytes twice (pack/other pack/as evidence) -> 409; delete evidence then re-upload -> 201; delete twice -> 404 | OK |
| 6 parallel uploads of the same file | 1x 201, 5x 503 "busy" (L3) |
| Extract -> review -> confirm -> draft -> check -> sign-off -> export (demo packs S01-S03 via eval.seed, and small packs) | works; seed idempotent (second run 0 new passages, same 3 packs); third-party daily cap hit during demo run (task failed `ai_daily_cap_reached`, expected with the test cap) |
| Out of order: extract after confirm 409, confirm twice 200 (idempotent), check before draft 409, sign-off early 409, export early 409, reopen early 409, draft after done 409, edit/patch/add/redraft/check/extract/confirm while signed 409, delete tender doc in use 409 | OK |
| Re-run extract in review keeps user-edited and user-added rows | OK |
| Concurrency: 8 parallel POST /draft (1 task), 4 workers (1 ran), 8 parallel edits (versions 1-9 contiguous), 8 parallel redrafts (all 202) | OK |
| Edit during claim check (pack/claims correctly shown unchecked, export blocked) | OK |
| Delete pack while draft queued, during model call (draft), during check, during extract; delete exported pack | no 500, tasks and rows cascade; evidence docs remain |
| Delete evidence while signed | pack stays `signed`, export refused with `evidence_removed`; reopen -> `drafting` (OK) |
| Account delete (owner) after full flow | 204; zero tenant rows remain (ai_usage rows kept with tenant_id NULL by design) |
| Cross-tenant: 22 pack/requirement/document/draft/claim/signoff/export routes from tenant B -> all 404; passages and search return nothing | OK |
| Expired session (cookie cleared; auth_sessions.expires_at in the past) on GET/POST/export | 401 |
| Missing X-Requested-With on export | 403 |
| Export: gap marker draft (signs and exports by design, statement tells the reviewer to remove markers), Hindi/Urdu/Tamil title and reviewer, 200-char title and 120-char reviewer, quotes/backslash/CR in title, U+FFFE in title/reviewer | export 200; see N2, N3 |
| Questions: 4,000+ char Urdu and English, Tamil, Hindi | extracted; non-English questions get gap drafts (English-only evidence, expected) |

## Bugs
Severity scale: High = wrong data or blocks core flow, Medium = 500 reachable from the UI, Low = wrong message or minor, Nit.

### BH-1 (Medium) evidence passages with large numbers gives 500
- Repro: signed in, `GET /api/evidence/passages?ids=99999999999` (also `2147483648`, 30-digit number).
- Expected: 200 with empty list or 422. Actual: 500 `internal_error` (Postgres integer out of range).
- Cause: `app/routes/tender.py:525-530` parses with `int()` and passes unbounded ints to `EvidenceItem.display_no.in_`. No range check.
- Fix: drop numbers outside 1..2147483647 after parsing (or 422). Test: `test_bh1_passages_ids_overflow_is_not_a_500`.

### BH-2 (Medium) evidence search with a NUL character gives 500
- Repro: `GET /api/evidence/search?q=cleaning%00policy`.
- Expected 200/422; actual 500 (Postgres text cannot hold NUL, raised in `to_tsvector` call).
- Cause: `app/routes/tender.py:115-117` takes a plain `str` query; `app/tender/evidence.py:78` (`_lexemes`) sends it to Postgres. The product's own `textsafe` types are not used here (nor on `q` in other GET params).
- Fix: strip or reject control characters in `q` (use `StrippedLine`-style validation or `.replace("\x00", "")` in `search_evidence`). Test: `test_bh2_...`.

### BH-3 (Medium) saving an answer with a huge citation number gives 500
- Repro: `PUT /api/requirements/{id}/draft` with `{"text": "We hold ISO 9001 [E-2147483648]."}` (also a 20-digit number).
- Expected: 201 with flag `citation_outside_set`. Actual: 500, and the edit is lost.
- Cause: `app/routes/tender.py:456` -> `app/tender/draft.py:383-385` returns the number in `outside_ids`, saved to `ARRAY(Integer)` (`app/tender_models.py:148-149,174`); `app/tender/cite.py:24-31` has no upper bound. A user can type or paste this by accident.
- Fix: in `cite.cited_ids` ignore (or clamp to flagged-only) numbers above 2147483647, or widen the columns to BigInteger. Test: `test_bh3_...`.

### BH-4 (Low) extracted question over 4000 chars cannot be saved back
- Repro: DOCX with one 5,000-char question; extract; `PATCH /api/requirements/{id}` with the same `text` -> 422.
- Cause: extraction stores `it["text"]` uncapped (`app/tender/extract.py:446`), while `RequirementIn/Patch.text` has `max_length=4000` (`app/routes/tender.py:218,234`). The checklist screen that PATCHes the whole row would fail on that row.
- Fix: cap at 4000 on extraction (set a flag) or raise the PATCH cap. Test: `test_bh4_...`.

### Low / nit (not tested)
- L1 (Low) Evidence text files in UTF-16, Latin-1, or with NUL, and whitespace-only text, are refused as `unsupported_type` with "Upload a PDF or a Word (.docx) file", although plain text is allowed for evidence. Say "save as UTF-8".
- L2 (Low) A 2-byte text file, an empty DOCX and a DOCX with empty paragraphs are refused as `image_only` ("Scanned pages are not supported"). A truncated DOCX is `unsupported_type` rather than `parse_failed`.
- L3 (Low) Double-click upload of the same file: the second request returns 503 "Another file is being read" (single parse slot, `app/tender/ingest.py:31,116`) instead of 409 duplicate; the user may retry, then see 409. Acceptable; consider a short wait.
- N1 pack deadline in the past is accepted (`PackIn.deadline`, `app/routes/tender.py:36`).
- N2 export filename for non-Latin titles falls back to `tender-pack-draft.docx` (`app/tender/export.py:50-52`); the reviewer name containing U+FFFE is stored with it but silently dropped in the Word header.
- N3 Demo run: a third pack's draft task fails with `ai_daily_cap_reached` under the test cap; the task stays `failed` and the user has no retry button other than POST /draft again. Not a defect under the production cap.

## Areas clean
Tenant isolation, session expiry, CSRF header on export, order of operations, idempotent queueing, concurrency, delete mid-task, account purge, duplicate handling, encrypted/macro/XXE/zip refusals.

## Not done
Huge (over 15 MB) upload and zip-bomb are covered by existing tests (test_tender_ingest) and not repeated. Slow network and mobile width need a browser (no Playwright run in this task). Live Azure behaviour not tested. claimcheck.py not touched; eval/probes not opened.
