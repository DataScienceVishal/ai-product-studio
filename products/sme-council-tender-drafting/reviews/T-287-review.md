# T-287 review: claimcheck negating table cells (S27) and glued name before code (S26)

Branch `p/sme-council-tender-drafting/T-287` @ e2d90b9c vs `main`. Reviewer: reviewer agent, 2026-12-01.

**Verdict: CHANGES** (3 blocking, 6 non-blocking)

## Summary

Both target fail-opens are closed: "We hold Cyber Essentials [E-1]" citing `Not held | No` now flags, and "Brindle, / (…) / 's QMS-07"
now flags. Self-negating claims pass, the code lookback is capped (the branch is about 2x faster than `main` on long Title-Case claims), and
the tests do fail without the fix. But both rules are wider than the bugs they fix. Run against honest tender wording, they flag
true claims that `main` accepted. A checker that marks honest sentences "unsupported" costs users' trust just as a fail-open does. Because
this checker is the product's core promise, I can't merge it as it stands.

## Test evidence

- `pytest -n auto -p no:cacheprovider tests/ -k claimcheck` (from app/backend): **2829 passed, 8 xfailed in 84 s**. The builder reported
  2813. The extra 16 are probably tests on main since the builder's run. No failures.
- New test file on the branch: 27 passed. Copied onto `main`: **16 failed** (it matches the builder's note), so the tests catch a revert.
- Mutation (one change at a time, new file only):
  - removing the self-negation skip, the cell-word agreement check, the `asserts` requirement on weak cells or `_DISCOURSE`: each one is killed by a test.
  - removing the YES-cell guard (`return False # the row also says yes`): **survives**.
  - removing the label-overlap `continue` (`# the claim is not about this row`): **survives**.
- Performance of `names_missing` (branch vs main):
  - 5 KB Title-Case claim with 60 codes: 59 ms vs 103 ms.
  - 20 KB: 0.77 s vs 1.5 s.
  - 80 KB: 11.5 s vs 24 s.
  - `negating_cell` stays under 25 ms even on a 77 KB row.
  - The new code is linear per code. Superlinear growth remains, but it already exists on `main` and the claim with one code shows it too (see S3).

## Probes (my own invented examples, called through `apply_rules`; main vs branch)

Newly flagged honest claims (all `supported` on main, `unsupported` on branch):

| # | Claim | Cited row |
|---|---|---|
| a | We are working towards ISO 14001 | `ISO 14001 \| In progress` |
| b | We have applied for Constructionline Gold | `Constructionline Gold \| Pending` |
| c | We have held ISO 9001 since 2019 | `\| Standard \| Since \| Expiry \|` / `ISO 9001 \| 2019 \| N/A` |
| d | We hold ISO 9001 | `ISO 9001 \| Certificate 12345 \| Exclusions \| None` |
| e | We have had zero RIDDOR reportable incidents in three years | `RIDDOR reportable incidents (3 years) \| None` |
| f | Our ISO 9001 surveillance audit closed with zero outstanding non-conformities | `ISO 9001 outstanding non-conformities \| None` |
| g | We have a clean enforcement record | `Enforcement notices \| None` |
| h | We have reported zero data breaches to the ICO | `Data breaches reported to ICO \| Nil` |
| i | We have been accident-free for 3 years | `Accidents (3 years) \| Nil` |
| j | Meanwhile, / Separately, / Quarterly, / Internally, / Recently, / Again, / Yes, / Today, QMS-07 ... | `The audit QMS-07 ...` |

Fail-opens that remain (not blocking, see S1):
- the cell values `Status: Not held` and `No (renewal due)`;
- `Brindle; QMS-07`, `Brindle: QMS-07` and `Brindle - QMS-07`;
- `QMS-07 (Brindle)`.

## Critical issues (blocking)

**B1. Weak cells (None / Nil / N/A / No) negate rows that are not about holding anything.** `app/backend/app/tender/claimcheck.py:921`, `:957`.
- **What happens:** `asserts` is true for any "have/has" or any certificate code in the claim. So:
  - a metric row answered "None" (incidents, non-conformities, enforcement notices, breaches, accidents) flags an honest "we have had zero X" or "clean record" claim (probes e–i);
  - an unrelated N/A or None column in a row for a certificate that is held (Expiry, Exclusions, Notes) flags "we hold ISO 9001" (probes c, d).

  These are some of the most common rows in SME tender evidence (SQ health and safety and compliance tables).
- **Why it matters:** honest drafts get marked unsupported in exactly the sections buyers score.
- **Fix:** a weak cell should negate only when all three hold:
  1. the label cell the claim shares is itself a credential (a `_CODE` match or a `_claimed_targets` name), not a metric;
  2. no other cell in the row gives positive evidence of holding it (a year, a date, a certificate number or ref code);
  3. the claim does not use "zero", "nil", "free", "-free", "clean" or "0". Add these to the self-negation test for this rule.

  Add probes c–i as tests that must stay `supported`.

**B2. The in-progress cells (Pending, In progress, Applied for) flag claims that say the same thing.** `claimcheck.py:920`, `:955`.
- **What happens:** "Working towards" and "applied for" are correct paraphrases of Pending and In progress, but they share no cell word, and the label overlap alone triggers the flag (probes a, b).
- **Fix:** an in-progress cell should negate only a claim that positively asserts holding it (`_POSITIVE`: holds, held, certified, accredited, achieved, awarded). Skip claims with forward-looking cues (towards, working, pursuing, applied, applying, expected, due, renewal, in progress). Keep expired, lapsed, revoked, suspended, withdrawn and "not X" as they are. Add probes a and b as tests.

**B3. Gluing by comma now turns any sentence-opening word into a "name".** `claimcheck.py:749-755`.
- **What happens:** the hand-written `_DISCOURSE` list covers 23 words. Eight more ordinary openers I tried (probe j) are all newly flagged "A name in the claim is not in the cited passages". The list can't be finished, and growing it is tuning by example.
- **Fix:** make the rule generic. Either:
  - (recommended) apply the comma glue only when the name has two or more words or ends in a company suffix. Leave a single-word name at sentence start followed only by a comma unflagged, and record "Brindle, QMS-07" as a known limit with an xfail test. The possessive and bracket forms carry the real S26 risk and stay as they are; or
  - also exclude any `-ly` word and any word in the general English stopword or adverb list the module already uses. Then add probe j as honest tests.

  Possessive and bracket glue have no such false positives in my probes and can stay unchanged.

## Suggestions (non-blocking)

- **S1.** Add xfail tests for the remaining fail-opens: cells such as `Status: Not held` and `No (renewal due)`, the separators `;` `:` and ` - `, and `QMS-07 (Brindle)` (a bracket after the code). The known limits are then on record.
- **S2.** Two branches survive mutation. Add a test for the YES-cell guard (for example a mixed row `X | Not held | Held` must stay `supported`, or whatever the intended result is). Add one for label overlap through `negating_cell` directly (the claim shares no label word yet has an assertion word).
- **S3.** `names_missing` is still superlinear on long Title-Case text, even with a single code. This is not caused by this branch; the branch halves the time. 20 KB takes 0.8 s and 80 KB takes 11.5 s. Find out whether `names_in` or `_CAP_AFTER` (unbounded lookahead) is the cause, and cap it the way `_CAP_WINDOW` caps the lookback. Log it as a T-257 C3 follow-up.
- **S4.** `test_code_scan_still_linear` uses a 5 s wall-clock bound, which can be flaky on a loaded CI runner and won't catch moderate regressions. A ratio test (time at 2n divided by time at n, below 3) is more reliable.
- **S5.** `_HOLD_WORD` mostly duplicates `_ASSERT_WORD` and `_POSITIVE`. Reuse or extend those, so that polarity has one vocabulary.
- **S6.** The rule order in `apply_rules` puts `negating_cell` before the figure and name checks. That's fine, but the reason string says "does not hold" even for metric rows. Once B1 is fixed this matters less. Otherwise use a neutral reason such as "The quoted table row answers no/none to what the claim asserts".

## Spec and safety

The change is deterministic and local, with no new I/O or endpoints, so it adds no security surface. No eval or probe data was read by the code. I found no signs of probe tuning beyond the risk in B3's hand-written word list.

---

## Re-review (8028ee0b)

**Verdict: CHANGES** (2 blocking; R2 is a one-minute fix)

### Evidence
- `pytest -n auto -p no:cacheprovider tests/ -k claimcheck`: **2851 passed, 11 xfailed in 81 s**. There are no failures, and the three new xfails are strict.
- I re-ran all of my first-round probes (scratchpad `probe.py`). Every B1, B2 and B3 honest probe (a to j) now returns `supported`, and every target fail-open still flags:
  - `Not held | No`, `Expired`, `CHAS | No`;
  - `Brindle (QMS-07)`, `Brindle's QMS-07`, `Brindle Ltd, QMS-07`.
- I wrote 45 fresh probes (`probe2.py`, invented). Results are below.

### Original items
- **B1:** fixed for lowercase metric labels, but still open for Title-Case labels (see R1).
- **B2:** fixed. "Working towards", "applied for", "underway" and "expected" all pass. "We hold / are certified" still flags against Pending and In progress.
- **B3:** fixed. The word list is gone, and none of the 8 one-word openers flags.
- **Single-word comma glue ("Brindle, QMS-07") as a known limit:** **acceptable**.
  - main behaves the same way, so it isn't a regression.
  - Possessive, bracket and multi-word/company comma glue cover the realistic cases.
  - The strict xfail records the limit.

### Blocking
**R1. B1 is still open for Title-Case table labels.** `claimcheck.py:956-957`, where `credential_row` accepts any `_NAMEISH` cell.
- **What happens:** tender evidence tables are usually Title Case, so a metric label such as "Scope Exclusions", "HSE Prohibition Notices", "Contract Terminations" or "Fire Risk Assessment Outstanding Actions" counts as a "credential". These honest claims still flag:
  - "We hold ISO 9001" citing `ISO 9001 | Scope Exclusions | None`;
  - "We have an unblemished record on HSE Prohibition Notices" citing `HSE Prohibition Notices | None`;
  - "We have satisfied every Contract Termination clause" citing `Contract Terminations | None`;
  - "We have a fully trained Fire Marshal team; Outstanding Actions are closed" citing `Fire Risk Assessment Outstanding Actions | None`;
  - "Our Data Protection Officer has logged every ICO Reportable Breach; there were none" citing `ICO Reportable Breaches | None`.
- **Fix:** a label counts as a credential only if it:
  - matches `_CODE` (the known-scheme list), or
  - contains a credential noun (accreditation, certification, certificate, membership, scheme, standard, licence, registration).

  Do not use `_NAMEISH` for this. A credential named in none of these ways becomes a fail-open, as it is on main. Add the five probes above as tests that must stay `supported`.

**R2. Unreachable leftover code.** `claimcheck.py:971-987`: the old body of `negating_cell` (including the old weak rule) still sits after `return False`. Delete it. It misleads anyone who reads the function.

### Non-blocking
- **N1. `_FORWARD` is too broad, so some claims fail open (none of these flagged on main either):**
  - "We hold Cyber Essentials, renewed annually" citing `Cyber Essentials | No`;
  - "...as part of our working practices" citing the same row;
  - "We have achieved ISO 14001, with renewal planned" citing `Pending`.

  Bare `renew\w*`, `working`, `due` and `plan\w*` cancel the flag wherever they appear in the segment. Limit the forward-looking cues to phrases about the credential itself, such as "working towards", "applied for", "pursuing", "expected", "aim(ing) to" and "plan(ning) to".
- **N2. A plain "have" isn't treated as a possession claim.** "We have ISO 14001" citing `ISO 14001 | Pending` passes, because `_POSITIVE` lacks have/has. Consider letting `have|has` plus a `_CODE` count as possession for progress cells.
- **N3. A digit in any label cancels the weak rule.** `Cyber Essentials | 2024 | No` is no longer a credential row, so "We hold Cyber Essentials" passes. Add a strict xfail to record it.
- **N4. Two-word Title-Case openers are read as names.** "Last Year, QMS-07" and "Following Review, QMS-07" flag, because two-word comma glue counts. This is rare in well-formed prose; record it in a test.
- **N5.** S3, S5 and S6 from the first round are still open (the builder deferred them). Track them on the board.

---

## Re-review (2dd3bb6b)

**Verdict: PASS**

### Evidence
- `pytest -n auto -p no:cacheprovider tests/ -k claimcheck`: **2856 passed, 11 xfailed in 76 s**. There are no failures.
- **R2:** fixed. The unreachable old body of `negating_cell` is gone.
- **R1:** fixed.
  - The weak-cell gate now uses `_CODE` or `_CRED_NOUN` instead of `_NAMEISH`. Both of my R1 examples now pass: `ISO 9001 | Scope Exclusions | None` and `HSE Prohibition Notices | None`.
  - I called `negating_cell` directly on the other three probes and it returns False for each. Through `apply_rules` they are flagged by the existing name check, because the one-line row lacks words like "Fire Marshal". That rule predates this branch and is out of scope here.
- **S27 not reopened.** These still flag:
  - "We hold Cyber Essentials" citing `Cyber Essentials | Not held | No`, and citing `Cyber Essentials | No`;
  - `CHAS | No`, `SafeContractor | No`, `ISO 9001 | No`, `Asbestos Licence | No`, `Waste Carrier Registration | N/A`, `Living Wage scheme | No`;
  - progress cells against "hold" or "certified" claims.
- **S26:** unchanged. The possessive, bracket and multi-word/company comma glue still flag, and none of the one-word openers flags.
- All of my first-round and second-round honest probes return `supported`, apart from the name-check cases noted above.

### Non-blocking (carry to the board)
- **N1 to N5 from the previous round still stand.** These are the `_FORWARD` breadth issue ("renewed annually"), "have" not counting as possession against a Pending cell, a digit label cancelling the weak rule, two-word Title-Case openers, and S3, S5 and S6.
- **N6. Credentials missing from `_CODE` or `_CRED_NOUN` fail open, the same as on main.** Examples are `Investors in People Gold | No` and `Public Liability Insurance | None`. Consider adding "insurance" and "cover" to the noun list.
- **N7. A broad noun can still pass the credential gate.** "Scheme" lets `Scheme Breaches | None` flag "We have a Scheme of Delegation in place". This is contrived and low-risk, but worth one honest test.
