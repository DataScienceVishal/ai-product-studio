# Review: T-442 multi-file and drag-drop evidence upload, .md evidence

- Branch: `p/sme-council-tender-drafting/T-442` (head 273da5f1) against `origin/main`
- Reviewer run: 2026-12-13
- **Verdict: CHANGES** (one critical: two e2e scenarios in the `e2e.sh` gate are broken by the label change)

## Summary

The EvidencePage change does what T-442 asks: `multiple` picker plus a drop zone, uploads one at a time to the unchanged
`POST /api/evidence/documents` with the chosen category, a result line per file, a 429 stops the queue and marks the rest
"Not uploaded", other refusals (409/413/415/422) do not stop it. Single-file behaviour is kept (same notice and alert).
The backend needs no change for `.md`: `ingest.sniff` types by bytes (`allow_text` only on the evidence route), so a
`.md` file is UTF-8 text through the same caps, worker and rate buckets, stored as `text/plain`. No raw evidence is
served back (no FileResponse or by-name mime), and the UI renders no HTML (`dangerouslySetInnerHTML` is not used), so a
`.md` name or body adds no XSS surface. Tenders still refuse text (`unsupported_tender_type`, tested). Limits are untouched.
Docs (BRIEF, SPEC, DESIGN 4.1 and R5, TESTPLAN C2, DEMO-SCRIPT, T-385 kit, Help FAQ, empty-library text) match the code.

### Evidence (run by the reviewer on 273da5f1)

- Backend `pytest tests/test_tender_ingest.py`: **115 passed**, 0 failed (includes the new
  `test_markdown_accepted_for_evidence_like_txt_and_not_for_tenders`: 201 for .md, 409 duplicate, 415 for Latin-1, NUL and
  PNG bytes named .md, 422 for blank, 415 `unsupported_tender_type` for tender.md).
- Frontend `vitest run src/pages/tender.test.tsx`: **105 passed** (5 new in "many files at once (T-442)": order and
  category, max one in flight, per-file results, 429 stop, client-side type refusal, drop).
- `tsc --noEmit`: clean.
- Playwright e2e: not run by the builder or by me (no browser stack). The selector check below is by reading the code.

## Critical

1. **The label change breaks two e2e scenarios that `app/scripts/e2e.sh` runs.**
   `tender.tsx` renamed the label from `File (PDF, Word or text)` to `Files (PDF, Word, text or Markdown)`. Playwright's
   `getByLabel("...")` is a case-insensitive substring match, and the old string is not a substring of the new one, so
   these calls will time out:
   - `app/tests/e2e/tender_regression.cjs` lines 29, 138, 195 (F6 offline, U4 session ended, U2 double-click)
   - `app/tests/e2e/tender_inputs.cjs` lines 79, 89 (F5 wrong type, F5 empty .txt)

   Why it matters: these are part of the merge gate (`e2e.sh` loops over `tender_regression` and `tender_inputs`), so main
   would carry a red e2e suite, and these scenarios guard offline, session-end and double-submit behaviour on this page.
   Fix: change them to `page.getByLabel(/^Files/)` (as `tender_first_user_timing.cjs` now does; `tender_flow.cjs`'s
   `/^File/` still matches). The assertions after them still hold with the new code: F5's PNG gets the in-browser message
   "That file type is not supported. Use PDF, Word (.docx), text (.txt) or Markdown (.md)." in the alert (matches
   `/PDF|Word|text/i`); F6 keeps `picked` after a failed single upload so the second click works; U2's `Added: n passages`
   notice is unchanged for one file. Run `E2E_ONLY="tender_regression tender_inputs" app/scripts/e2e.sh` and record the
   result in the build note. Also grep the other scenarios once more after the fix.

## Medium

2. **Navigation away mid-queue keeps uploading silently** (`tender.tsx` `upload`, the `for` loop). Nothing cancels the
   loop on unmount, so with 32 files the user can leave the page while uploads carry on unseen; coming back and starting a
   second batch then races the first and gets `tenant_busy` 503s. A 401 (session ended) also does not stop the loop: every
   remaining file is sent and refused and `SESSION_ENDED` fires repeatedly. Fix: keep a `cancelled` ref set in an effect
   cleanup and check it before each file; stop the queue on 401 as on 429 (and consider a `beforeunload` prompt while
   `working`).
3. **503 `busy` / `tenant_busy` are treated as final refusals.** The server's global parse slot waits only 5 s, so during
   a long batch any other upload (another tenant, or a teammate in the same firm) marks files refused with "still being
   read, try again". Since a partial success clears `picked`, the user must re-find those files by hand. Fix: on 503 with
   these codes, wait the Retry-After (5 s / 30 s, see `ingest.RETRY_AFTER`) and retry that file once before marking it
   refused. Similarly a `timeout` (status 0) leaves the server still parsing, so the next file will hit `tenant_busy`;
   either stop the queue on timeout/network or wait before the next file.

## Low

4. **Mixed outcome has no alert.** With some files added and some refused, only the green "Added k of n files" notice
   shows; refusals are only red lines in the list. Add "m files were not added (see below)" to the notice or an alert,
   so the screen-reader announcement and the summary both say it.
5. **Dropping just outside the zone opens the file in the browser** and leaves the app (default drop behaviour). The new
   affordance invites it. Prevent default for `dragover`/`drop` on the page (or the whole Card) while EvidencePage is mounted.
6. **`onDragLeave` flickers** when the pointer crosses child elements (label, input, text). Use a depth counter or check
   `e.currentTarget.contains(e.relatedTarget)`.
7. **Stale input after a drop**: `choose()` from a drop does not clear `fileInput.current.value`, so the native input can
   still show the earlier picked names while the dropped set is what uploads. Clear it in `choose` when the source is a drop.
8. **Drop zone accessibility**: fine for keyboard users because the native input is inside and labelled, and the results
   list is `aria-live="polite"`. Consider linking the hint text with `aria-describedby` on the input, and announcing
   "n files chosen" (the `evidence-picked` line is not in a live region).
9. **Timing script does not fail on refused files** (`tender_first_user_timing.cjs` step 4): it waits for the summary and
   each list item, which exist even when a file was refused. Assert the summary says `Added N of N files` (or that no list
   item has a refusal) so the timing run cannot silently measure a partial library. The selectors themselves are right
   (`getByLabel(/^Files/)`, `setInputFiles` with an array, `/^Added( \d+ of \d+ files)?:/` matches only the notice; per-file
   lines read "Added (n passages)").

## Checked and fine

- Double-submit: Button is `disabled` while `busy`, the input is disabled while `working`, and drops are ignored while
  `working`; only one batch can run from one page.
- Duplicate names: list keys are `${i}-${name}`, so same-named files from different folders render separately; the server
  dedupes by content (409), which does not stop the queue.
- Concurrency 1 is right given the per-tenant parse lock; the test asserts max in flight is 1.
- No new types beyond UTF-8 text: the client regex is advisory only; the server sniff is authoritative and its test covers
  binary, Latin-1, NUL and PNG bytes named `.md`.
- Limits: each file is still one request through the same hourly and failure buckets; nothing batches or bypasses them.

## Re-check 1 (head 79d7eea9)

**Verdict: CHANGES** (one test-only fix: a timing flake in a round-1 T-442 test; the product code now passes review)

### Fixes verified (by reading `git diff db6dff20..79d7eea9`)

- Critical 1: fixed. `tender_regression.cjs` (lines 29, 138, 195) and `tender_inputs.cjs` (79, 89) use `getByLabel(/^Files/)`.
  The builder reports `E2E_ONLY="tender_regression tender_inputs" scripts/e2e.sh` exit 0. The F5 PNG case now gets the
  in-browser message, which still matches `/PDF|Word|text/i`.
- Medium 2: fixed. `cancelled` ref is set in effect cleanup (reset on mount, so StrictMode double-mount is safe), checked
  before each file, after the busy wait and after the loop; `show()` skips setState once unmounted. 401 stops the queue
  and lists the rest. Tested (unmount after first POST: no further POST; 401: 1 POST, "2 files were not uploaded").
- Medium 3: fixed in substance. 503 `busy` waits 5 s, `tenant_busy` 10 s (capped below the server's 30 s; acceptable,
  and if still busy the queue stops and lists the rest rather than spraying refusals). Timeout or network errors are not
  retried and do not stop the queue, as documented in the build note. Accepted as low risk: a timed-out file can leave
  the next file to hit `tenant_busy`, which now waits and retries once.
- Lows 4, 5, 6, 7, 9: fixed. The notice says "m files were not added (see below)". Window `dragover`/`drop` are
  prevented only while the page is mounted (tested, listeners removed on unmount). A drag-enter/leave counter is in. The
  input is cleared after a drop. The timing script throws on a partial library.
- Low 8 (aria-describedby, live "n files chosen"): not done. Still a suggestion, not blocking.
- The `tender_first_user_timing` step 8 failure (`getByLabel(/Source note/i)` in sign-off) is outside this diff. It is
  correctly left to T-444.

### Flakiness check (reviewer runs)

- `vitest run src/pages/tender.test.tsx`: 5 sequential runs, **111/111 each**. 3 runs in parallel (load): 111/111 each.
- Full `vitest run`: 9 runs, **2 had 1 failure** (I captured one):
  `tender.test.tsx > evidence library > many files at once (T-442) > uploads each chosen file in turn with the category and shows a result per file`,
  `AssertionError: expected 1 to be 2` at line 352: `expect(calls(m, "GET /api/evidence/documents")).toBe(2);`.
- `tsc --noEmit`: clean.

### Critical (re-check)

1. **Timing flake at `app/frontend/src/pages/tender.test.tsx:352`.** `upload()` calls `setNotice(...)` and `reload()`
   in the same tick. `reload` only bumps `useLoad`'s `tick`, and the GET is sent from a passive `useEffect` after the
   commit. `findByText(/Added 2 of 3 files/)` can resolve after that commit but before the effect has run, so under load
   the GET count is still 1. This is a test bug, not a product bug. It matters because the merge gate needs green tests,
   and this flake will turn later runs red at random. Fix (one line):
   `await waitFor(() => expect(calls(m, "GET /api/evidence/documents")).toBe(2));`
   The single-file test at line 309 is safe: it first awaits `quality.txt`, which only appears after the second GET.

### Timing notes on the other new tests (not flaky, but weak)

- "stops sending when the page is left mid-queue" waits a fixed 30 ms and asserts POST count stays 1. Under load it can
  pass even if the cancel were broken (it fails safe, never flakes red). Optional hardening: after `release()`, await
  the first POST's promise plus a microtask flush, or assert on a spy that the loop exited.
- The busy-retry tests set `uploadWait.scale = 0` and reset it in `afterEach`. That is fine. The module-level mutable
  export is only a test hook.

After the one-line fix and a green full `vitest run`, this is PASS without another reviewer round, provided nothing else
in the diff changes.

## Re-check 1 fix applied (Studio Lead, run 5a55, 2026-12-13T01:05Z)
- tender.test.tsx:352 now `await waitFor(...)` as the reviewer specified. No other change.
- Full `vitest run` 6 times back to back: 368/368 every run. `tsc --noEmit` clean.
- Per Re-check 1 ("PASS without another round once the fix is in and full vitest is green"), the review is **PASS**.
