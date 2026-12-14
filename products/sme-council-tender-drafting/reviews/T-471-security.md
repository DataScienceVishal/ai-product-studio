# T-471 security pass: sme-council-tender-drafting, f6170c08..main

- Scope: `git diff f6170c08 main -- products/sme-council-tender-drafting/app ':!*/tests/*'` (14 files; main at `8ce0f7bd`).
  Backend: `routes/tender.py` (attest_note, attest_claim IntegrityError, `_withdraw`), `tender/export.py` (`_disclosure`,
  `_question_label`, SAMPLE DATA label), `tender/draft.py` (`supersede_attestations`), `tender/claimcheck.py` (`_FRAG_JOIN`,
  `_FRAG_JOIN_UC`, `store_check`), `tender/labelpairs.py` (year headings, step 2b), `tender_models.py`, migration `0023`.
  Frontend: `pages/tender.tsx`, `pages/legal.tsx`, `pages/app.tsx`.
- Context read: `ADR/0002-signer-attestation.md`, `playbooks/safety.md`, `reviews/T-312b-security.md` (N1, bidi in spans).
- Reviewer: security agent, 2026-12-14. Read-only on main; nothing committed but this file.
- How tested: a throwaway venv in the session scratchpad with `app/backend/requirements.txt`, plus probe scripts that import the
  real modules (`attest_note`, `export.render`, `claimcheck._frag_join`, `_cf_context`, `labelpairs.unbacked`). The Postgres
  backend test suite was **not run**: no database is running here and starting one costs more than this 25-minute pass allows.
  The DB-touching paths (attest, withdraw, supersede, migration) were reviewed by reading the code.

## Verdict: PASS (no high or medium findings; two low follow-ups, three info notes)

## Section results

| Area | Result | Evidence |
|---|---|---|
| 1. `attest_note` visible-character minimum | PASS with L1, L2 | Probe (`attest_note` imported): Cf (RLM, ALM U+061C, U+2061/2062, tag U+E0041, U+1D173), Zl/Zp, C0/C1, Cs/Co/Cn, Hangul fillers U+115F/1160/3164/FFA0, braille blank U+2800, NBSP/ideographic-space padding and lone variation selectors are all **refused**. Real notes such as `Payroll export Nov 2026` are accepted. Length: `len(note) > 500` counts code points, which matches `String(500)` in Postgres. `AttestIn.note` has `max_length=2000` before trimming. Bypasses: see L1 (an invisible mark counts as the one extra mark) and L2 (unbounded mark stacking). |
| 2. attest_claim IntegrityError handling | PASS (I1) | `routes/tender.py:892-899`. The driver is psycopg 3.3.9 (`requirements.txt:653`). `e.orig.diag.constraint_name` is set for a unique-index violation, and for a partial unique index it is the index name, `uq_claim_attestations_active` (`tender_models.py:207`, migration 0020:45). Any other violation is re-raised and reaches the `main.py:157-166` catch-all, which returns a generic `internal_error` body with only a request id, so nothing leaks to the client. The engine uses `hide_parameters=True` (`db.py:41-42`), and `logs.safe_exception` keeps only the type and SQLSTATE for DB errors, so the note and span never reach the logs. Race: attest takes `_lock_pack` (FOR UPDATE) and re-reads the newest draft and the active count under the lock. The draft and check workers hold FOR SHARE on the same pack row (`draft.py:610`, `claimcheck.py:5472`), so attest, `save_version` and `store_check` are serialised. A 409 is returned only for a real duplicate. |
| 3. `_withdraw` / `void_reason` / migration 0023 | PASS (I2) | `_withdraw` looks the row up with `scoped(ClaimAttestation, me.tenant.id)`, `pack_id == pack_id`, `FOR UPDATE`, owner-only (`Depends(owner)`), so another tenant's or another pack's id gives 404. `supersede_attestations` filters on `tenant_id` and the draft ids come from a tenant-filtered select (`draft.py:135-137`, `148-149`), or from the single draft in `store_check`. Migration 0023 adds a nullable `VARCHAR(20)` (a metadata-only change in PG 11+) and backfills `withdrawn` only where `voided_at IS NOT NULL`. `downgrade` drops the column, which loses only the reason, and `voided_by IS NULL` still marks system voids. It is the only child of 0022, so there is one head. `void_reason` is not returned by any API. |
| 4. Export `_disclosure` and SAMPLE label | PASS | Tenant and pack isolation: `effective_attestations` (`export.py:93-127`) selects by `tenant_id`, `pack_id` and `voided_at IS NULL`. It keeps a row only when its claim row exists in this pack's latest draft of a confirmed question, with the same span, verdict `unsupported`, and matching stored, attested and real text hashes. Emails are selected with `User.tenant_id == tenant_id`. So a voided row, a superseded row, an old-version row or another pack's row cannot appear. `clean()` covers every user-controlled string in the new code: question ref and text (`_question_label`), `claim_span`, `email` / "an account since removed", `note`, and the header summary line. The SAMPLE strings are constants. Render probe (`export.render` with a fake `Rows`): a note `Payroll ]]></w:t><w:t>INJECT & <b>` comes out XML-escaped (no raw `<w:t>INJECT` in `document.xml`), and `\x00`, `\x01`, `\x07`, `\x0b` and U+FFFE are stripped. SAMPLE DATA appears in both the header and the body when `is_sample`. `is_sample` is set only in `demo_seed.py:120`. No route writes it, so a tenant cannot set or clear it. Spoofing the label by typing "SAMPLE DATA" in a real pack's title is possible but harmless: it only marks the user's own file as not for submission. |
| 5. DoS in draft.py / labelpairs.py / claimcheck.py diffs | PASS (I3) | `_FRAG_JOIN` now uses one flat class (no nested quantifier). Timings at 100k chars: `To`+junk\*N 0.009 s; `To`+(junk space)\*N 0.16 s; `(" T"+junk+" ")*N` 0.82 s; `_cf_context` mixed 0.19 s. All scale linearly from 2k to 20k to 100k. `_FRAG_JOIN_UC` has the same shape without `\s`, so it is also linear. `_year_heading` scans only the label segment's words, so it is linear in the text. `_year_block_blocked` is O(holders x run<=64) per claim figure, see I3: 0.23 s at realistic worst case (6 passages of 1,700 chars, a 4,000-char span with 235 figures). All rules run in the killable child with `RULES_TIME_LIMIT_S = 10` and fail closed (`claimcheck.py:5240-5290`). |
| 6. Frontend XSS / sensitive data | PASS | `grep dangerouslySetInnerHTML\|innerHTML\|href={` over `pages/tender.tsx`, `legal.tsx` and `app.tsx` finds nothing. The new `cardMsg` is rendered as a React child in `<Alert>{cardMsg}</Alert>`. It is either a constant or `errorText(err)` (the server's message, as text). `confirmRedo` takes a number. `failedTaskText` and the new `AI_LIMIT_CODES` copy are constants keyed by server code. No new data is shown to members. The `legal.tsx` change adds disclosure text: the appendix lists evidence file names and quotes that may name staff, which is correct and better for transparency. |
| Secrets in the diff | PASS | `git diff f6170c08 main -- products/sme-council-tender-drafting` grepped for `key\|secret\|token\|password\|BEGIN .*PRIVATE`: no credentials, only UI copy and identifiers. No dependency files changed, so earlier pip-audit and npm audit results still hold. |

## Findings

### L1 (low): an invisible combining mark counts as the "one extra mark", so 6 glyphs pass the 12-visible minimum
`app/backend/app/routes/tender.py:701-709`. After any base character, the loop counts the first `Mn`/`Me` as visible. Several `Mn`
code points are default-ignorable and render as nothing. Probe results, all **ACCEPTED** with 6 visible letters:

```
"".join(c + "͏" for c in "abcdef")      # COMBINING GRAPHEME JOINER
"".join(c + "️" for c in "abcdef")      # VARIATION SELECTOR-16 (also U+FE00-FE0E)
"".join(c + "\U000E0100" for c in "abcdef")  # VARIATION SELECTOR-17.. (U+E0100-E01EF)
"".join(c + "᠋" for c in "abcdef")      # MONGOLIAN FVS1 (U+180B-180D, U+180F)
"".join(c + "឴" for c in "abcdef")      # KHMER VOWEL INHERENT AQ (U+17B4-17B5)
```

Impact: the owner can attest with a 6-character source note, for example `abcdef`, which looks the same as a 6-character note in
the buyer's file. That breaks the ADR 0002 rule that the signer must say where the fact comes from (the 12-character floor). It is
a quality and accountability control on the owner's own statement, not a confidentiality or integrity breach of another tenant,
hence low. Fix: treat the default-ignorable marks as invisible, either refused like Cf or never counted. For example, add
`_IGNORABLE_MARKS = {U+034F, U+17B4, U+17B5, U+180B-U+180D, U+180F, U+FE00-U+FE0F, U+E0100-U+E01EF}` to the refused set, since a
source note never needs them. Mirror the change in `attestNoteProblem` and add the five inputs above as refusal tests.

### L2 (low): unlimited stacking of combining marks, now in a DOCX table cell
`routes/tender.py:701-711`. Marks beyond the first are allowed without limit. `"abcdefghijkl" + "́"*488` (12 letters,
500 code points) and `"".join(c + "́"*40 for c in "abcdefghijkl")` are both **accepted**. In Word, a deep mark stack draws
far above and below its line, over neighbouring table rows. In the new disclosure table (`export.py:183-184`) the note cell sits
beside "Signed as true by" and above the next attested sentence, so a crafted note can visually cover the signer email or the next
row's sentence in the buyer's copy. This was also possible before (marks were allowed in T-312), so it is not a regression. The
move from header to body only changes where it lands. Fix: allow at most 3 consecutive `Mn`/`Me` after a base (enough for
Vietnamese and Indic clusters), for example `re.search(r"[̀-ͯ...]{4,}")`, or count category runs in the existing loop
and refuse when a run exceeds 3. Apply the same cap in the client mirror.

### I1 (info): the "logged by name" comment is not what the code does
`routes/tender.py:893-897`. The comment says another violation "is logged by name", but the `log.error` call carries only
`pack_id` and `claim_id`, and `safe_exception` hides the DB message. Adding
`"constraint": e.orig.diag.constraint_name` to `extra` is safe (it is a schema identifier, not row data) and would make the
500 diagnosable.

### I2 (info): no CHECK constraint on `void_reason`
Migration `0023` and `tender_models.py:223`. The column takes any 20-character string. Only two server-side literals write it
today. A `CHECK (void_reason IN ('withdrawn','superseded'))` would keep the audit field clean if a later code path writes it.
Not exploitable: no API accepts the value.

### I3 (info): `_year_block_blocked` costs O(holders x run) per claim figure
`labelpairs.py:305-315`. Its cost grows with the number of pairs holding the figure. Synthetic worst case: one 262k-char evidence
text and a 4,000-char span with about 235 figures took **17.4 s** in `unbacked`, against 0.15 s with step 2b stubbed out. This
input cannot happen through the product: evidence reaches the checker as at most `APP_PASSAGES = 6` passages of
`APP_PASSAGE_CHARS = 1700`, where the same attack takes **0.23 s**. The whole rule set also runs in a killable child that fails
closed after 10 s. Note it only for any future caller that passes whole documents. Hoisting
`_lstems(_no_years(q.p_words))` per pair (memoising on `id(q)`) would make it linear.

### Carried over, not new: bidi controls in claim spans (T-312b N1)
Draft text is not Cf-filtered (`FreeText`), so `claim_span` can contain U+202E. The render probe confirms it reaches the new
disclosure "Sentence" cell (`export.py:182`). Its effect ends at the cell's paragraph, the same text is already in the answer
body and the appendix, and emails are ASCII-only (`auth.py:32-38`), so the email cell cannot be reordered. No change to the
earlier N1 assessment.

## Not checked
- Backend pytest suite against Postgres (not started; see above). The probes import and run the real functions instead.
- pip-audit / npm audit: no dependency files changed in this range.
