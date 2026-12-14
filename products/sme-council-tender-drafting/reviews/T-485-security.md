# T-485 security pass (Always-On): sme-council-tender-drafting, ed75402f..06c27d19

- Scope: `git diff ed75402f HEAD -- products/sme-council-tender-drafting/app`. The clone is shallow, so `ed75402f^` does not
  resolve. `ed75402f` itself only touches the board, so the diff from it holds the same app changes. App files changed:
  `backend/app/tender/claimcheck.py` (T-476, T-477, T-298 F2b, T-480, T-483), `backend/app/tender/gate.py` (T-482 B-481-1),
  `frontend/src/pages/tender.tsx` and `frontend/src/ui.tsx` (T-481, T-481 s2), plus their tests.
- I did not repeat T-471 (`reviews/T-471-security.md`, f6170c08..8ce0f7bd).
- Reviewer: security agent, 2026-12-14. Read-only on code. Nothing committed.
- How I tested:
  - Timed every new regex on 100k-character adversarial strings with a probe script that imports the real module (script in
    the session scratchpad, not committed).
  - Probed exceptions end to end through `apply_rules` and `apply_rules_guarded`.
  - Ran targeted tests only, against local Postgres:
    - `tests/test_tender_claimcheck_t298.py`, `_t476.py`, `_t480.py`, `_t483.py` and `test_tender_gate.py`: all passed.
    - `tests/test_tender_export.py` and `tests/test_tender_review.py`: all passed.

## Verdict: PASS (no high or medium findings; one low, three info)

## Section results

| Area | Result | Evidence |
|---|---|---|
| 1a. ReDoS in the new claimcheck regexes | PASS | No new pattern has ambiguous nested repetition. Every repeated group needs a separator (`[.,]`, `_GROUP_SEP`) or a fixed `\d{3}` first. Timings at about 100k chars, each compared with a 10k string:<br>- `_AFTER_WORD_FIG` (`claimcheck.py:1091`): the 11 shapes tried (long digit run + `x`; `1.1.1…x`; `1.11…`; `1 111 111…x`; `1 111.1…`; NBSP+comma groups; apostrophe groups; 100k spaces before the unit; 100k-letter word; word + 100k spaces) took at most **0.011 s**, linear from 10k.<br>- `_STRAY_SEP_AFTER` (`:1096`): `,,,…x`, `,.…` + 100k spaces, `,` + 100k spaces took at most 0.008 s.<br>- `_UK_FIG`, `_CONT_FIG`, `_AMBIG_DOT3`, `_AMBIG_COMMA3` fullmatch: at most 0.002 s.<br>- `_GROUP_SEP_BETWEEN.sub`: 0.002 s.<br>- `_STRICT_AFTER` with the new bracket and dash branches (7 shapes): at most 0.005 s.<br>- `_RESTATE_END_BRACKET` and `_RESTATE_END_DASH` on 200k chars: 0.001 s.<br>Each match is anchored at `fend` and reads at most the next word and figure, so the per-figure loop in `_cover_conflict` stays linear. It is still capped by `_COVER_FIG_CAP`. Backstop: production reaches these rules only through `apply_rules_guarded` (`:5568`, `:5571`), with a 10 s killable child. |
| 1b. Can the claim gate fail open | PASS (L1) | **Exceptions:** the child catches `BaseException` and returns only the type name. The parent then calls `_fail_closed`, which marks every sentence `unchecked`, so `blocking()` is True. I checked this end to end (see L1).<br>**`_same_fig_other_role`:** a `False` result only means "this extra block rule does not fire". It never grants support on its own. The figure licence still needs `_STRICT_GAP` and `_STRICT_AFTER` as before.<br>**Mixed or unknown groupings:** these return True, so they block (`:1139`).<br>**Decimal handling:** `Decimal` errors are caught and the loop continues (`:1145-1149`). That only skips the extra block, which leaves the pre-T-298 behaviour. 28-digit context rounding can only add equalities, so it can only add blocks.<br>**T-476 refactor (`_signed_cells_only`, `_missing_in_context`):** this hoists `_claim_sign_class` out of the loop and builds an `is_other` dict. The logic is unchanged, and the T-476 tests pin it. |
| 1c. gate.py B-481-1 | PASS | `gate.py:199-211`. A pack that is not exportable still gets a `pack_not_ready` reason in every branch. Only the wording changed (`_CHECK_FAILED_TEXT`, `:185`). The text is a constant, so it holds no user data or internal status. A `BEFORE_CONFIRM` pack still gets `not_confirmed`. |
| 2a. Client bypass of edit and export gating | PASS | T-481 changes only the client (`tender.tsx:606`, `:1097`: unknown status now counts as locked). That is stricter, not looser. The server checks are unchanged (`routes/tender.py` is not in the diff):<br>- `edit_draft` (`routes/tender.py:602-612`) takes `_lock_pack` FOR UPDATE and returns 409 `pack_locked` on `signed` or `exported`.<br>- `queue_draft`, `redraft` and `queue_check` refuse states outside the drafting and check sets.<br>- Requirement add and patch return 409 (`:438`, `:467`).<br>- `export_docx` (`:950-975`) runs the full gate under the pack lock and needs `X-Requested-With`.<br>Tests that prove this, all passing: `test_tender_export.py:296` (PUT draft returns 409 on an exported pack), `test_tender_review.py:60` (409 on a signed pack) and `:200` (requirement edit after sign-off), `test_tender_export.py:73/80/88/96`, and `test_tender_gate.py` (claims_blocked and the new reason). |
| 2b. XSS in reason and status text | PASS | No `dangerouslySetInnerHTML` or `innerHTML` in `pages/tender.tsx` or `ui.tsx`. The only `href={` is the internal `Link` (`ui.tsx:41`), which this diff does not change. New output is rendered as React text children:<br>- `EditCount` shows numbers and the server's `word_limit`.<br>- `StatusError` shows constant text.<br>- `over-limit-hint` shows `d.word_limit`.<br>- The server's export reason reaches the page through the existing `errorText` path, as text.<br>`aria-describedby` gets a constant id. |
| 2c. Client-side ReDoS (`CITE_RE`, `tender.tsx:255`) | PASS | Node, about 100k chars: `[E-1, 1, 1…`: 18 ms. Long digit run: 2 ms. `[ E-1` + 100k spaces: 0 ms. Repeated `[E-1,` + spaces: 1 ms. It only runs on the user's own textarea. |
| Secrets in the diff | PASS | Grepped the diff for `key`, `secret`, `token`, `password` and `BEGIN .*PRIVATE`: only identifiers and UI copy. No dependency manifests changed, so earlier pip-audit and npm audit results still hold. |

## Findings

### L1 (low): a Unicode case-fold unit raises KeyError and crashes the whole draft's check (fails closed)
- Where: `backend/app/tender/claimcheck.py:1129`, `mult = _UNIT_MULT[unit_word.lower() if unit_word else ""]`.
- Cause: `_AFTER_WORD_FIG` and `_STRAY_SEP_AFTER` use `(?i)`. Python's Unicode IGNORECASE matches `mıllıon` (dotless ı, U+0131)
  and `MİLLİON` (U+0130) against `million`. `.lower()` does not map these back to `million`: it gives `mıllıon` and
  `mi̇lli̇on` (with U+0307). So the dict lookup raises `KeyError`. The Kelvin sign `K` (U+212A) lower-cases to `k` and is fine.
- Evidence (claim `...limit of indemnity of £5m [E-1].`, passage `We hold public liability insurance of £5m (excess 5 mıllıon).`):
  `apply_rules` raises `KeyError`. `apply_rules_guarded` logs `child_KeyError` and returns `unchecked` with "The automatic check
  failed, so this sentence was not checked.", so `blocking()` is True.
- Impact: this fails **closed**, so no unchecked claim can be exported. But evidence text holding one of these spellings (a
  Turkish-locale document, or one planted by a colleague in the same tenant) turns every sentence of every draft that cites it
  into `unchecked`. That is a self-DoS inside the tenant only. It does not cross tenants and leaks no data.
- Fix: read the unit with `unit_word.casefold()` and use `.get(..., None)`. If the unit is unknown, return True (block this
  figure) instead of crashing the whole draft. Or drop `(?i)` for the unit group and use an explicit `(?:[mM]|[kK]|[bB][nN]|[mM]illion|MILLION)`.
  Add a test row with `mıllıon` / `MİLLİON` to t483.

### I1 (info): `\d` is Unicode-wide in the new figure patterns
`_AFTER_WORD_FIG`, `_UK_FIG` and `_CONT_FIG` use `\d`, which also matches Arabic-Indic, fullwidth and other Nd digits. `Decimal`
accepts them, so the value check stays consistent: `(excess ٥m)` is read as 5m and blocks like `(excess 5m)`. This is fail-closed
behaviour, so nothing to fix. It is noted for whoever next narrows these patterns.

### I2 (info): a `_same_fig_other_role` False result is not a licence
The value check only adds blocks. If a future change makes its `False` path grant support (for example, an allow-list word
that skips `_STRICT_AFTER`), it would need a new security look. Today `_bound_cover` returns `None` (no bind) on True and falls
through to the pre-existing rules on False.

### I3 (info): shallow clone
`ed75402f^` cannot be resolved in this clone. I used `ed75402f` as the base. It is a board-only commit, so the app diff is the same.

## Board tasks
No FAIL sections, so no board task is required. L1 is a low follow-up. Suggested task: "tender claimcheck: casefold-safe
unit lookup in `_same_fig_other_role` (T-485 L1)". Nothing is exposed now. There is no urgent item for Vishal.
