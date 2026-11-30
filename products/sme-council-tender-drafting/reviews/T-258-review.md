# T-258 review: unverified-email state and plain-English 403/429 on the tender pages

Branch `p/sme-council-tender-drafting/T-258` at 86217415, against `origin/main`. Frontend only (4 files, +158/-22).

## Verdict: PASS

There are no critical issues. The suggestions below are small UX polish and can go to the backlog.

## Evidence (run in the worktree's `app/frontend`)

| Check | Result |
|---|---|
| `npx vitest run` | 7 files, **244 passed / 0 failed** (main was 235, so 9 new tests) |
| `npm run typecheck` (`tsc -b`) | clean |
| `npm run build` | built, JS 281.27 kB (84.55 kB gzip) |
| `python3 ../scripts/check_built_html.py dist/index.html` | `ok: ... no inline script, style, event handler or javascript: URL` |

## What the change does

- `aiHeld(me)` = `subscription.status === "trialing" && user.email_verification_required && !user.email_verified`.
- Pack and draft pages render `VerifyBanner` (now exported from `pages/app.tsx`, which has "Send it again"), disable the AI buttons with `busy || held`, and show the hint "Verify your email to use AI drafting". The evidence page shows only the banner, which is right because evidence upload is not an AI-gated route.
- `aiErrorText` maps 403 `email_not_verified` and any 429 to plain English. Other errors (402 plan_required, 403 forbidden, non-ApiError) fall through to `errorText`. It is used only on the AI calls: `act()` on the pack page and the new `aiAct()` on the draft page. Save/edit on the draft page still goes through the old `act`/`errorText`.

## Does the frontend gate match the backend gate?

Backend (`app/backend/app/deps.py:66-69`, `ai_unverified`): `sub.status == "trialing" and settings.require_email_verification and user.email_verified_at is None`. It is applied by `ai_allowed` on exactly four routes (`routes/tender.py:252` extract, `:384` draft, `:396` redraft, `:467` check). The frontend disables exactly those four buttons (extract, draft, check on /pack; redraft, check on /draft). Nothing else is disabled.

- **Field mapping:** `email_verification_required` in `/api/auth/me` comes straight from `settings.require_email_verification` (`routes/auth.py:111`). `email_verified` is `email_verified_at is not None`. `subscription.status` is the raw `sub.status`. All three terms match one-to-one.
- **Members:** the route gate checks `me.user`, the caller, and so does `aiHeld` (the caller's `/me`). A member gets the same answer from both. Members are verified when they accept an invite, and only a verified owner can invite (`verified_owner`), so an unverified member is not expected in practice. If one existed, both sides would agree. The task-handler re-check (`tenant_ai_unverified`, which looks at the owner) is a different rule, but it is already covered by `FailedTask`/`failedTaskText` from T-250.
- **Non-trial plans (active, past_due, canceled, demo):** `aiHeld` is false and the server does not apply the 403. They match. The `makeMe({status:"active"})` test covers this, and `email_verification_required=false` is covered too.
- **`me` undefined/null:** false (not held). The server stays the authority, and `aiErrorText` gives a plain message if it refuses.

## Accessibility

- Buttons use the native `disabled` attribute through `Button` (`ui.tsx:84`), so they are announced as dimmed/unavailable and the click does nothing. The test confirms 0 POSTs on click.
- The hint is a plain `<p>` that follows the buttons in DOM order, so it is read in sequence. Contrast is fine: `text-slate-700` on white.
- The banner is `Alert kind="info"`, which is `role="status"`. The 403/429 messages go into `Alert` (error), which is `role="alert"`, so they are announced.

## Suggestions (not blocking)

1. **Link the hint to the buttons (a11y).** `tender.tsx` (`AiHint` and the four `disabled={busy || held}` buttons): give the hint an `id` and put `aria-describedby` on the held buttons. A screen-reader user who jumps by button or form control would then hear *why* the button is unavailable. Native `disabled` also takes the button out of the tab order. If you want focus-and-explain, use `aria-disabled` plus a guarded click instead.
2. **The hint shows when no AI button is on screen.** `tender.tsx`, `<AiHint held={held} />` in the pack "Next step" card is unconditional. In `checking`, `signed` and `exported` states there is no extract/draft/check button, but the hint still says "Verify your email to use AI drafting". Show it only when one of the AI buttons is rendered.
3. **Expired trial plus unverified.** The server checks 402 `plan_required` before 403 (`deps.py:93-98`). `aiHeld` ignores `trial_ends_at`, so an unverified user whose trial has ended sees "verify your email". After verifying, they then hit "Your trial or plan has ended". This is an edge case, and verifying is still a required step. Optionally, skip the hint when `trial_ends_at` is in the past, so the 402 text shows.
4. **Stale `/me`.** If the user verifies via the email link in another tab, the original tab keeps the buttons disabled until it reloads, because `App` fetches `/me` once. The reverse case (`/me` says verified, server says no) is handled by the 403 mapping. That message says "use the link at the top of the page to send it again", but the banner is not rendered in that case because `held` is false. Options: refetch `/me` on window focus, or on a 403 `email_not_verified` (then the banner appears and the copy is true). Or reword it to "Check your inbox, or resend the link from your dashboard."
5. **Small wording nit.** The 403 text starts "Verify your email to use AI drafting." with a full stop. The hint and 429 text have no full stop ("...try again shortly"). Pick one style.
6. **Test nit.** The `aiHeld` unit test could add a member case (`makeMe({}, "member")` unverified, which gives true) to pin down that role is not part of the rule.

## No regressions found

- `PackPage`, `EvidencePage` and `DraftPage` take `me` as optional with a default `{}`, so existing tests that render `<PackPage />` still compile and pass.
- Non-AI error paths (upload, save, sign-off) still use `errorText`.
- The App.tsx change only passes `me` through. `VerifyBanner` behaviour on the dashboard is unchanged; only the `export` keyword was added.
