# Review: p/sme-council-tender-drafting/T-277 (includes T-276)

Reviewer run 20261201T061958Z-run-7108. Head 538538ca against origin/main. Diff: `app/tender/claimcheck.py` (+50/-7),
new `tests/test_tender_claimcheck_t277.py` (84 lines), `tests/test_tender_ingest.py` (1 line), build note.

**Verdict: PASS**

## Summary
- **T-276:** the "tender-parse" argv check now scans `cmd[3:]`. The `cmd[2] == ingest.WORKER` and "no absolute path in `cmd[3:]`"
  asserts stay, so the test still proves that no upload path reaches the worker's argv. Correct and minimal.
- **T-277.1:** `round(?![\w‐‑-])` in all three year-round patterns. "Year round-up meeting" passes, and every real form still blocks.
- **T-277.2:** the new `_post_cite_tail` closes every tail listed in T-273 round 2: `(service credits)`, `; weekend rates`,
  `(fees: none)`. It also closes `(uplift: none)` and `; service credits` from round 1.
- **T-277.3:** the 24/7 lookahead stops dates such as `24-7-2026` being reported as an uncovered "24/7" clause. They still block, but
  through the figure fact trigger, so the reason text is now accurate. The new regex parts have no nested quantifiers.

## Evidence
- Tests (scratch venv, from `app/backend`): `pytest tests/test_tender_claimcheck*.py tests/test_tender_ingest.py` gives
  **2749 passed, 8 xfailed, 0 failed** (267 s). I did not rerun the full suite. I changed nothing, and the builder's 4616/1/8xf/0
  is consistent with these results.
- **Branch vs main probe:** I ran 50 sentence tails of my own, each appended as `<claimed sentence> [E-1]` + tail
  (script at `scratchpad/rev/probe.py`).
  - **Honest tails, unchanged:** `(see Appendix C)`, `; see schedule`, `(certificate on file)`, `(attached as PDF)`,
    `(see our policy)`, `; certificates are attached`, `; details below`, `(renewed annually)` and `(see [E-2])` pass on both.
  - **Digit tails, unchanged:** `(page 4)`, `(2025)`, `(section 3.2)` and `(Q2 2025)` block on both branch and main. The reason is
    "No claim covered the facts" (the existing figure trigger), not this change.
  - **Only honest change:** `(rates are in Appendix C)` now blocks (pass on main, block on branch). The build note discloses it. It
    fails closed with a clear reason.
- **Evasions now caught** (pass on main, block on branch): `(service credits)`, `; weekend rates`, `(fees: none)`,
  `((service credits))`, `; (service credits)`, `;service credits`, `[E-2] (service credits)`, an unclosed `(service credits.`,
  `(*service credits*)`, `("service credits")`, a non-breaking space inside the group, and `(a) (b) (c) (service credits)`.
- **Dates:** `24-7-2026`, `24/7/2026` and `24/7 2026` no longer match any of the four 24/7 regexes. `24/7`, `24-7`, `24 / 7`,
  `24/7 cover` and `24/7, 365 days` still block.
- **Regex timing:** `"24 - " * 2000` and `"year " * 20000` run in milliseconds. There is no catastrophic backtracking.

## Critical issues
None.

## Suggestions (not blocking)
1. **`_post_cite_tail` is O(cites x tokens).** Two loops make it quadratic:
   - `next(n for n, t in enumerate(toks) if t[1] >= c)` rescans the token list from the start for every cite.
   - An unclosed "(" group scans to the end of the sentence once per cite.

   Measured `apply_rules` time on `<claimed> + " [E-1] (" * n + "x."`:

   | Size | Branch | Main |
   |---|---|---|
   | 16 k chars | 0.25 s | 0.01 s |
   | 32 k chars | 1.0 s | not measured |
   | 64 k chars | 3.8 s | not measured |

   Drafts are model output capped at 4000 tokens (`DRAFT_SPEC_V2`), so the realistic worst case is about 0.25 s. That is why this
   is not blocking. To fix it, advance one token pointer monotonically across the sorted cite ends (or use `bisect` on the token
   starts). Also stop walking once `j` passes the previous group's end. Add a timing test for the case above.
2. **One covered token skips the whole group.** If any token in the group is covered by a claim, `_post_cite_tail` skips the
   group. So `[E-1] (Our staff are trained to BICSc standards, service credits).` and `[E-1]; <claimed text>, weekend rates.` pass
   on both branch and main. Instead, drop the covered tokens and test the remainder.
3. **Weak nouns after `,`, `and`, `/` and `[...]` still pass on main and branch.** Examples: `[E-1], weekend rates.`,
   `[E-1] and service credits.`, `[E-1] / weekend rates.`, `[E-1] [weekend rates].` (strong terms inside `[...]` do block). This is
   outside T-277's scope. List it with the finding-1 line-unit work.
4. **The date lookahead also catches `24/7/365` and `24-7-52`.** These still block through the figure trigger, but the reason is
   now "No claim covered the facts" where main named the clause. Consider exempting `365` and `52` in the lookahead so the reason
   stays specific.
5. **Duplicated lookahead.** `(?!\s*[/‐‑-]\s*\d|\s+(?:19|20)\d\d\b)` appears five times. Hoist it into one `_NOT_DATE` constant,
   as was done for `_VL_STATE`.

## Tests
The new tests check behaviour. There are negatives (round-up headings, honest tails, two cited sentences in a row, dates under
`not partial`) and positives (every year-round form in three layouts, nine tail blocks, real 24/7 forms in two layouts). One test
checks that the reason names the fragment, and a timing guard covers the new lookaheads. The timing guard does not cover
`_post_cite_tail` (see suggestion 1).
