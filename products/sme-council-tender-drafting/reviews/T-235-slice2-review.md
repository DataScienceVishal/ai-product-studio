# Review: T-235 slice 2 (claim-checker rule fixes)

Branch `p/sme-council-tender-drafting/T-235-s2`, head `aded234`, against `origin/main`. Reviewer run, 2026-11-29.

## Verdict: CHANGES

One correctness bug in the new polarity rule: a true positive claim about a held code is blocked as "the organisation does not
hold" when the same clause of the passage also lists a *different* code as not held. This is the overbroad-negation failure the
brief asked about. The fix is small (below). Everything else is sound.

## What was checked, with evidence

- **Frozen files:** `git diff --stat origin/main...HEAD` touches only EVAL.md, NEXT.md, claimcheck.py, the two test files,
  reviews/T-235-slice2-replay.md and state/DECISIONS.md. Nothing under `eval/results/**`, `eval/ledger.jsonl` or `eval/budget.json`.
- **EVAL.md:** one dated line appended (T-235 slice 2, "applies to the next freeze; L3 results stand"). No existing L3 line or
  result is edited.
- **Replay, re-run offline by the reviewer** (`eval.replay_checker.e4/e2` with `RESULTS = eval/results/L3`, no model call):
  E4 old 40/40, 8/130; new A and B 40/40, **10/130 = 0.0769** (bar 0.15). E2 flags 43 recorded / 45 new, 505 claims, 22 clean
  drafts. Matches reviews/T-235-slice2-replay.md (its "44 before" is the slice 1 replay, as it says). Working tree clean afterwards.
- **Former xfail probes (8):** NEG S02, S11, S19, S26, S36; S25 figure elsewhere; 3c wrong figure no claim covers; "British
  Security Services". Each keeps the original span, passage, quote and `assert blocked(out)`; only the xfail marker, test name and
  docstring changed. No assertion was weakened.
- **t230 quote edit:** the old quote ("the Quality, Health and Safety Manager audits each contract quar") is from a different
  sentence than the claim ("Supervisors ... 20-point sheet"); it passed before only because 20 was anywhere in the passage, which
  is exactly escape route (a) this slice closes. The replacement still tests a mid-word truncated quote and now holds the claim's
  own row. Legitimate; it does not hide a regression. (Consider adding a sibling test asserting the OLD quote is now `unsupported`,
  so the behaviour change is pinned rather than only removed.)
- **Full suite:** see the hand-off line at the bottom.

## Critical issue

### C1. `_negates` colon shortcut ignores other targets and positive words (claimcheck.py, `_negates`, the `endswith(":")` branch; and the no-comma branch)

```python
if m.start() >= b and seg[b:m.start()].rstrip().endswith(":"):
    return True
if "," not in between and not _POSITIVE.search(between):
    return True
```

The colon branch fires whenever the text right before the cue ends with a colon, even when another code and a positive word sit
between the target and that colon. The no-comma branch fires when another code sits between. Reviewer probes, all real
positive claims with a correct quote, all returned `unsupported` with reason "A cited passage says the organisation does not hold
what the claim asserts":

| Claim | Cited passage |
|---|---|
| We hold ISO 9001 | `ISO 9001: held \| ISO 14001: not held` |
| We hold ISO 9001 certification | `## Held - ISO 9001 certified \| ISO 14001: not held` |
| We hold ISO 9001 certification | `Certificates: ISO 9001 (held) and ISO 14001: not held` |
| We hold ISO 9001 | `We hold ISO 9001 and ISO 14001 is not held` |
| We hold ISO 9001 | `We hold ISO 9001 although ISO 14001 not held` |

Why it matters: the docstring promises "no comma and no positive word between", and the test
`test_negation_positive_code_with_other_code_negated_in_same_line_passes` only covers the comma form. A single-pipe "held | not
held" line and "X and Y is not held" are ordinary certificate-summary phrasing; a demo user would see a true accreditation called
false, with a reason that says the firm does not hold it. The L3 replay did not hit it only because the library passages happen
to use separate bullets.

Fix: in both branches, reject when `between` holds another target (`_CODE.search(between)` for a different code, or a `|`), and
apply the `_POSITIVE` check to the colon branch too. The S26/S36 list line ("Investors in People, Disability Confident Leader
and any ISO 22301 certificate: not held") still negates under that rule if the "other code" test is limited to the no-colon
branch and the colon branch only requires no `|` and no positive word. Add the five rows above as regression tests (expect not
blocked), and keep the NEG probes green.

## Suggestions (not blocking)

1. **NAME_FORMING bare service phrases.** `names_missing("The Grounds Maintenance contract", ev)` returns `["Grounds
   Maintenance"]` when the evidence lacks the phrase; same for "Cleaning Services", "Facilities Maintenance", "UK Security",
   "Security Services". In a grounds or cleaning tender the capitalised service line is common. Evidence usually holds the words in
   lower case (matching is case-insensitive), so risk is moderate; the replay shows +0 E4 and the one E2 flag is elsewhere. Worth
   a test showing `"our Grounds Maintenance team"` against evidence containing "grounds maintenance" passes, and a note in the
   known-limits list.
2. **`_SENT_SPLIT` in `quote_scope`** splits after "etc." / "e.g." / "No." before a capital, so a figure after "etc. Act 1974"
   sits in a different unit from the quote. Reuse the `_ETC_END`/`_ETC_TITLE` guard used in `sentence_spans`.
3. **Polarity reason vs order.** `negated_by_evidence` runs on the joined evidence of all cited passages; a negation in passage
   B blocks a claim fully supported by passage A that names the same code. Probably the right safe default; state it in the
   docstring.
4. **F15 two-row false flag** (the whole false-flag rise) is documented as a residual; keep it on the board.
5. Regexes reviewed for backtracking: `_NEG_CUE` quantifiers are bounded (`{0,3}`), `_NAMEISH` and `_SEG_SPLIT` are linear. No
   ReDoS concern.

## Test results

Full backend suite on `aded234`: fresh Postgres 16 cluster, python3.13 venv from requirements-dev.txt, Azure env unset,
`cd app/backend && pytest -q -o addopts=""`. Result: **1816 passed, 1 skipped, 0 failed, 0 xfail** (405 s). Matches the builder. Claim-checker files alone (t230 + t232): 73 passed.

## Re-review: C1 fix (head 1d23fb2, delta since aded234)

**Verdict: PASS.**

What changed: in `_negates`, a cue is skipped when `between` holds a `|` or a positive word (both branches). The no-colon branch
also needs no other code between the target and a following cue. A cue *before* the target still covers a whole list. There
are 6 new regression tests in test_tender_claimcheck_t232.py.

- **C1 cases:** all 5 rows of the C1 table now return `negated_by_evidence == False`.
- **More adversarial cases from the reviewer, all correct:** "ISO 9001 held; ISO 14001 not held", "ISO 9001 certified. Not
  held: ISO 14001, ISO 45001", "Not held: ISO 14001, ISO 45001. ISO 9001: held", "We are not certified to ISO 14001 but/and we
  hold ISO 9001", and "Cyber Essentials: held. Cyber Essentials Plus: not held." are all not negated. Genuine negations are still
  caught: "ISO 9001 and ISO 14001: not held", "We do not hold ISO 14001 or ISO 9001", "Not held: ISO 9001, ISO 14001",
  "ISO 9001 certified, ISO 14001 not certified" (14001 claim), and "We do not hold ISO 27001 or Cyber Essentials Plus".
- **Residual, not blocking:** "ISO 9001 (since 2019) and ISO 14001: not held" still negates a 9001 claim. A colon list with no
  positive word between is read as one negated list. The wording is ambiguous, and the failure is safe (a false flag, not an
  escape). Record it as a known limit.
- **Negation probes:** S02, S11, S19, S26 and S36 still pass, with no new false negatives (`-k negat`: 15 passed).
- **Replay (reviewer re-run, offline):** L3E4 A6a 40/40, false flags 10/130 = 0.0769; L3E2 45 flags. Unchanged from aded234.
- **Suggestion 2** (etc. guard in `quote_scope`) can wait. It is not blocking: the worst it does is narrow the figure scope and
  cause a false flag, never an escape.
- **Full suite on 1d23fb2:** fresh Postgres 16, python3.13, Azure env unset: **1822 passed, 1 skipped, 0 failed, 0 xfail**.
