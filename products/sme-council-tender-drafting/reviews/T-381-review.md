PASS (re-check 1, head b07822f2: must-fix 1-3 resolved; no new must-fix)

Original verdict (613c62e1): CHANGES (must-fix 1-3 below: the recorded sample misstates where its results came from, and 4 of its 9 drafts are raw evidence dumps)

# Review: p/sme-council-tender-drafting/T-381 (head 613c62e1)

Reviewer: reviewer agent, 2026-12-11. Diff: `git diff origin/main...613c62e1` (41 files, +2583/-1).

## Summary

This branch adds the demo seed (`app/tender/demo_seed.py`, run with `python -m`), `POST /api/sample-data`, the
"Try with sample data" button, 32 bundled evidence files, the S04 pack and `recorded_s04.json`.

The engineering is solid:

- **Tenant isolation and authorisation.** The tenant id comes only from `me.tenant.id`. The route uses `Depends(owner)`, and CSRF is covered by a test.
- **Rate limits.** There is a per-minute heavy-route limit and a 5-per-hour limit per tenant.
- **Concurrency.** The loader checks for existing evidence under the `upload:{tenant}` advisory lock, releases the lock while the parser runs, then re-locks and re-checks. The upload route uses the same lock key, so a load can't interleave with a normal upload.
- **One load per tenant.** After a load, the `EvidenceCounter` row and the soft-deleted documents keep it to a single load per tenant, so skipping the upload quota can't be repeated.
- **Parsing.** Bundled files go through the same subprocess parser (`ingest.parse_upload`).
- **Password handling.** The password is printed to stdout once, never logged. The logger `extra` holds counts only. An existing user's password is never changed. A weak `DEMO_OWNER_PASSWORD` is refused before any row is written.

The problem is the content of the recorded run, which is what a prospect actually sees.

## Evidence

- I started a throwaway Postgres 16 on port 5434 (stopped and deleted afterwards).
- `pytest tests/test_tender_demo_seed.py tests/record_sample_run.py`: 12 passed, 1 skipped. The recorder is skipped unless `RECORD_SAMPLE` is set.
- `pytest tests/test_tender_ingest.py tests/test_tender_demo_seed.py`: 110 passed. The full backend suite did not finish within my 10-minute window, so I did not run all of it.
- **Race probe.** I used a temporary test, not committed and deleted afterwards. It ran 4 threads calling `load_sample_data` at the same time on one tenant. Result: `['tenant_busy','tenant_busy','tenant_busy',<pack_id>]`, with 1 pack and 33 documents. There were no duplicates.
- **Inspection of `recorded_s04.json`:**
  - Draft `model` values: `gpt-5-mini` x5 (3 checked_ok, 2 blocked) and `fake` x4 (all blocked).
  - All 12 requirements have `origin: "model"`.
  - Drafts for 4.4(b), 4.5, 4.6 and 4.8 start with `# Quality policy (ISO 9001-style) **Document ref:** ...`, `# Environmental policy ...` and `# Financial standing and turnover bands ...`. These are raw evidence text, not answers. For example, the 4.8 Social value draft is the quality policy.

## Critical issues (must fix)

1. **The recorded data claims a live model produced it.** In `app/tender/sample/recorded_s04.json`, 5 drafts have `"model": "gpt-5-mini"`. They were produced by the offline `ScriptedFakeAI`; the field came from the configured deployment name, not from the provider. `GET /api/requirements/{id}/draft` returns this field (`routes/tender.py:477`).
   - The extract was also hand-read (`tests/record_sample_run.py:20-40`), yet every requirement is stored with `origin: "model"`. The UI then treats them as model-extracted.
   - This breaks data integrity. Anything that later reports quality by model would count scripted output as gpt-5-mini.
   - **Fix:**
     - In the recorder (or as a post-processing step in `demo_seed`), set `model` to a clear label such as `"recorded-scripted"` on every draft.
     - Store the hand-read checklist with a non-model origin. If you add a new value like `"sample"`, the column is `String(10)` and should be checked.
     - Regenerate `recorded_s04.json`.
     - Add an assertion to `test_recorded_run_says_it_is_offline_and_fictional` that no draft's `model` is a real deployment name.

2. **The app never tells the user the results are scripted.**
   - The only labels are in the JSON `note`, which the UI never shows, the pack title suffix "(sample)" and the buyer "Fictional council (sample data)".
   - The button copy (`frontend/src/pages/tender.tsx` ~line 565) says the pack "has already been drafted and checked". A viewer will read the drafts and claim checks as this product's AI output.
   - **Fix:**
     - Mark the sample pack, for example with a `TenderPack` flag or a known marker the API returns.
     - Show a persistent banner on the pack, draft and claims views. Suggested wording: "Sample pack: the checklist was entered by hand and the drafts and checks were produced by an offline stand-in, not by the live AI. Run a real pack to see live results."
     - Update the button copy to match.
     - Add a frontend test for the banner.

3. **Four of the nine drafts are raw evidence-file dumps.** These are 4.4(b) Training, 4.5 H&S/COSHH, 4.6 Quality and 4.8 Social value. Their text begins with markdown headings and document-control lines from the evidence files. They are blocked, but showing them in a demo makes the product look broken, and the 4.8 draft answers the wrong question.
   - **Fix (choose one):**
     - Drop these drafts from the recording and leave the requirements undrafted, so the demo invites the viewer to click Draft. Live AI would then run, which is fine because it is metered normally.
     - Or re-record with scripted drafts that are plausible. This stays labelled under item 2.
   - Update the expected count in the tests (`drafts == 9`) to match.

## Suggestions (not blocking)

- **`tests/test_tender_demo_seed.py:179` asserts nothing.** `... or ".example" in text` is always true, because `@harrowmere.example` appears in the text. Replace it with a regex that finds no email domain other than `*.example`.
- **No concurrency test exists.** Add one like my probe above (N threads, assert one pack). The locking is the property that matters most here.
- **The sample pack skips `tender_max_live_packs` and the `packs:{tenant}` lock.** A tenant that already holds the maximum number of live packs (but no evidence) can end up one over the limit. This happens once at most, so it is low risk, but a check under the `packs:` lock would be cheap.
- **Concurrent clicks return 503.** Losers of the race get `tenant_busy`. That is correct, but a 409 or 429 message such as "Sample data is already loading" would be clearer to users than 503.
- **Each POST parses all 33 files before the second check.** Repeated calls after a successful load are refused at the first check, so the cost is bounded. Even so, consider moving the per-hour limiter ahead of `_rate`'s per-minute limit.
- **In `record_sample_run.py:77`, the page lookup has two problems.** It reads `DocumentPage` rows from all documents in the tenant, evidence included, ordered only by `page_no`, so a quote could match an evidence page. It also contains a leftover `if True`. Filter the query to the tender document.
- **Labels disagree.** The README says the buyer is "Pellwick Parish Council"; the record says "Fictional council (sample data)". Pick one.
- **Function-local imports.** `seed_demo` and `load_sample_data` import inside the function (`sa_text`, `timedelta`, `PLANS`, `hash_password`). Move these to module level unless a circular import forces them.
- **The frontend shows the button when `me` is null.** The server enforces owner-only, so this is harmless, but non-owners would see a button that returns 403.

## Verdict

CHANGES: fix 1 to 3, regenerate `recorded_s04.json`, then re-request review. Everything else on this branch is ready to merge.

## Re-check 1 (head b07822f2)

Verdict: **PASS**.

**Must-fix items:**

1. **Resolved.** Every recorded draft now has `model` set to "scripted-demo (offline, not a live AI run)", which fits in `String(80)`. All 12 requirements have `origin: "sample"`, which fits in `String(10)`. `extract.py:433` deletes only rows with origin `model` and status `proposed`, and the pack status is `drafting`, so a re-extract is refused (409) anyway. Tests now assert no "gpt" and no `"fake"` anywhere in the recording.
2. **Resolved.** `SampleBanner` appears on the Pack, Checklist, Draft and Coverage pages, with the text "...recorded offline with a scripted stand-in, not by live AI...". The button copy has been rewritten to match. Two frontend tests cover the banner.
3. **Resolved.** 4.4(b), 4.5, 4.6 and 4.8 are now left undrafted (5 drafts remain). A test checks that no draft starts with `#` or contains "Document ref".

**Suggestions now done:**

- The vacuous email assertion has been replaced by a regex.
- A parallel-load test was added. I ran it 5 times and it passed every time.
- The `tender_max_live_packs` skip is now explained in a comment.

**Flagged risk: the banner is keyed on the buyer string.** `pack_out` sets `sample = (buyer == "Fictional council (sample data)")`. I accept this for the private demo:

- It only affects the caller's own tenant.
- It controls nothing but a banner, with no effect on authorisation, quotas or data.
- Getting a false banner means typing that exact string into your own pack, and the only result is a cautious disclaimer on your own pack.
- The reverse case (removing the banner from the real sample pack) needs a buyer edit, and `PackIn` has no update route for the buyer.

Before G4 or handover, replace it with a real `TenderPack.is_sample` boolean column (migration and backfill). Until then, keep the constant in one place: it is currently duplicated in `routes/tender.py` and `demo_seed.py` with only a comment linking them. Not blocking.

**Evidence** (throwaway Postgres 16 on port 5434, stopped and deleted afterwards):

- `pytest tests/test_tender_demo_seed.py tests/record_sample_run.py`: 13 passed, 1 skipped (the recorder).
- `-k parallel`, run 5 times: 5 passes.
- `vitest run src/pages/tender.test.tsx`: 83 passed.
- `tsc --noEmit`: clean.
- I did not run the full backend suite; a separate agent is running it.
