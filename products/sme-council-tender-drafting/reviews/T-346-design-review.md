# T-346 design review (DESIGN-T-346.md, branch `p/sme-council-tender-drafting/T-346`)

Reviewer: opus, 2026-12-05. Scope: design only. `git diff main...HEAD` adds DESIGN-T-346.md plus the sealed `eval/probes/T-346/` set, which I did not open. No app code changed, so I ran no tests (nothing to run). Inputs read: DESIGN-T-346.md, reviews/T-304-review.md (re-checks 1 to 5), reviews/T-304-r1-attack.py (the rows), and claimcheck.py (`_figures_supported`, `_trend_bound`, `_t_pair_backs`, `_trend_unbacked`, `_fold_text`, `live_passages`, the call at line 4467).

## Summary

The design changes direction in the right way. Every token has to be explained by a grammar, so text the grammar does not know produces no facts, and a trend is backed only when every field of the parsed facts matches the claim exactly. That closes the deny-list problem behind all four leaked rounds. The integration point is correct and minimal: one extra `and not trendparse.backs(...)` in `_trend_unbacked`, after the `by N%` early return, with every later rule still running. The tokenizer and the block walk are linear. Most leak classes in section 5 do map to a rule that stops them.

Four gaps remain. Each one is a path from block to export, or a recovery that would silently fail. They are cheap to close in the design now, before anything is built.

## Critical issues (required changes)

1. **Production passages are cut at 1,700 chars, so P2's "whole passage" check can pass on a truncated passage.** `live_passages` (claimcheck.py:4745) returns `" ".join(t.split())[:limits.passage_chars]`, and `APP_PASSAGE_CHARS = 1700` (draft.py:37). Take a long table whose cut falls on a row boundary. The "Pro forma figures..." or "2024 is a forecast" trailer is dropped, and the clean prefix then parses. That is r4-23/24/35 again, and it happens only in production. **Fix:** a passage with `len(p) >= 1700` (or the active `passage_chars`, passed in) gives None. Add a test with a valid table, a qualifier trailer, and the passage cut right after the table.

2. **Production flattens newlines, so r3x-16 is stopped only on the test path.** The attack scripts pass raw multi-line text. Production passes `" ".join(t.split())`. Once flattened, `...| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |` becomes one valid 2-row table, and "Vehicles fell to 32 in 2024" exports. Section 5's "P3, P2" mapping for r3x-16 is therefore wrong for production. **Fix:** (a) the gate runs every attack row twice, raw and flattened (`" ".join(q.split())`), and a flip in either form fails the slice. (b) The design states the policy for a flattened table with more than one body row. Either only one body row is accepted, or a Studio Lead decision logs r3x-16-flat as an accepted residual risk. Pick one, write it in section 10, and test it.

3. **`backs()` must bind to the exact trend word it is asked about, and must refuse when folding changed the text.** The loop index `wst`/`nm` and `yft` come from `_trend_bound(fs)`, where `fs` is the *folded* span (claimcheck.py:3435). `backs` parses the *raw* span, so the offsets and figure text can disagree. Also, a label word that is itself a trend word ("Reduced fares rose to 82") makes `_trend_bound` emit a second, down-direction entry. A `backs` that ignores `d` would then return True for that entry. **Fix:** `backs` returns False unless all of the following hold:
   - `_fold_text(_norm_odd(strip_marks(span))) == _norm_odd(strip_marks(span))` (same for each passage, or P1 must already reject every character that folding would change);
   - the M1 VERB starts at `wst`;
   - its direction and ratio equal `(d, k)`;
   - the M1 FIG token equals `yft` and sits at `nm`.

4. **Bind the whole cited pool, not one passage.** M2 says "for one passage P in the pool whose parse is not None", so the other cited passages are never read. Two leaks follow:
   - E-1 "All figures in the table below are forecasts." plus E-2 (a clean table), both cited: E-2 alone backs the trend.
   - Two cited passages that give different 2023 turnover figures: one of them backs the trend.

   This breaks the design's own rule that the whole cited text must be explained. **Fix:**
   - every passage in `pool` must parse (none may be None);
   - M2 and M3 uniqueness is checked over the facts of all passages (any second value for the same metric and period gives no recovery);
   - the quote must lie in the passage that supplies Y (`quote_in(quote, P)`), so the evidence the user sees is the evidence that was parsed.

   Add the two cases above as blocking rows.

5. **Tokenizer: make P1 true as written.** `\d` and `\s` are Unicode in Python `re`. I checked: `re.fullmatch(r'\d+','２０３０')` matches and `Decimal('２０３０') == 2030`. So fullwidth and other-script digits become `FIG`, not `OTHER`, contrary to P1 and to the r4-14 row in section 5. It fails closed today only by accident. Also, `£?\d+(?:[.,]\d+)*` accepts `2,97`, `1,2,3` and `2.41.5`. Removing the commas turns `£2,97m` into 297m. **Fix:**
   - compile with `re.ASCII` (or use `[0-9]` and `[ \t\n]`);
   - use a strict number grammar, `\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?`, followed by the scale and `%`;
   - any other digit run, or a Decimal conversion error, gives None.

6. **M1 clause boundaries must be tokens, not characters.** "from the sentence start to the next `,` `;` `.`" splits `£2.97m` at its `.` and `5,200` at its `,`. Read literally, it loses t01, t13, t14 and r3h-04, which are the honest rows slice A promises. It also contradicts the `[In YEAR ,]` prefix. **Fix:**
   - define clauses on the P1 token stream, using `COMMA`, `SEMI` and `STOP` tokens that are not inside a `FIG`;
   - consume the optional `In YEAR ,` prefix first;
   - outside the trend clause, the whole span after `strip_marks` must hold no `FIG` or `YEAR` token, not just "the claim sentence".

7. **M4 with no claim year: "latest" must include `unknown` facts.** Take a `| 2024 | 2025 | 2026 |` table. If "latest" means latest *actual*, "Staff rose to 82" binds to 2025 while a later 2026 column exists. **Fix:** with no claim year, Y's period must be the maximum period of *any* fact of that metric in the pool, whatever its qualifier. Otherwise there is no recovery.

## Suggestions (not blocking)

- Defer P8 (captions) to slice B. No slice A honest row needs it (t01, t13, t14 and r3h-02..04 have no caption), and leaving it out removes grammar surface and tests from the 40-minute run.
- Parse each pool passage once per `_trend_unbacked` call (local cache), not once per trend word.
- P5 and fiscal years: UK "FY2026" can end in March 2027. Consider `period + 1 < now_year` for `FY` years, the same as for the undated comparative.
- Name `now_year` as an explicit argument in the unit tests (pinned to 2025, 2026 and 2030), as planned. Add r4-30 as a pinned-date test, not a dependence on the wall clock.
- Gate hygiene: the sealed set is committed on this branch. Have the reviewer run `eval/probes/T-346/` and the main-vs-branch diff, not the builder, so "must not read it" can be enforced.
- Section 10: add as an accepted residual a plain year-column table, with no wording at all, that was a forecast when it was written but whose years have since passed. P5 reads it as actual. Nothing in the text can show otherwise.

## Answers to the brief

- **Fail-closed?** Yes by construction, once changes 1 to 5 are made. Without them, there are four block-to-export paths: truncation, flattened r3x-16, folded/raw mismatch with an unbound trend word, and single-passage binding.
- **Leak-class mapping:** correct for re-checks 1 to 5 except r3x-16, which holds only in multi-line form (change 2), and r4-14, which is stopped by an accident rather than by P1 (change 5).
- **Linear time:** yes. There is one `finditer` over disjoint alternatives, a single walk, and the matcher is bounded by 200 facts times `_T_CAP`. The proposed 1k-vs-5k ratio tests are the right evidence.
- **Integration:** correct and minimal. It needs the new `pool` argument at the one `_trend_unbacked` call (it covers both `figures_supported` callers, lines 3943 and 4467) plus the binding checks in change 3.
- **Slice A size:** buildable in about 40 minutes if P8 is deferred and the block-row tests are generated from the existing attack rows. The double-form gate run plus the full suite (about 8 minutes at `-n 4`) should be the reviewer's work.
- **Honest recoveries:** t01, t13, t14, r3h-02..04, p10 and r2-18 trace correctly through the grammar *only after* change 6. As written, M1 breaks on the `.` in `£2.97m` and the `,` in `5,200`.

## Verdict: CHANGES

Top issue: production truncates passages to 1,700 chars and flattens newlines, so P2's "every line must parse" can pass on a passage whose qualifier was cut off or merged (changes 1 and 2). The test harness sees neither effect.
