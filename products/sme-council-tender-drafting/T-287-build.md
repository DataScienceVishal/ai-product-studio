# T-287 build note

Two fail-open fixes in `app/backend/app/tender/claimcheck.py`, generic rules only (nothing tuned on eval/probes).

- S27 `negating_cell()`: a positive claim citing a table row with a negating cell is unsupported. Strong cells (`not <word>`, expired,
  lapsed, withdrawn, suspended, revoked, pending, in progress, applied for) flag when the claim shares a content word with the row
  label; a claim that uses the cell's own word ("renewal is pending") is left alone. Weak bare cells (no, none, nil, n/a, not applicable)
  flag only a claim that asserts holding (assertion word or certificate code/name). Claims with their own negation never flag, so
  "We had no incidents" against "Incidents | No" passes. Rows that also say yes are left to other checks.
- S26 `_CAP_BEFORE`: a possessive 's, an opening bracket or a comma before a code counts as adjacent. The lookback is capped at 200
  characters (linear scan kept). Sentence-opening discourse words ("Furthermore, QMS-07") are not read as names.

Tests: `tests/test_tender_claimcheck_t287.py` (27; 16 fail on main). `tests/*claimcheck*`: 2813 passed, 8 xfailed.
Full backend suite (`pytest -n auto`): 4795 passed, 1 skipped, 8 xfailed.

## Review round 1 (B1-B3)
- B1: weak cells (no, none, nil, n/a) now negate only in a bare credential row (every other cell is a code or multi-word name, none
  with a digit) and never against a claim saying zero/nil/free/clean or forward-looking.
- B2: pending / in progress / applied for are a separate group: they flag only a claim of current possession (certified, hold, ...)
  without forward cues (towards, working, applied, due, renewal ...).
- B3: the `_DISCOURSE` list is removed. Comma glue counts only for a name of two or more words or ending in a company word
  ("Brindle Ltd, QMS-07"); "Brindle, QMS-07" is an xfail known limit. 's and bracket glue unchanged.
- Tests: 49 passed + 3 strict xfails (known limits, S1); YES-guard and label-overlap mutants killed (S2); linearity is now a ratio test on `_blank_present_codes` (S4).
- Counts: claimcheck subset 2835 passed, 11 xfailed; full suite 4817 passed, 1 skipped, 11 xfailed.

## Re-review (R1, R2)
- R1: a weak-cell label counts as a credential only if it matches `_CODE` or a credential noun (`_CRED_NOUN`: certificate, accreditation,
  registration, licence, membership, scheme, standard, Cyber Essentials, Constructionline, SafeContractor). Title-Case metric labels no longer do.
- R2: removed the unreachable old body of `negating_cell`.
- Counts: claimcheck subset 2840 passed, 11 xfailed; full suite 4822 passed, 1 skipped, 11 xfailed.
