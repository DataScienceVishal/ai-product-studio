# Review: p/sme-council-tender-drafting/T-451b (head 728ff417)

Verdict: PASS

## Summary
The diff touches only `app/tests/e2e/tender_flow.cjs` and adds `T-451b-build.md`. No product code changed. It fixes both stale assertions from `reviews/T-451-e2e.md`:
1. Step 3 now uploads both files in one `setInputFiles` pick, as T-442 intends. It then waits on each row of `evidence-results` for the file name and that row's own `Added (N passages)`, and finally checks that the list has exactly 2 rows.
2. Step 5 now asserts `N supported claims (no action needed)` with N of at least 1, instead of the removed table cell "Supported". It also waits for the `supported-claims` details element, checks that `review-card` count is 0, checks that no "To review:" text shows, and keeps the old check that no claim is unsupported, contradicted or not checked.

## Evidence (my own runs, worktree /tmp/claude-0/wt-rev451b at 728ff417, DB rev451b_e2e)
Command: `E2E_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/rev451b_e2e bash app/scripts/e2e.sh`
- Run 1: `exit=0`, **21** `E2E PASS` lines, 0 FAIL (logs /tmp/claude-0/rev451b_logs1, output /tmp/claude-0/rev451b_run1.out)
- Run 2: `exit=0`, **21** `E2E PASS` lines, 0 FAIL (/tmp/claude-0/rev451b_run2.out)
- First and last lines: `E2E PASS: tender core flow (7 steps)` ... `E2E PASS: core flow`.
- API log, run 1: two `POST /api/evidence/documents` -> 201 about 100 ms apart (06:48:05.089, 06:48:05.185). Both files really uploaded, so the "only one POST" bug from T-451 is gone.

### The 20 vs 21 PASS discrepancy is settled
I counted statically: the 8 looped specs contain 19 `runScenario(...)` calls (refusal 1, limits 1, unicode 2, layout 1, export 3, regression 6, inputs 3, outage 2). Add tender_flow and core_flow and the expected total is **21**. Both of my runs printed 21. No spec is skipped or left unrun. The builder's "20 per run" in `T-451b-build.md` is a miscount, and the QA figure of 21 is correct. Fix the note (suggestion 3). It is not a test problem.

## Critical issues
None.

## Assessment against the brief
- **Precision:** neither assertion was weakened. The regex `\b[1-9]\d* supported claims? \(no action needed\)` matches only the F-9 summary (`tender.tsx:1222`) and needs at least 1 supported claim. It is tighter than the T-451 proposal `/\bsupported claims?\b/i`. The negative check for `unsupported|contradicted|not checked` is kept.
- **Deterministic waits:** yes. Each `nth(i)` row waits for its own name and its own `Added (...)` text. A row reads "Waiting" or "Uploading…" until done (`tender.tsx:767`), so the test cannot move on before both uploads finish. Row order follows the pick order (`results.map`). The `count()` check runs after both waits, so it is not racy. Two clean runs agree.
- **Zero-flag check:** mostly sound, with one gap (suggestion 1). The page has clearly rendered: the Verdict column header, the `supported-claims` element and the summary text all depend on `claims.data` and the draft. The `review-card` condition (`tender.tsx:1108`) also needs `status` from `usePackStatus`. That is a separate fetch, and no assertion waits for it, so in principle the count of 0 could be read before `status` arrives. In practice a regression that flagged claims would also put "Unsupported" in the table and fail the kept `doesNotMatch`, so the risk is low.

## Suggestions (non-blocking)
1. Give the zero-flag state a positive anchor. Before counting `review-card`, wait for `getByTestId("next-review")` with text `No other answers have flagged sentences.` (`tender.tsx:1161-1163`, needs `cov.data`). Better, run the count with `expect.poll` or a short stable wait after the pack status has loaded. That turns "nothing shown" into "the flag-first page loaded and says there is nothing to review."
2. `claims` (innerText) is read before `supported-claims` is awaited. It works because the regex would fail otherwise, but waiting first and then reading the text reads more naturally.
3. Change `T-451b-build.md` to "21 `E2E PASS` lines" so the record is accurate.
4. The T-451 gap still stands: no browser e2e covers a flagged claim (To review: 1, Remove/Rewrite, re-check, sign-off opens). This branch only covers the zero-flag case. Keep the follow-up task on the board.
