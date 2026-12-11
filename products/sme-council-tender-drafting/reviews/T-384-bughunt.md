# T-384 bug hunt (QA, 2026-12-11)

Setup: branch p/sme-council-tender-drafting/T-384 at main de7e4968; API `tests/e2e/e2e_app.py` (ScriptedFakeAI, no model calls), `AI_WORKER_THREADS=2`, Postgres 16 local, `vite preview` of the current build, Chromium via Playwright. Fault runs used a hunt-only wrapper of ScriptedFakeAI that raises TimeoutError or sleeps (kept outside the repo, in the session scratchpad `hunt/`). Product code was not changed. All findings are pre-existing (no baseline change in this branch). Screenshots are in `reviews/T-384-evidence/`.

Result: 12 findings (0 high, 3 medium, 9 low). No data leak between tenants, no double-submit duplicates, no crash. Checks that found nothing: two-tenant isolation (all 404, search empty), Hindi/Tamil/Urdu .txt and .docx evidence (accepted, searchable), Hindi/Tamil tender through extract/draft/check, offline upload message, 3 s slow network, double click on Upload, Create pack, Find requirements, Draft, Check, Sign off and Try sample data (one request each), second sample load (409), delete-my-data from Settings (redirect to signup, API 401 afterwards).

## Medium

**B-1 Coverage table hides the Claims and Checked columns at 375px.** Repro: sign up, Evidence, Try with sample data, open Coverage at 375px width. Expected: all columns reachable. Actual: the table is wider than the card; only Item, Answered, Words and Gaps show, Claims and Checked are cut off (page `scrollWidth` 375, table cells extend past the viewport). Evidence: `reviews/T-384-evidence/m-coverage.png`. I did not verify whether the card scrolls sideways by touch; there is no visible cue either way.

**B-2 Sign-off blockers show raw ids.** Repro: open the sample pack Coverage page. Actual text: "question f793b6eb-3048-4825-a080-fa682a792577 has no draft", "1 claim(s) in question e8c2facf-c212-409d-b24c-2f04a55a51e4 are not supported by evidence". Expected: the question number or its title (the table above shows 4.4(b) etc.). Also the owner cannot tell which sentence to fix from this list. Evidence: same screenshot (bottom).

**B-4 A database outage looks like being signed out.** Repro: stop Postgres while signed in, reload any page. Actual: the app shows the Sign in form (the session lookup fails with 500 and is treated as no session); `GET /api/packs` returns 500 `internal_error` "Something went wrong on our side" and `/healthz` 503. Expected: "We can't reach the service, try again in a minute", with the user kept signed in and any half-filled form left alone. Evidence: `reviews/T-384-evidence/db-down-ui.png`.

## Low

**B-3 Failed task shows the code "(internal)".** Repro: AI raises TimeoutError in the worker (extract or draft). Actual: pack banner "The last step (Finding requirements) did not finish (internal). You can run it again." Retry works and after recovery the task completes; the task row ends `failed/internal`, attempts 1, in about 1 s. Note: my injected error is a plain TimeoutError; the real Azure adapter may map timeouts to a coded AppError (not tested, no live calls). Expected: plain wording ("the AI service took too long") instead of a code. Evidence: `ai-timeout-draft.png`.

**B-5 A draft task can sit at "running" for about 6 minutes after a short database outage.** Repro: queue Draft (fake AI 12 s per call), stop Postgres 3 s later for 15 s, start it. Actual: worker threads survive (loop errors logged, no crash) but the task's final write failed, so it stayed `running` with a 6-minute lease; the page showed it busy, and `Draft the answers` stayed disabled. At lease expiry it was retried (attempts 2) and finished `done`. Expected: shorter recovery or a visible message. By design per the lease, but a user would think it hung.

**B-6 Pack create with a 5000-character title or buyer gives only "Some fields need fixing."** No field is named and no field message is visible. Repro: Packs, fill title with 5000 chars, Create pack. Expected: say which field and the limit.

**B-7 A pack URL from another tenant shows "That tender pack doesn't exist" but still renders the action links** ("Add a tender document", "Next step: Review the checklist", "Coverage and sign-off"). Clicking them was not tried; the API gives 404 for all. Evidence: `b-sees-a-pack.png`. No data is exposed.

**B-8 Long unbroken strings break the mobile layout.** (a) A 110-character company name without spaces makes the whole page 924px wide at 375px. (b) A 240-character filename without spaces makes the Evidence page 2029px wide. Evidence: `long-filename-mobile.png`. Normal names with spaces are fine.

**B-9 Signup with a company name over 120 characters shows a raw message twice:** "String should have at most 120 characters String should have at most 120 characters". The field has no maxlength.

**B-10 Double click on "Confirm the checklist" sends two POSTs to `/confirm`.** No error is shown and no page error occurred; the second request is not blocked by the busy state. Other buttons send one request.

**B-11 Expired or revoked session gives no explanation.** Repro 1: clear the session cookie, click Draft the answers. Repro 2: sign out in a second tab, then submit Create pack in the first. Actual: the browser lands on a blank Sign in page, no "your session ended" text, the half-filled pack form is lost. Expected: a short message. Evidence: `expired1.png`.

**B-12 Evidence upload messages are loose.** A whitespace-only .txt returns 415 "That file type isn't supported. Upload a PDF or a Word (.docx) file." (the page says PDF, Word or text; the file is a .txt). A text file renamed .pdf returns 422 "Scanned pages are not supported in this demo" (it is not a scan). Empty file is correct: 422 "That file is empty."

## Not done / limits

Export of a hunt pack was not exercised: sign-off was refused because ScriptedFakeAI leaves one unsupported claim in the Indic pack, so the .docx header/footer with Hindi/Tamil/Urdu names was not checked (TESTPLAN L4). RTL layout of Urdu text was only viewed in screenshots (L5). No Firefox/Safari. Real-model behaviour on Indic text is untested.
