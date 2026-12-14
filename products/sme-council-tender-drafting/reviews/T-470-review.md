Verdict: PASS

# Review: p/sme-council-tender-drafting/T-470 (fix() in-flight guard)

Reviewer, 2026-12-14. Diff: `git diff main...p/sme-council-tender-drafting/T-470` (2 files, +22/-7).

## Summary
Adds `const fixing = useRef(false)` to `DraftPageView` (`app/frontend/src/pages/tender.tsx` ~1102). `fix()` returns early if a fix is in flight, sets the flag just before calling `act(...)`, and clears it in a `finally` inside the async callback. Also corrects the `ai_daily_cap_reached` comment (~207) and adds a vitest case (`tender.f9.test.tsx:230`) that sends two clicks in one `act()` and expects exactly one PUT.

Evidence: `npx vitest run src/pages/tender.f9.test.tsx` gave 62/62 passed (my run). The builder reports full suite 476/476, tsc clean, and that the new test fails without the guard (I did not re-check that).

## Is the guard cleared on every path?
- **Early returns** (`!d`, `newText === null` → setLost, empty text → setProblem): all return before `fixing.current = true`, so the flag is never set and cannot get stuck.
- **Success:** the `finally` clears it after the reloads are kicked off.
- **Errors, including 409:** `api` throws, the `finally` inside the callback clears the flag, then `act`'s `catch` shows the problem and reloads on 409. Order: flag cleared, then `setWorking(false)`. The button stays disabled through `working` until the re-render, so there is no gap.
- **`act` itself:** `act` (line 1050) calls `fn()` with no condition of its own, so the callback, and so the `finally`, always runs once the flag is set. No path sets the flag without entering the `try`.
- **Session expiry / redirect:** if `api` throws, the `finally` runs. If it navigates away and never settles, the component unmounts and the ref goes with it. Nothing persists.
- **Unmount:** the ref is per component instance, so a remount starts at `false`.

## Could it wrongly block a later save?
- The guard is global, not per flag. That is correct here: `working` already disables every Remove and Save-rewrite button during a fix, and each fix uses `base_version: d.version`, so two fixes at once would 409 anyway. Once a request settles, the next legitimate fix goes through. The existing `awaiting !== d.version` gate (`canFix`) still controls fixes until the new version has loaded.
- The ref only covers `fix()`. Hand-edit `save()`, redraft and check are unaffected.

## Is the test meaningful?
Yes. Both clicks go inside one RTL `act()`, so React cannot re-render (and so cannot disable the button) between them. That is exactly the case the `working` state misses. The test waits for 1 PUT, then waits 50 ms and checks it is still 1, which catches a late second request.

## Critical issues
None.

## Suggestions (non-blocking)
1. Add a test that a Remove whose PUT fails (409 or 500) still allows a second Remove afterwards. This pins the "cleared in finally" behaviour on the error path, which is currently checked only by reading the code.
2. The fixed 50 ms sleep is fine but slightly arbitrary. A flush of pending promises or `waitFor` on the post-save note would be more deterministic.
3. The Rewrite "Save" path shares `fix()`, so it is covered by the same guard. A one-line twin test for Rewrite is optional.

## Suites (Studio Lead, run 8fe1)
Exact tree: vitest 14 files, 476 passed, 0 failed; tsc clean. Frontend-only diff; backend unchanged.
