# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 74ca (2026-12-12T08:09Z): tender tool test gaps slice 3 merged. New automated tests for bad input (F5), session logged out in another tab (U5), AI timeout (F1), and Hindi/Tamil/Urdu evidence (L2). e2e now 19 PASS 0 FAIL. Two small user-facing wording bugs found (blank pack title shows raw validator text; an AI timeout says "something went wrong" instead of "took too long"), queued as T-424. Left: Postgres-down tests (F3/F4).
- run 3166 (2026-12-12T09:05Z): T-424 merged. An empty pack title now reads "Pack title can't be empty." instead of raw validator text. The AI-timeout message was already correct ("took too long"); a test now pins it. Evidence search is tested in Hindi, Tamil and Urdu within one account. Backend 13,597 passed, 0 failed; e2e 19/19 pass.
- run 04bd (09:51Z): T-404 merged. AI redrafts now respect the 50-versions-per-question cap, and a redraft on a full question is refused straight away (no AI cost) with plain advice. Backend 13,697 tests, 0 failures; frontend 352 pass.
- run 04bd (10:10Z): T-425 merged. Too-short input errors now read as plain English from the server (for example "Pack title can't be empty."). Backend 13,701 tests, 0 failures, on the merged tree.
- run aad4 (2026-12-12T10:57Z): T-402 merged. A single actor can no longer lock real prospects out of sign-up for the day: the 200/day limit now only raises an alert in the logs, and a 2,000/day backstop still pauses sign-ups. Backend 13,704 tests, 0 failures.

- Run 2f17 (2026-12-12T11:57Z): T-426 done. The sign-up cap follow-ups are fixed in the tender app, and the soft/hard daily sign-up cap is now in the starter template, so future products get it. Reviewer PASS. Full suites green: tender 13,610 passed, starter 894 passed.
- Run c1fa (2026-12-12T12:58Z): T-411 merged (tender app). Long labels no longer cut Hindi letter clusters or flag emoji in half; the "this is taking a while" notice now uses the server's clock, so a wrong PC clock can't trigger it; background AI jobs stop retrying errors that can never succeed and log the right reason. Reviewer CHANGES then PASS. Backend 13,717 passed, 0 failed; frontend 354 passed.
- run f0f9: T-427 merged: the sign-up soft-cap warning test now really proves the lock (fails with it removed), tender and starter. Alert wiring moved to T-428 for the first deploy.
