# T-273 review: claimcheck around-the-clock, label/value, trailing weak nouns

Branch `p/sme-council-tender-drafting/T-273` (code 268960fa, build note 56c8e963), diff against origin/main. Reviewer: reviewer agent.

**Verdict: CHANGES**

## Summary
The three changes do what the build note says. The tests pass, and no honest case I probed fails that did not already fail on main,
apart from the documented weak-noun tail trade-off. Two things block the merge:
1. The new `24/7` alternative brings in quadratic backtracking on input users can edit.
2. The label/value fix only knows the review's own values (none/nil). The same separator trick still gets "Fees: fixed" and
   "Price: capped" past the checker.

Both fixes are one line each. EVAL.md rules are respected: the work is offline, uses invented examples only, does not read the spent
sets T-242/T-242b/T-245/T-247, and makes no model calls.

## Evidence
- `pytest tests/test_tender_claimcheck_t273.py tests/test_tender_claimcheck_t271b.py`: **1505 passed, 6 xfailed** (99 s).
- `pytest -k claimcheck tests`: **2152 passed, 8 xfailed, 0 failed** (184 s). The scratchpad venv was used. I did not re-run the full
  backend (Postgres) suite. The builder reports 4100/1/8/0 there, and the diff only touches `claimcheck.py`.
- Main vs branch probes: main's `claimcheck.py` was copied into a scratch tree, and the same scripts ran on both trees.

## Critical issues

### C1. Quadratic backtracking in `_VL_CORE` (claimcheck.py:1307)
`24[\s‐‑-]*[/-][\s‐‑-]*7` has three adjacent quantified classes that all accept `-`. On a `24` followed by a
long hyphen run that does not end in `7`, the engine tries every split, which is O(n^2). `_CLAUSE_TOK` keeps a word like
`24-----...x` as one token, so the joined segment text that reaches `_VL_STRONG` / `_VL_STRONG_IN` contains the whole run. Users can
edit drafts through `PUT /requirements/{req_id}/draft` (routes/tender.py:538, `DraftIn.text` max 30,000 chars), and the claimcheck
worker then re-checks them. Measured with `apply_rules` on one draft:

| draft (one sentence with a supported claim) | main | branch |
|---|---|---|
| `<claimed> [E-1] - 24` + 7,500 hyphens + `x.` | 0.00 s | 0.25 s |
| same, 15,000 hyphens | 0.01 s | 1.31 s |
| same, 29,000 hyphens | 0.01 s | **3.62 s** |
| `24` + 29,000 hyphens + `x\n<claimed>` | 0.01 s | 2.63 s |

A single regex call on `24` + `" -"*32000` takes 5.4 s. The cost is per draft, and a pack check walks every draft, so one tenant can
tie up a shared worker for minutes per check. This is new in this diff: main was linear. Severity is medium (only reachable from your
own tenant's drafts, and bounded by the 30k cap), but the fix is trivial.
**Fix:** make the side classes disjoint from the separator: `24\s*[/‐‑-]\s*7`. That still matches `24/7`, `24-7`,
`24 / 7`, `24‑7` and `24 - 7`, and takes 0.0007 s on 30,000 hyphens or spaces. Add a regression test that runs
`apply_rules` on `"<claimed> [E-1] - 24" + "-"*29000 + "x."` and asserts it finishes in under about 0.5 s (or asserts that
`_VL_STRONG.search` on that string does).

### C2. The label/value value list is fitted to the examples (claimcheck.py:1317)
`_LV_VALUE` accepts only `none|nil|nought|no change|no <uplift/increase/rise/fee/charge/cost>`. Main already treats
`(rates|prices|fees|charges|costs|surcharges) (fixed|frozen|held|locked|capped|unchanged|guaranteed|protected|stable|static)` as a
strong commitment when label and value sit next to each other (line 1310-1311). A separator between them defeats that in exactly the
way T-273 set out to close, and the branch still lets these through (blocking=False on both trees):

`Price: fixed`, `Prices: capped`, `Fees: unchanged`, `Charges: locked`, `Costs: held`, `Pricing: protected`, `Fees\nfixed`, and
`Uplift: fixed / held / capped / unchanged`. That is 104 of 120 label x value x separator probes. `Rates: ...` blocks only because
`rates` is a weak noun in `_HEAD_VERBLESS`.

A bare state word after a commercial label is the same commitment as "Fees: nil".
**Fix:** let `_LV_VALUE` reuse the same state-word list as `_VL_CORE`, ideally from one shared constant so the two cannot drift
apart: `fixed|frozen|held|locked|capped|unchanged|guaranteed|protected|stable|static|none|nil|nought|no ...`. Also add `uplifts?`
to the `_VL_CORE` adjacency label list. Add these cells to `test_label_value_split_by_separator_blocks`.

## Suggestions (not blocking)
1. **Pipeline-level negative tests.** The only negatives are the plain cited sentence and a helper-level
   `_label_value("conflicts of interest", ...)`. Add `apply_rules` cases that must stay non-blocking. I checked these and they pass
   on the branch: `Conflicts of interest: none\n<claimed>`, `Subcontracting: none\n<claimed>`,
   `Increases in headcount: none\n<claimed>`, `<claimed> [E-1]: see Appendix B.` Also add a case where one supported claim covers
   `Fees: nil` itself (the `covered` skip at line 1402 has no test).
2. **Bracket and semicolon tails are still open.** These from T-271b suggestion 2 still pass on the branch: `[E-1] (service credits).`,
   `[E-1]; service credits.`, `[E-1] (weekend rates).`, `[E-1] (fees: none).`, `[E-1] (uplift: none).` The fix only reaches the
   `:` / ` - ` / newline tail. In-bracket label/value fails because `prev_words` holds only outside-bracket words. Either close these
   or list them in the build note as known gaps.
3. **"year-round" family.** `[E-1] year-round.` and `[E-1] day and night.` pass on both trees. Consider adding `year[\s-]+round` (on its
   own, without "all") next to the around-the-clock family. This is a generic sibling, not a fitted example.
4. **Dates.** `Start date: 24-7-2026` is now reported as an uncovered "24-7-2026" clause (main reported it as an uncovered fact).
   It blocks either way, but the reason text is now misleading. Consider `(?![/‐‑-]\d)` after the `7`. `24/7/2026`
   behaved the same way on main.
5. **Precedence comment.** T-271b suggestion 3 (the `_VL_CORE ... |\b + _VL_NUM` precedence) still has no comment. The new
   alternatives depend on that precedence (they match without a time unit), so add the comment now.
6. **Fail-closed trade-off, accepted.** `[E-1]: emergency procedures`, `[E-1]: weekends.`, `Rates: none` and `Cost centre: none` now
   block (or already did on main). This is consistent with the documented finding-1 trade-off and with the 6 xfails kept in t271b. I
   accept it for this task.

## What is good
- The around-the-clock / all-year-round variants (hyphen, unicode hyphen, space, case) are now consistent across `_COMMIT_CLAUSE`,
  `_HEAD_COMMIT` and `_VL_CORE`. Every inline and heading probe for them blocks on the branch and passed on main.
- `_LV_LABEL` is anchored to the end of the previous segment, and `_LV_VALUE` must match the whole segment. That keeps
  "Conflicts of interest: none" and "Previous fees\nNone of our staff ..." handled as on main.
- `prev_words` is not reset by empty segments, so `Fees\n\n---\n\nnil` is caught.
- The build note includes honest fail-on-main evidence (253/576) and a superset grid with 0 newly passing probes.
