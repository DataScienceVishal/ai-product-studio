# T-492 bug hunt (Always-On 2), main at 1ca1b7f4

Scope: T-489 (editor word count, editor closes when signed elsewhere), T-490 slices 1-3 (plain export_blocked message with `codes`, never-checked wording, claim checker mn/mln/Mio/MM/thousand/e6), T-443 slice 3 (earlier source notes as one-click buttons).

## Environment
Same setup as T-488-bughunt.md: Postgres 16 was down (`pg_ctlcluster 16 main start`, stopped again at the end), role `studio` created, venv from backend/requirements-dev.txt in the scratchpad, `npm ci` in app/frontend, NODE_PATH=/opt/node22/lib/node_modules, AI_PROVIDER=fake, no `playwright install`. No model calls, no spend.

## E2E result
`PYTHON=<venv>/bin/python E2E_LOG_DIR=<scratch>/logs bash app/scripts/e2e.sh`: 27 of 27 scenarios PASS, 0 FAIL (T-488 had 26; the new one is "tender signed elsewhere and lockout", which now covers the T-489 editor close). Output: scratchpad/e2e.out. Vitest `tender.t443s3.test.tsx`: 5 of 5 pass.

## Findings
No high. One medium (fixed on this branch), two low.

### B-492-1 (medium, FIXED) A claim written "£250 thousand" is backed by evidence "£250 MM" / "£250 millions" / "£250 mil" (1000x invented figure exports)
- Steps (backend `claimcheck.apply_rules`, quote = whole source sentence): claim "We hold insurance of £250 thousand [E-1]." with evidence "We hold insurance of £250 MM." (also "£250 mm", "£250 millions", "£250 mil").
- Expected: blocked, the claim says £250,000 and the source says £250 million.
- Actual: exported as supported. "thousand" was not a scale word on the support side (`_SCALE`), so the claim figure was read as bare 250, which equals the bare 250 of the source's unread unit word. The same claim against "£250 million", "£250m", "£250 mn", "£250 Mio" is blocked (those units are read). Not a regression of T-490c: the base cee2156b gave the same result (and it additionally exported "£5 mn" vs "£5 thousand", which T-490c fixed). The reverse spelling, claim "£250 mm" against evidence "£250 thousand", also exported and now blocks.
- Suspect: app/backend/app/tender/claimcheck.py:337-338 (`_SCALE`, `_SCALES`).
- Fix (done): "thousand" is a scale word (x1,000) for a POUND figure only; a bare "640 thousand litres" is untouched (T-361 case C5h needs that). Side effect, an improvement: "£250 thousand" now also matches "£250,000" and "£250k". Tests: app/backend/tests/test_tender_claimcheck_t492.py.

### B-492-2 (low) Extra-figure check still does not read some spellings of the cited figure (continuation of B-488-4)
Claim "...£5m", evidence "of £5m (excess X)" exports for X = "£5 mil", "£5 mill", "£5 mns", "£5 mlns", "£5 mios", "£5 Mil.", "£5 millón", "£5 millones", "£5 MMs" (all 5,000,000 in a different role). The listed spellings from T-490c (mn, mln, Mio, MM, millions, thousand, e6) all block. Same impact as B-488-4: hardening only, the cited figure is itself in the source, so nothing is invented. Suspect: claimcheck.py:1099 (`_UNIT_ALT`) and `_UNIT_MULT` at 1112. Fix idea: add `mil|mill|mns|mlns|mios|mils`; or treat any alphabetic word glued to a digit after a pound sign as "unknown unit, block the second figure" (fail closed).

### B-492-3 (low) Claim figure with an unread unit word still matches evidence with a different unread unit word
Claim "£5 mil" / "£5 millions" / "£5mm" against evidence "£5 b" or "£5 mnemonic" exports (both read as bare 5). Needs two unusual spellings at once, so a hand-made case only. Fix idea: a unit word right after a pound figure that is not in the read set makes the figure unreadable (block). Not fixed: needs a design call on fail-closed breadth.

## Passed (probes)
- Source-note buttons (T-443 s3), by code and vitest: the notes come only from `GET coverage` `attestations`, which is built from `load_rows(db, me.tenant.id, pack_id)` and `effective_attestations` (live, non-voided, same pack, same tenant), so notes of another tenant or another pack never reach the page (no IDOR path). Notes are rendered as React text, `title` and `aria-label` (HTML or script text shows literally, no injection). Long notes: server limit 500 chars, button is `truncate` with max-w 16rem and the full text in title. Duplicates collapse (`!out.includes`), at most 3, newest first, each re-run through `attestNoteProblem` so an invalid old note is never offered. Empty pack and signed-off pack: no attestations or `owner` false/locked, no form, no buttons. A note whose claim changed (attestation voided by an edit) is no longer offered, which is acceptable.
- export_blocked message: `reasons_message` strips the `code:` prefix (code names cannot contain ": "), capitalises, ends each sentence, de-duplicates; raw codes only in the `codes` field. Reviewed all 14 reason strings in gate.py and export.py: none prints an internal status. `no_signoff` now replaces `not_signed: the pack is 'drafting'`. `AppError.extra | body(...)`: the standard error fields win over `extra`.
- Never-checked wording: "No claim check has run yet. ..." only when no draft has a `check_sha256`; a pack checked once and then edited keeps the "answers changed" text.
- Claim checker, ~2,000 pair probes of claim spelling vs evidence spelling (mn, mln, Mio, MM, mm, millions, thousand, k, bn, e6, grouped, dotted, comma-decimal, "£5 000 000"): no exceptions, no invented figure remains other than B-492-1 and B-492-3. Honest restatements still export.
- Editor (T-489): e2e "signed elsewhere" scenario passes: plain message, editor closes, text kept, no Edit/Redraft/Check after reload.

## Verification of the fix
`PYTHONPATH=. pytest -q tests -k "claimcheck or tender"` in app/backend with the fix: 14,257 passed, 52 xfail (existing), 0 F/E. `tests/test_tender_claimcheck_t492.py`: 18 passed with the fix; on main the "backed by a million spelling" cases fail. The first attempt (bare "thousand" also scaled) broke T-361 C5h and was narrowed to pound figures.

## Suggested TESTPLAN additions
- Backend: a paired-spelling grid (claim unit x evidence unit) asserting value-equal pairs export and value-different pairs block (extend t492 file).
- E2E: coverage page after export_blocked shows no "pack_not_ready:" or other `code:` text.
