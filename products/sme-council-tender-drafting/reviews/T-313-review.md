# Review: p/sme-council-tender-drafting/T-313 (slice 1, security S5/S6 follow-ups)

Reviewer: reviewer agent, 2026-12-06. Head reviewed: `3a14c3f9` (one commit on main).
Diff: `app/routes/tender.py` (+6/-5), new `tests/test_tender_t313.py` (74 lines).

## Summary

Small, focused change that does what the T-312 security gate asked:

- **S6 (note sanitising):** `attest_note` now refuses category `Cc`, which adds the C1 range U+0080-U+009F (NEL, CSI and so on) on top of `LINE_BAD`'s C0 range. Combining marks (`Mn`, `Me`) no longer count towards the 12-visible-character minimum, so `"abc" + 12 combining accents` or variation-selector padding is refused.
- **S5 (409 not 500):** `_refresh_pack_status` (which calls `db.flush()`) now runs inside the `try` with `db.commit()`, so a unique-index clash raised at flush time becomes 409 `already_attested`.
- N1 (only `kind == 'question'` is attestable) is already on main (`tender.py` attest guard, `test_tender_t312.py:612`), as the brief says.

## Evidence

- `pytest -q tests/test_tender_t313.py tests/test_tender_t312.py` on a detached worktree at `3a14c3f9`: **112 passed, 0 failed**.
- Mutation check: I ran the new test file against main's `tender.py`. **10 of the new tests fail** there: all 4 C1 cases, the 3 mark-padding cases, `test_mark_does_not_count_but_base_letters_do`, the route-level C1 test (main stored `"Payroll export\x85Nov 2026"` with a 201), and the S5 409 test. So the tests check the new behaviour, not just the code being there.

## Correctness

### Rollback path and the pack lock: sound
- `_lock_pack` takes `SELECT ... FOR UPDATE` on the pack inside the request transaction. `db.rollback()` in the `except` ends that transaction, which releases the row lock and expunges the pending `ClaimAttestation`. The in-memory `pack.status` change is expired with it. Nothing is half-committed, and the `get_db` dependency closes the session afterwards.
- The test proves this end to end: after the forced 409 there is no attestation row, and a second attest on the same claim in the same test DB returns 201.
- Note: because the pack row lock is held across the count check and the insert, and `req.pack_id == pack_id` is enforced, two attests of the same claim are already serialised. The `IntegrityError` branch is defence in depth and should not happen in practice. That's fine, and it is cheap.

### C1 controls
- Correct. One harmless detail: Python's `str.strip()` and `isspace()` treat U+0085 (NEL) and U+001C-U+001F as whitespace, so a NEL at the very start or end is stripped away before the check, and the stored value is clean. A NEL in the middle is refused. Either way, no C1 character reaches storage.

### Legitimate notes (accents, non-Latin scripts)
- **Latin accents:** fine. Precomposed (`Café`, `Relevé`, `März`) has no marks. Decomposed `Café` still counts its base letters. Vietnamese (`Nguyễn`, `Tiếng Việt lương`) is NFC-precomposed in normal input and unaffected.
- **Indic / Thai (small regression, see suggestion 1):** dependent vowel signs, virama, anusvara and Thai vowel or tone marks are `Mn` and no longer count. `Mc` signs still count. Measured (old visible -> new visible):
  - `บัญชีเงินเดือน` (Thai, "payroll account", 14 code points): 14 -> **10, now refused** (was accepted)
  - `ใบกำกับภาษี` (Thai, "tax invoice"): 11 -> 9 (refused before and after)
  - `वेतन निर्यात नवंबर 2026` (Hindi): 20 -> 17 (accepted)
  - `சம்பள ஏற்றுமதி` (Tamil): 13 -> 11, **now refused**
  - `เงินเดือน พ.ย. 2026` (Thai): 17 -> 15 (accepted)

  So short but real notes in Thai, Tamil and similar scripts can now fail where they passed before, and the effect differs by script (Devanagari `ा` is `Mc` and counts, `े` is `Mn` and doesn't). For this product (UK council tenders, English notes in nearly every case) the practical impact is low, the 422 message is clear, and a slightly longer note passes. Counting only base characters is also a defensible reading of "visible characters". I don't treat this as must-fix.

## Security

- The change closes the S6 gap (C1 controls could act as terminal escapes or line breaks in exports or logs, and mark padding could meet the minimum with 3 visible letters).
- Not covered and not in scope: `Co` (private use) and `Cn` (unassigned) code points are still accepted. They render as tofu or nothing. Low risk; see suggestion 3.
- Authorisation, tenant scoping and rate limiting on `attest_claim` are unchanged.

## Performance

No change. `attest_note` is O(n) over at most 500 characters.

## Critical issues

None.

## Suggestions (non-blocking)

1. **Scripts with Mn vowel signs** (`tender.py` `attest_note`, the `visible = ...` line): to defeat padding without penalising Indic and Thai, count a base character plus its marks as one unit and only ignore *stacked* marks (for example, count at most one mark per base, or count grapheme clusters with the `regex` module's `\X`). If you keep the current rule, add a test with a real Thai or Hindi note so the behaviour is pinned down deliberately, not by accident.
2. **Broad `except IntegrityError`** (`tender.py` `attest_claim`): every integrity error at flush or commit, such as a composite foreign key failing because a claim or draft was removed concurrently, is now reported as `already_attested`. That is wrong but harmless (409, not 500, and nothing is written). Consider checking `e.orig.diag.constraint_name == "uq_claim_attestations_active"` and re-raising otherwise, or logging the constraint name.
3. Consider refusing `Co` and `Cn` in the note as well (and `Cs`, though FastAPI's JSON decoding should not produce lone surrogates).
4. **Test quality:**
   - The case `"ab 12" + marks` was already refused on main (only 2 letters, below the 3-letter rule), so it doesn't test the mark change. Use `"abcd" + marks` or similar.
   - The S5 test monkeypatches `_refresh_pack_status` to raise `IntegrityError` directly, so the real flush inside it never runs. It proves the `try` scope and the clean rollback, which is what S5 is about. A more faithful version would let the real flush hit the index, for example by inserting a live row via a second session after patching out the pre-check count. Optional.
   - The mismatch between the comment `uq_claim_attestation_live` in the test and the real index name `uq_claim_attestations_active` is cosmetic.
5. The docstring is accurate. The 422 message still says "12 to 500 characters", while the 500 limit counts code points (marks included). This is consistent with the DB `String(500)`, so no change is needed.

## Verdict

The change is correct, small and well tested (the new tests fail on main and pass on the branch). The rollback leaves the session and the pack lock in a clean state. The only behavioural cost is a minor tightening for short notes in scripts whose vowel signs are `Mn`. That is acceptable for this product and logged above as suggestion 1.

Verdict: PASS
