# Review: T-387 private landing page `/welcome`

Branch `p/sme-council-tender-drafting/T-387` at `e9d452c4` (diff `main...HEAD`: 9 files, +205 / -2). Reviewer run 2026-12-11.

**Verdict: PASS** (no critical or high findings; 5 low or info items below, none blocking).

## Summary

Adds `app/frontend/src/pages/welcome.tsx` (public, noindex, unlinked landing page: problem, 4 steps, 3 real screenshots of the fictional Harrowmere sample, limits, comparison without competitor names, 7 FAQ items, SUPPORT_CONTACT), routes it in `App.tsx` (PUBLIC set and the auth-outage branch), adds `/welcome` to `CLIENT_ROUTES` in `app/backend/app/spa.py`, 5 frontend tests and 1 backend test.

## Checks

| Check | Result | Evidence |
|---|---|---|
| Honest vs `gtm/LIMITS.md`, `gtm/SALES-SHEET.md`, DOD | PASS | Every figure matches the sources: 18 of 20 surfaced, 0 of 10 honest blocked, misses D08 widened scope and D12 added "always", 8 of 11 added-scope passed at L4, 34 of 45 drafts flagged, 10 of 100 unsupported drafter claims, recall about 0.74 vs 0.8. "Surfaced is not stopped" is stated. Banner says "Private demo. Not a finished product, not an offer, and not tested on real tenders." Screenshot caption says sample drafts and checks are recorded and scripted. "We found no such figures on other vendors' pages" matches `gtm/COMPETITORS.md` line 29. Fills DOD row "Landing page" (`DOD.md` line 73, line 107 item 7) without the pricing part, as DOD says it must until unlock. |
| No price, trial or sign-up offer | PASS | Page text has none; test `shows no price, trial or sign-up offer` asserts a regex over the rendered text. Only CTA is "Sign in (demo accounts only)" to `/login`. Signed-out Shell nav shows only "Tender drafting" and "Help". |
| No competitor names or prices | PASS | Page says "Other tools"; test asserts no CleanTender, Stotles, Thornton, BidWriter, etc. |
| noindex (meta + header) | PASS | `index.html` meta robots `noindex, nofollow` (tested); `app/main.py:32` global `x-robots-tag: noindex, nofollow`; new backend test checks GET and HEAD `/welcome` return 200 with noindex. |
| Not linked from nav or other pages | PASS | `grep` of `src/**/*.tsx` (non-test): `/welcome` appears only in `App.tsx` routing lines and `welcome.tsx`; test scans App.tsx, ui.tsx and every page source for `to="/welcome"` / `href="/welcome"`. |
| Screenshots | PASS | Viewed all three. Only Harrowmere Facilities Ltd (fictional), Hollin Green, Eastvale Borough Council (fictional), Pellwick; sample banner visible on each. No email addresses, no real people, no keys or tokens. PNG chunk scan: no tEXt/iTXt/zTXt/eXIf metadata. |
| XSS | PASS | All content is static JSX text; no `dangerouslySetInnerHTML`; image URLs come from a build-time `import.meta.glob`. `scripts/check_built_html.py dist/index.html`: "ok ... no inline script, style, event handler or javascript: URL". CSP `img-src 'self' data:` covers the hashed PNGs. |
| Image size and bundle | PASS (see finding 3) | Emitted as separate hashed assets, not in the JS: checklist 100.4 kB, coverage 237.5 kB, draft 353.9 kB (about 692 kB), `loading="lazy"`. JS bundle 311.11 kB (93.44 kB gzip). |
| SUPPORT_CONTACT | PASS | Footer uses `SUPPORT_CONTACT` from `../support`; asserted in test. |

## Tests run on `e9d452c4` (worktree clean)

- **Frontend** `npx vitest run`: **315 passed (315)**, 10 files. `npm run build`: ok (output above). `check_built_html.py`: ok.
- **Backend, FULL suite, every `tests/test_*.py` file (148 files), nothing excluded**, on a throwaway Postgres 16 cluster (port 5434, trust auth, data dir `/var/lib/postgresql/t387rev`, stopped and deleted after; conftest made one ephemeral database per process). Venv from `pip install --require-hashes -r requirements-dev.txt`. `TEST_DATABASE_URL=postgresql+psycopg://studio:studio@127.0.0.1:5434/qa_test`, run from `app/backend`. A serial run measured about 5 tests a second (about 45 minutes), so I split the 148 files into 4 parallel pytest processes of about equal size. All 4 exited 0. Outcome counts (from the progress output, because `addopts = "-q"` plus `-q` hides the summary line): **15,529 passed, 60 skipped, 37 xfailed, 0 failed, 0 errors**. The skips come from env-gated `skipif`s (live or eval keys, for example `test_tender_l4.py`, `test_tender_retrieval_eval.py`, `test_migrations.py`); the eval test files were run, and the tests that need live keys skipped.

## Findings

1. **Low: the export FAQ implies every flagged sentence can be attested.** `welcome.tsx` FAQ "Why can my export be blocked?" and the first "differs" bullet say export is blocked until every flagged sentence/claim is "edited, deleted, or attested". `gtm/LIMITS.md` ("Fails closed") says `contradicted` and `unchecked` sentences can never be attested. The wording comes from SALES-SHEET, so it is consistent, but it slightly overstates the attest route. Fix: add "(only unsupported sentences can be attested; contradicted or unchecked ones must be edited or deleted)".
2. **Low: the hero promises word limits; the limits list leaves out the 6-passage recall caveat.** The hero line "Draft every answer inside the word limit" reads as a guarantee. The coverage table checks "within limit" exactly because it can be exceeded, and SALES-SHEET phrases it as what the firm wants. The recall bullet also drops "lower at the 6 passages the app shows" (LIMITS.md, SALES-SHEET). Fix: "Aims to draft each answer inside the word limit" and add "(lower at the 6 passages the app uses)".
3. **Low: screenshots weigh about 692 kB as PNG.** They are lazy-loaded and do not affect the JS bundle, so this is acceptable for a private demo. Converting to WebP or resizing to about 900 px wide would probably cut them to under 200 kB.
4. **Info: `WELCOME_PATH` is exported but unused.** `App.tsx` and the backend use the literal. Either use it in `App.tsx` or remove it. Note that the no-link test only catches literal `to="/welcome"` / `href="/welcome"`, so a future `<Link to={WELCOME_PATH}>` would get past it.
5. **Info (existing pattern): a signed-in user on `/welcome` gets an inert Sign out button.** `App.tsx:99` passes `me` but not `onSignOut` to `Shell`, the same as the existing `/privacy` and `/terms` branch. This was not introduced here. Worth fixing for all three branches in a later task.

Nothing blocks merge.

## Re-check 1 (`fbfd7e30`): PASS

- `git diff e9d452c4 fbfd7e30 --stat`: 2 files, both frontend (`pages/welcome.tsx` +3/-4, `pages/welcome.test.tsx` +9). **No backend file touched**, so the full backend run above (15,529 passed) still applies.
- Finding 1 fixed: the FAQ now says attesting is allowed "only if the check found no evidence for it", and that contradicted or unreadable sentences "can never be attested: edit or delete them". The shorter "differs" bullet ("fixed, removed or attested by a named owner") keeps the general wording. That is acceptable now that the FAQ spells out the rule.
- Finding 2 fixed: the opening line now reads "Drafts aim to fit each word limit". The recall bullet now reads "0.74 when 8 passages are searched ... lower at the 6 passages the app uses".
- Finding 4 fixed: `WELCOME_PATH` removed. A new test asserts the attest caveat, the recall caveat and the absence of "inside the word limit".
- Finding 3 (PNG size, about 692 kB) is unchanged. It was optional.
- Tests: `npx vitest run` twice, both **316 passed (316)**, 10 files. The `App.test.tsx` "keeps the session when the refetch fails with a network error" flake did not appear in either run. `npm run build` ok (JS 311.34 kB, 93.53 kB gzip).

## Erratum (run 21a9, from reviews/T-388-review.md)

The 15,529-passed count above over-counts: the backend has about 13,570 collected tests at this commit, and T-388 reviewer runs on near-identical trees gave 13,479 passed / 61 skipped / 31 xfailed / 0 failed. The shard split probably ran a file twice or the progress output was mis-tallied. No failures were reported in either run, so the PASS stands; the count does not.
