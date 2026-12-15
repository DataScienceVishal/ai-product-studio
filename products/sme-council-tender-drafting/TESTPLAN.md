# Test plan: SME council tender drafting

Owner: qa. Created 2026-12-11 (T-384, G4 gap 4). Findings from the hunt: `reviews/T-384-bughunt.md` (bug ids B-1..B-n).
Test type key: E2E = Playwright against built frontend + API (`app/tests/e2e/*.cjs`, run by `app/scripts/e2e.sh`); API = pytest with real Postgres (`app/backend/tests`); UNIT = vitest (`app/frontend/src`); HUNT = manual Playwright script run in T-384 (scripts kept outside the repo; steps below are enough to repeat them).
Status: COVERED-AUTO (an automated test exists, not re-run in T-384 unless stated), HUNT-RUN (driven by hand in T-384, result in the bughunt file, no automated regression test yet), GAP (not covered).
Environment for HUNT: `AI_PROVIDER=fake` via `tests/e2e/e2e_app.py` (ScriptedFakeAI), `AI_WORKER_THREADS=2`, Postgres 16 local, Chromium via Playwright.

## 1. Critical paths

| # | Path | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| C1 | Sign-up and sign-in | Sign up (company, email, password), land on Tender packs; sign out; sign in | Session cookie set, packs page; wrong password refused | E2E `core_flow.cjs`, `tender_flow.cjs`; API `test_auth.py` | COVERED-AUTO |
| C2 | Upload evidence | Evidence page, choose one or many .txt/.md/.docx/.pdf files (picker or drag and drop), category, Upload | Listed with page count; passages get [E-n]; empty/scanned/unsupported refused with a message | E2E `tender_flow.cjs`; API `test_tender_ingest.py`; HUNT (empty, whitespace, fake pdf, Hindi/Tamil/Urdu) | COVERED-AUTO + HUNT-RUN |
| C3 | Tender pack create and extract | Create pack with tender docx, Find the requirements, review and confirm checklist | Checklist items with word limits; confirm locks it | E2E `tender_flow.cjs`, `tender_unicode.cjs`; API `test_tender_extract.py` | COVERED-AUTO |
| C4 | Drafting | Draft the answers; open a draft; edit and save | Drafts cite only [E-n] passages, gaps marked NEEDS FIRM INPUT, word limit shown | E2E `tender_flow.cjs`, `tender_limits.cjs`; API `test_tender_draft*.py` | COVERED-AUTO |
| C5 | Claim check | Check the claims; attest an unsupported sentence | Each sentence supported / unsupported; attestation is owner-only and named | E2E `tender_limits.cjs`; API `test_tender_claimcheck*.py`, `test_tender_t312.py` | COVERED-AUTO |
| C6 | Sign-off | Tick statement, enter name, Sign off | Refused while drafts missing or claims unsupported; accepted otherwise | E2E `tender_flow.cjs`, `tender_refusal.cjs`; UNIT `tender.test.tsx`; API `test_tender_export.py` | COVERED-AUTO |
| C7 | Export | Export Word document | .docx matches DB; refused without sign-off, after reopen, after evidence removal | E2E `tender_refusal.cjs`, `tender_unicode.cjs`; API `test_tender_export.py` | COVERED-AUTO |
| C8 | Delete my data | Settings, password, type DELETE, Delete everything | Redirect to signup, API 401, tenant data gone | API `test_hardening.py`, `test_tenancy.py` (account export/delete); HUNT (UI path) | COVERED-AUTO + HUNT-RUN |
| C9 | Sample data start | Empty evidence page, Try with sample data | Fictional firm, 32 files, one pack with recorded results; no AI call; second load 409 | API `test_tender_demo_seed.py`; HUNT (UI, double click, 375px) | COVERED-AUTO + HUNT-RUN |
| C10 | Sample pack to export | Open sample pack, sign off, export | Either exportable or the blockers are shown in plain words | E2E `tender_export.cjs` (sample scenario) pins the block: after the fake AI redrafts and rechecks all 12 questions the sample still has unsupported claims, so no sign-off or export; a normal pack reaches export in `tender_flow.cjs`, `tender_unicode.cjs`, `tender_export.cjs`; HUNT (blockers shown); B-2 (raw ids in blockers) still open | COVERED-AUTO for the block; sample export itself stays BLOCKED (see section 6) |

## 2. Tenants and roles

| # | Case | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| T1 | Two tenants, API | B requests A's pack, status, requirements, coverage, export, delete | 404 each; A's data unchanged | API `test_tenancy.py`, `test_tender_model.py`, `test_tender_export.py`, `test_tender_draft.py`; HUNT | COVERED-AUTO + HUNT-RUN |
| T2 | Two tenants, browser side by side | Two contexts; B opens A's /pack?id= URL | "That tender pack doesn't exist", no data | HUNT | AUTO e2e `tender_regression.cjs` (T2) |
| T3 | Evidence search and retrieval across tenants | B searches a phrase only A has | No results | API `test_tender_ingest.py::test_no_cross_tenant_retrieval`; HUNT | COVERED-AUTO |
| T4 | Member vs owner | Member cannot attest, load sample, export account data, delete pack with audit rows | 403 | API `test_team.py`, `test_tender_t312.py`, `test_tender_demo_seed.py` | COVERED-AUTO |

## 3. Failure injection

| # | Case | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| F1 | AI timeout in the worker (extract, draft) | Fake AI raises TimeoutError; queue task | Task ends failed, pack not corrupted, friendly message, retry works | API `test_tender_ai.py` (failure codes, repair retry, lease); HUNT (browser, raised TimeoutError) | AUTO e2e `tender_inputs.cjs` (F1; hook in `e2e_app.py`) |
| F2 | AI slow call and lease takeover | Worker killed mid-task | Task taken over once, then failed | API `test_tender_ai.py::test_lease_extends_per_call_and_a_killed_worker_is_taken_over` | COVERED-AUTO |
| F3 | Database down while a task runs | Stop Postgres 15 s with draft task running, restart | Worker survives, UI explains, task finishes or fails clearly | API `test_platform.py::test_health_reports_database_down` (health only); HUNT | AUTO e2e `tender_outage.cjs` (F3; DB proxy `db_proxy.py`, hook in `e2e_app.py`; B-5 final-write retry from T-397b) |
| F4 | Database down, user clicks | Reload during outage | Error page that says "try again", not "sign in" | HUNT | AUTO e2e `tender_outage.cjs` (F4; B-4 fixed in T-396b) |
| F5 | Bad input (empty, whitespace, wrong type, 5000-char title, 110-char unbroken name) | Upload / create pack / sign up | Field-level plain message | API `test_text_input.py`, `test_tender_ingest.py`; HUNT | AUTO e2e `tender_inputs.cjs` (F5); GAP-F5a closed in T-424 (plain "Pack title can't be empty.", asserted) |
| F6 | Offline / network drop on submit | Browser offline, Upload | "Can't reach the server" message, button usable again | HUNT | AUTO e2e `tender_regression.cjs` (F6) |
| F7 | Slow network (3 s per API call) | Open packs page | Loading state, no error | HUNT | AUTO e2e `tender_regression.cjs` (F7) |

## 4. Languages and scripts

| # | Case | Expected | Covered by | Status |
|---|---|---|---|---|
| L1 | Curly quotes, accents, pound, en dash through the full flow | Preserved in checklist and .docx | E2E `tender_unicode.cjs` | COVERED-AUTO |
| L2 | Hindi, Tamil, Urdu evidence as .txt and .docx; search in each script | Accepted, 1 page, search finds each | HUNT | AUTO API `test_tender_indic_evidence.py` (6 cases) |
| L3 | Hindi + Tamil tender questions through extract, draft, check | Checklist shows text intact; word counts plausible | HUNT | COVERED-AUTO e2e `tender_export.cjs` (indic: Devanagari + Tamil through extract, draft, check, export; fake AI only) |
| L4 | Indic signer name and company name in header and .docx | Rendered intact | E2E `tender_export.cjs` "tender export indic and double click": Devanagari+Tamil signer name in the header and Devanagari+Tamil company name in the title block, answers intact, checked in word/*.xml | COVERED-AUTO |
| L5 | Urdu right-to-left layout (dir=auto) in drafts and checklist | Readable | E2E `tender_export.cjs` "tender urdu direction (L5)": the Urdu draft text element has `dir="auto"`. Unit tests `tender.dir.test.tsx` assert `dir="auto"` on the textareas, question text, source quote, evidence passage, claim quote and answer view | COVERED-AUTO |

## 5. UI behaviour

| # | Case | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| U1 | Mobile 375px, every page | Load each route with sample pack | No horizontal page scroll, all content reachable | HUNT | AUTO e2e `tender_layout.cjs` (U1: 11 routes, sample pack, 375px) |
| U2 | Double click: Upload, Create pack, Find requirements, Draft, Check, Sign off, Try sample | dblclick | One server request each | UNIT `tender.test.tsx` (buttons disabled while busy); HUNT | AUTO e2e `tender_regression.cjs` (U2: upload, create pack, find requirements, confirm, draft, check, sign off, sample; Export in `tender_export.cjs`) |
| U3 | Double click Export | dblclick | One download or identical files | E2E `tender_export.cjs` "tender export indic and double click": dblclick on Export gives exactly 1 export request and 1 download (the busy button blocks the second click); a later fresh export has identical word/*.xml | COVERED-AUTO |
| U4 | Expired session on action | Clear cookie, click Draft | Redirect to sign-in with a message | API `test_auth.py::test_expired_session_is_rejected`; HUNT | AUTO e2e `tender_regression.cjs` (U4: Upload, Create pack and Draft the answers) |
| U5 | Session revoked in another tab, form half filled | Log out in tab 2, submit in tab 1 | Sign-in prompt; form content kept or user told | HUNT | AUTO e2e `tender_inputs.cjs` (U5) |
| U6 | Refresh and direct link to every route | Open /packs, /pack?id= etc. directly | 200 and renders | API `test_spa.py` | COVERED-AUTO |
| U7 | Over-limit answer (T-490, B-488-6) | Edit Q1 to 151 words, save; edit back to 150, save | Editor warning "Over the 150-word limit by 1"; after save the red badge and "Trim this answer to 150 words or fewer before export."; at 150 both gone | E2E `tender_limits.cjs` (last step); UNIT `tender.test.tsx`; API `test_tender_word_count_parity.py` | COVERED-AUTO |
| U8 | Signed off in another tab (T-490, B-488-2) | Tab A opens editor and types; tab B signs off; tab A Save | "This pack was signed off elsewhere.", editor closed, no Save button, typed text kept in a read-only box | E2E `tender_signed_lockout.cjs`; UNIT `tender.t489.test.tsx` | COVERED-AUTO |
| U9 | Signed pack lockout (T-490) | Reload a signed answer page | No Edit, Redraft or Check the claims buttons; API 409 pack_locked | E2E `tender_signed_lockout.cjs`; HUNT T-488 for the API side | COVERED-AUTO |
| U10 | Blocked export wording (T-490, B-488-5, B-488-6) | Export or sign off a pack that is not ready, never checked, or edited after reopen | 409 `message` is plain sentences with no internal codes or status strings; codes are in `codes`; a never-checked pack says "No claim check has run yet." | API `test_tender_export.py`, `test_tender_gate.py`; E2E `tender_refusal.cjs`, `tender_limits.cjs` | COVERED-AUTO |
| U11 | Claim figure units (T-492, T-493) | Draft claims whose figures use different unit spellings (m, million, mn, mln, Mio, k, thousand, bn, billion, grouped digits) | Value-equal spellings export; value-different ones, stacked scale words ("£250 thousand million") and unread scale-like units ("£5 mil", "£5 b") are blocked | API `test_tender_claimcheck_t492.py`, `test_tender_claimcheck_t493.py` (paired-spelling grid: claim unit x evidence unit) | COVERED-AUTO |
| U12 | No internal codes after a blocked export (T-492) | Export a pack that is blocked, then read the coverage page | The page shows no `pack_not_ready:` or other `code:` text | E2E: planned, not yet written | PLANNED |

## 6. Not covered (honest list)

Closed in T-398c: F1, F5, L2, L3, U5 (see `T-398c-build.md`). Still HUNT-RUN: F3, F4 (need Postgres stopped under a running server). GAP-F5a closed in T-424: a whitespace-only pack title now reads "Pack title can't be empty." (asserted in `tender_inputs.cjs`).

Closed in T-398b: T2, F6, F7, U1, U2, U4 (AUTO, see `T-398b-build.md`). Still HUNT-RUN with no automated test: F1, F3, F4, F5, L2, L3, U5 (since closed in T-398c) (also C2, C8, C9, T1 browser parts).

Closed in T-398: L4, U3 (COVERED-AUTO). Closed in T-412: L5 (COVERED-AUTO; `dir="auto"` on free-text elements only).

C10 sample export remains blocked, and that is pinned by `tender_export.cjs`. The sample pack's evidence is multi-sentence prose, so even when the fake AI redrafts and rechecks all 12 questions, the heuristic fake leaves unsupported claims (4.2(a), 4.3, 4.4(b), 4.5, 4.6 and more), and the real claim check correctly refuses sign-off (coverage export reasons `claims_blocked` and `pack_not_ready`; the test asserts `claims_blocked`). The earlier "4 undrafted questions" stop (T-393) is a different cause: it is about the seeded recorded state, and the fake redraft clears it. Making the sample exportable needs recorded drafts whose claims all pass the check (T-393), not a weaker gate. The fake path that does reach export is a pack whose evidence is one clean sentence per passage (fixtures in `make_fixtures.py`), now used by 5 e2e scenarios.

Also not covered: export of a pack that really passes the claim check on real-model output; real Azure OpenAI timeouts (only the eval harness touches the live model); concurrency of two owners signing off the same pack at once beyond `test_signoff_takes_the_pack_row_lock`; browser tests in Firefox/Safari (Chromium only); screen reader pass.

T-495 (F-1, S-1, S-2): `tests/test_tender_claimcheck_t495.py` pins that "bln, bil, bill, bns, mrd, grand, thou, lakh(s), crore(s), mi" after a pound figure are unreadable (block both directions; glued, space, NBSP; three casings), that honest restatements ("£5 per hour", "£5 miles", "£5 billing", "£5 thousand", "£5 bn" vs "£5bn", ...) still export, and that "£5 b/f", "£5 b", "£5 mill hire", "£5 bill", "£5 mi" are deliberate fail-closed blocks.
