# T-488 bug hunt on main (cee2156b), scope T-480, T-481 s1-2, T-482, T-483, T-486

## Environment
Same setup as reviews/T-479-bughunt.md: Postgres 16 was down (started with `pg_ctlcluster 16 main start`, stopped again at the end), role `studio` created, venv from backend/requirements-dev.txt in the scratchpad, `npm ci` in app/frontend, NODE_PATH=/opt/node22/lib/node_modules for Playwright. No product code changed, nothing committed. Servers were stopped by the e2e script traps; no stray uvicorn, vite or proxy processes remain.

## E2E result
`PYTHON=<venv>/bin/python E2E_LOG_DIR=<scratch>/logs bash app/scripts/e2e.sh` (AI_PROVIDER=fake): 26 of 26 scenarios PASS, 0 FAIL (same 26 as T-479). Output: /tmp/claude-0/-home-user-ai-product-studio/a15f9d40-7ff9-5727-9aa6-35254431ff89/scratchpad/e2e.out
Gap: no e2e scenario covers the new over-limit warning, the view-mode "Trim this answer" hint, or the editor lockout text in a real browser (vitest only). My probes below ran them in Playwright; see TESTPLAN suggestions at the end.

## Findings
No high or medium. Four low, two info.

### B-488-1 (low) Live word count in the editor can disagree with the server on three whitespace characters
- Steps: edit an answer with limit 150; type 150 words, then a U+FEFF (BOM) followed by `x` (or 150 words then U+0085 NEL + `x`, or U+001C..U+001F). Compare the editor line with the saved line.
- Expected: the editor count equals the server count (the comment on `countWords` says it mirrors `gate.count_words`).
- Actual: BOM: editor "151 words of 150" with the over-limit warning; after save the server says "150 words of 150", no badge (false warning). NEL (U+0085) and U+001C-U+001F: editor says 149 where the server counts 150 (and 150 vs 151), so no warning appears for an answer the server will call over the limit (false negative, but the page shows the Over the limit badge and hint right after save, and export is still blocked by the gate). Cause: JS `\s` treats U+FEFF as whitespace and not U+0085/U+001C-001F; Python `str.split()` is the reverse.
- Suspect: app/frontend/src/pages/tender.tsx:256-258 (`countWords`, `split(/\s+/)`); backend app/backend/app/tender/gate.py:58-60 and draft.py:301-303.
- Fix idea: split the client on `/[\s\u0085\u001c-\u001f]+/` minus `﻿`, or have the server count be the one source (debounced call). Real-world likelihood: BOM from a paste is the only plausible one.

### B-488-2 (low) Editor stays open on a pack signed off in another tab; Save keeps failing until reload
- Steps: tab A opens an answer and presses Edit, types. Tab B signs the pack off. Tab A presses "Save as a new version".
- Expected: plain error and the editor closes or Save disabled, as the status poll knows the pack is signed.
- Actual: plain message "This pack is already signed off." appears (good, no raw code), but the editor and Save button stay; the same 409 on each retry. Reload shows no Edit, Redraft or Check buttons (correct). No data loss; the user's typed text is still in the box so they can copy it.
- Suspect: tender.tsx:1259-1262 (`editing` is not cleared when `locked` becomes true); `locked` at tender.tsx:1097.

### B-488-3 (low) Claim checker fails closed on benign alternative figure spellings (usability, by design of T-480/T-483)
- Steps (backend `claimcheck.apply_rules`, quote = whole source sentence): claim "limit of indemnity of £12,500 [E-1]" with evidence "£12 500" (space group), or "£5m" against evidence "£5 000 000", "£5.000.000", "£5 mn", or "£5 Mio" (claim "£5 million").
- Expected: either supported (same value) or blocked with a message that says why.
- Actual: all blocked with "A figure, year or code in the claim is not in the cited passages." That is the safe direction; the message is not helpful for a firm whose own documents use spaces or "mn". Same-spelling pairs ("£12 500" vs "£12 500", "£5.000.000" vs "£5.000.000") export. Identical on 01c0b028 (pre-existing, not a regression).
- Suspect: app/backend/app/tender/claimcheck.py figure matching (around the _GROUP_SEP reader near line 1091).

### B-488-4 (low) The extra-figure ambiguity check does not read some spellings of the same figure
Claim "...£5m", evidence "of £5m (excess X)". These X forms are NOT blocked (exported as supported) while their value is 5,000,000 or 5,000 and the sibling spellings are blocked (T-483 SEPS and units list): `£5·000·000` (middle dot), `£5_000_000`, `£5e6`, `£5 mn`, `£5 MM`, `£5 Mio`, `£5 mln`, `£5 millions`, `£5,000 thousand`, `£5 ,000,000` and `£5,000 ,000` (space before comma). For a 5,000 claim: `(excess £5 thousand)`, `£5 Thousand` and Arabic thousands separator `£5٬000` (U+066C). Reason: the unit set is closed to m/k/bn/million (`_UNIT_MULT`, `_AFTER_WORD_FIG`, `_STRAY_SEP_AFTER`) and the group separators to `_GROUP_SEP`; an unknown unit word after the digit is read as "£5" (value 5), so the figure does not match. Impact: this check only hardens an already supported claim against a second, differently-roled figure; the cited figure itself is still found in the source, so it is not a wrong-claim leak. T-486 says an unknown unit "blocks the figure"; it holds for the ASCII-letter lookalikes, not for these real abbreviations (`mn`, `mln`, `Mio`, `MM` are common in finance text).
- Suspect: app/backend/app/tender/claimcheck.py:1075-1076, 1091, 1096, 1102.

### B-488-5 (info) API export-blocked message prints the internal pack status
`GET /api/packs/{id}/export` after reopen plus edit returns 409 export_blocked with "...; not_signed: the pack is 'drafting', not signed off" and the raw `pack_not_ready:`, `not_checked:`, `no_signoff:` prefixes. The coverage page shows the clean sentences only, so a user does not see this unless an error banner prints `message` (the T-482 reason text is the first reason and reads well). Suspect: app/backend/app/routes/tender.py export route and gate.py:225-229. Low risk; mention only because T-443 F-6 wanted internal states never printed.

### B-488-6 (info) Over-limit editor warning, hint, lockout text: no defect found
Details under Passed. Only note: the coverage "Sign-off is not possible yet" first line ("The answers changed or the last claim check did not pass...") is also shown for a pack that has never been checked (fresh draft then edit). It reads acceptably ("or") and matches the T-482 intent.

## Passed (probes, Playwright on limits and indic fixtures, fake AI)
- Boundary in the editor: 150 words no warning, 151 warning "Over the 150-word limit by 1", back to 150 warning gone, 152 by 2, 149 and 0 none; count line "N words of 150" updates every keystroke. Warning is in a `role=status` region that exists before it fills.
- Mixed scripts (Hindi, Urdu, Tamil, [E-1] and [E-1, 2] markers, `[NEEDS FIRM INPUT: x]`, bare dots and dashes, "£5m"): client 12 words equals server 12 after save. 150 words plus `[E-1]` or plus U+200B: 150 on both, no warning.
- Save at 151: stored, view mode shows "151 words of 150", red badge, and the hint "Trim this answer to 150 words or fewer before export." (hint absent while editing, absent at 150). Saving back to 150 clears badge and hint.
- Over-limit save keeps working (saved, version bumps); the pack drops to "drafting" and the coverage page shows the T-482 reason plus per-question "no claim check for its current text".
- 60,000 words: editor counts them, save refused with "Text is too long (at most 30000 characters)." (plain message, text kept). Blank text: "Text can't be empty." Double click on Save: exactly 1 PUT. Stale second tab: "This answer changed since you opened it. Reload and edit the latest version." 375px width with the warning showing: no sideways scroll (0px overflow).
- Signed pack lockout: after sign-off, reload of the answer page shows no Edit, Redraft or Check the claims buttons (also not for the first moment, the T-481 s1 fix holds); PUT draft 409 pack_locked "This pack is already signed off."; redraft, check and draft-all 409 not_ready with the same sentence. Reopen then PUT works (201), export GET 409 with the T-482 text, coverage page shows it and no Export button. 375px signed answer page no overflow.
- Claim checker: all of T-483 SEPS, T-486 Turkish dotted/dotless i units were blocked in my own grid (see B-488-4 for the ones that are not); honest restatements ("(aggregate £5m)", "(excess £250,000)", "(excess £12 500 staff)", "(limit £5.000.000)" for a £5,000 claim) still export. No exception raised by any of ~200 odd-spelling probes (fullwidth digits, Devanagari and Arabic-Indic digits, NBSP, thin space, narrow NBSP, apostrophes, stray separators).

## Suggested TESTPLAN additions
- E2E in tender_limits.cjs: edit Q1 to 151 words, assert the warning and the "Trim this answer" hint after save, edit to 150 and assert both gone.
- E2E: two-tab sign-off then Save (B-488-2), asserting editor closes or Save is disabled once decided.
- Vitest: `countWords` against `gate.count_words` for U+FEFF and U+0085 (B-488-1).
