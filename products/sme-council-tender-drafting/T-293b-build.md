# T-293b build note: fewer false blocks of honest drafts (claim-check gate)

Branch `p/sme-council-tender-drafting/T-293b`, from origin/main. Offline only, no model call. Nothing read or tuned on eval/probes/T-262p3 or T-293s;
examples are invented (shapes from NEXT-T-293.md). All six causes done. File: `app/backend/app/tender/claimcheck.py`; tests: `app/backend/tests/test_tender_claimcheck_t293b.py` (59).

1. Coverage rule runs the opinion test: an uncovered, uncited sentence that passes `_rule_opinion_sentence` (allowlist, no marker/cite, no figure, code, name, commitment word)
   becomes `opinion` (decided_by rule) instead of `unchecked`. Same conditions as listed opinions: draft needs a supported cited claim; listed + uncovered opinions together stay within max(1, 25%) of sentences.
2. Allowlist widened with 30 neutral words (take, pride, want, feel, valued, money, good, properly, simply, how, like, doing, job, ...). OPINION_NEVER untouched; third-party subjects
   (people, customers, clients, they) deliberately NOT added (T-291 testimonial tests still block). "always/all/every", digits, capitals, credential words keep it a claim.
3. Gap markers: `_gap_frame` ("The/Our/Your/This <lowercase noun phrase> is/are/will be [NEEDS FIRM INPUT: ...]", no digit, capital, credential, commitment, possession or insurance word) and
   `_future_commit` ("We will confirm/agree/share ... <neutral scheduling words only>") are dropped whether the model claims the whole sentence or nothing covers it. `_content_beside_marker` is untouched
   ("... and are insured [NEEDS FIRM INPUT: insurer]" still blocks). Both helpers are length-bounded (400/300 chars) to stay linear.
4. Partial counts in table rows: `_row_partials`. When another cell of the row gives a full count under a header that shares a word with the claim, a partial count is kept only if its own column header shares
   a claim word and is not a score/target/average column. Otherwise (no header, header width differs, no full count) the row is read whole, as before.
5. `_FY_END`: "financial/fiscal year to|ended|ending 31 March YYYY" maps to FY (YYYY-1)/YY in `_fy_canon`, `_blank_fy`, `_fys`, `_dates_ok` (bare "Year to 31 March 2026" is NOT mapped: an existing T-245 test needs it as a date).
   Wrong year (2025, 2027) and wrong figure still block; the H1/C1 wrong-year borrow logic is unchanged. `_target_sentence`: "Our objective/target/aim for 2026/27 is to <plain lowercase aspiration>" is no figure claim; a figure,
   achieved statement ("turnover in 2026/27 was"), name, credential, superlative or absolute keeps it blocking.
6. Compound cited sentence: when claims cover one clause, `_clause_backed` checks the other clause by rule against sentence/row units of the cited passages (two shared content words, figures, names, negation,
   added purpose). Backed: its range counts as covered; not backed (wrong amount, cover type absent): still "No claim covered part of this sentence".

## Tests
Full backend suite on the exact tree (`bash scripts/test-env.sh`; `cd app/backend && /usr/bin/python3 -m pytest -q -n 4 --junitxml=...`): 5503 tests, 0 failures, 0 errors, 17 skipped/xfailed (1 skip + 16 xfail) = 5486 passed.
Two earlier full runs found regressions that were fixed: testimonial subjects (T-291), flattened-table headers (T-242), bare "Year to 31 March" (T-245), quadratic regex on whitespace junk (T-273b).

## For the reviewer
- `_clause_backed` and `_row_partials` are the new looser paths: try invented clauses whose figure appears in another cover type's unit.
- `_future_commit` / `_target_sentence` / `_gap_frame` are allowlist-shaped; try to smuggle a fact through the neutral word lists.
- Not measured live: needs a new sealed set (see NEXT-T-293.md "Then").

## Review fixes (reviews/T-293b-review.md, head 6eb37471)
- H1 `_clause_backed`: the clause (cover filler removed) must be an in-order extract of ONE unit (`_extract_of`: every content word and number present, gaps <= 4 tokens, no figure in a gap or within 3 tokens either side that the clause lacks), `partial_count_missing(clause, unit)` empty, and no partial count of the unit left out of the clause.
- H2 `_row_partials`: relief only when a full count sits under a header about the claim AND the partial column is a score/target/average column sharing no word with the claim AND the claim has no such word itself; otherwise the row is read whole. Header lookup stops at the first non-table unit.
- H3 `_target_sentence`: positive allowlist (verbs grow/expand/improve/reduce/win/recruit/train/develop/increase/strengthen/deepen/build/support/invest plus neutral nouns). remain/keep/maintain/from-to stay claims.
- H4 `_gap_frame`: subject words allowlisted (role/slot nouns only; no number words, relative clauses, names). The bypass (frame, future commitment, target) no longer drops a `contradicted` model claim.
- M1 `_future_commit`: no "has/have been"; "agreed/confirmed" only after once/when/after.
- L1: `open` dropped from the allowlist. `money` kept (needed for "We want the money to do some good").
- Lost honest cases (fail closed): a frame whose subject has words outside the role list (e.g. "The fleet manager ...") now blocks; a target with other verbs ("to retain...") blocks; a compound-insurance clause that paraphrases the passage rather than extracting it blocks.
- Every review row is a blocking test (tests 59 -> 97). Full suite exact tree: 5541 tests, 0 failures, 17 skipped/xfailed.
- Left: L3 optional test for the "financial year to 31 March 2025 vs claim in 2025" tightening.

## Re-check 1 fixes
- R1-H1: `over under than per each only up least most no not never` are no longer dropped as stop words in `_extract_of` (`_QUALIFIERS`); they must be in the unit.
- R1-L1: a basis word of the clause (claim, occurrence, event, aggregate, annum) must be in the unit itself, so "per claim" is not "any one occurrence" (this also blocks an honest "per claim" clause against a "per claim" unit only if the unit lacks the word; it passes when the unit has it).
- R1-H2: `_row_partials` relief needs every claim word (minus row label, generic words other than time words) in the full-count column's header; otherwise the row is read whole.
- Tests +6 (97 -> 103 in test_tender_claimcheck_t293b.py). Full suite: 5547 tests, 0 failures, 17 skipped/xfailed.

## Re-check 2 fixes
- R2-H1: `_clause_backed` skips any unit that holds a word of `_RISK_WORDS` (negators incl. "n't", lapsed/expired/cancelled, previously/formerly/had/was/were, pending/applying/quote, require/must/should/may/will/would/if, intend/plan/target, subcontractor/supplier/bidder/tenderer/partner/third party) that the clause itself does not contain. The whole unit is checked, so gaps, edges and the rest of the sentence all count. Fail closed: an honest unit with such a word (e.g. "was") no longer backs an uncovered clause.
- R2-L1: `_row_partials` exempts only capitalised row-label words (names), not lowercase qualifiers like "punctual".
- Tests +26 (all 20 reviewer/own unit variants, 3 negated/third-party count variants, honest unit still exports, 2 row-label variants). Full suite exact tree: 5556 passed, 1 skipped, 16 xfailed, 0 failed, exit 0.

## Re-check 3 fixes
- R3-H1: the `_RISK_WORDS` denylist is now only a secondary check. `_clause_backed` requires `_unit_words_allowed` (allowlist: after cover filler is removed, every alphabetic word of the unit is a clause word or in `_UNIT_ALLOW` "we our the company hold holds have has is are ..."), and `_neighbour_qualifies` refuses when the unit before or after it in the passage holds a back-reference (this/it/policy/cards...), a risk word, or any word outside the allowlist, clause words and cover nouns. Fail closed: a firm-name subject or a risky-looking neighbour no longer backs an uncovered clause.
- Tests +35 (all 32 reviewer/own variants, 3 count variants). Full suite exact tree: 5591 passed, 1 skipped, 16 xfailed, 0 failed, exit 0.

## Re-check 4 fixes
- R4-H1: `_neighbour_qualifies` now runs over every other unit of the cited passage. R4-M1: units and neighbours must match `_PLAIN_CHARS` (letters, digits, space, £ % . , : ; ' ( ) / & | -), so symbols, `?` and non-Latin text are off-list. R4-L1: "limited/limit/capped/restricted" are risk words and "limited" left the allowlist.
- Tests +8. Full suite exact tree: 5599 passed, 1 skipped, 16 xfailed, 0 failed, exit 0. Honest "30 of 42 ... hold a CSCS card" stays fail-closed.

## Re-check 5 fixes
- R5-H1: `_dash_like` refuses any unit or neighbour sentence holding a punctuation-only token (`-`, `/`, `|`, en/em dash) or n/a, tbc, tbd; a sentence-final "." is fine. Tests +8. Full suite exact tree: 5607 passed, 1 skipped, 16 xfailed, 0 failed.

## Re-check 6 fixes
- R6-H1: `_clause_backed` refuses the rule path when any cited text matches `\|\s*\|` (`_EMPTY_CELL`): an empty table cell was dropped by `_ROW_SPLIT` before `_dash_like` ran. Fail closed; the row path (`| Eastvale | 93.1% | 100% |`) is separate and still exports.
- R6-L1: `_neighbour_qualifies` treats a wordless neighbour holding a figure the clause lacks (`£0.`, `0.`, `£0.00.`) as qualifying.
- Tests +13 (12 blocking: 9 empty-cell forms, 3 bare-figure; 1 honest table row still exports). All 12 blocking tests fail without the fix.
- Full suite exact final tree: 5620 passed, 1 skipped, 16 xfailed, 0 failed, exit 0 (one run showed the load-sensitive `test_code_scan_still_linear` timing test fail once; it passed on rerun).

## Re-check 7 fixes
- R7-H1: `_dash_like` (after dropping a sentence-final ".") now also refuses a unit that ends in punctuation (`_GLUED_NIL`: `PLC:-`, `PLC-`, `PLC:/`, `PLC:`, `PLC,`, `PLC;`), holds a tab, holds two delimiters in a row (`_DOUBLE_DELIM`: `,,`, `;;`, `:,`), or holds a punctuation-only run glued to a word or delimiter. Fail closed; covers unicode dashes, `|`, `&`, `=`, `*`, `~`, trailing label colon and label-then-line-end.
- R7-L1: `_neighbour_qualifies` splits fragments before `(`, `[`, quotes as well as `£`/digit, so `(0).`, `(£0).`, `'0'.` qualify; a bare figure glued to the front of a neighbour line (`£0 Employers' liability ...`) qualifies when the clause lacks that figure.
- Full suite exact tree: 5660 passed, 1 skipped, 16 xfailed, 0 failed.
- Tests +40 (all blocking rows fail without the fix; honest E-3 line and honest table row still export).
- Honest cost: a cover line ending in punctuation other than `.`, `)`, `%`, a quote, or a neighbour line starting with a figure the clause lacks, now blocks on the rule path.
