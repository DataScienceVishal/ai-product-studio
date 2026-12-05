# DESIGN T-346: trend backing as a structured parse

Status: design only (architect, 2026-12-05). Nothing is built yet. Inputs: reviews/T-304-review.md (re-checks 1 to 5, recommendation at re-check 4 "To pass"),
T-304-build.md, NEXT-T-304.md, reviews/T-304-r1-attack.py, T-347-build.md, reviews/T-347-r2-build.md, reviews/T-347-review.md, reviews/T-303-review.md,
and `app/backend/app/tender/claimcheck.py` (`_figures_supported`, `_trend_unbacked`, `_t_pair_backs`, `_year_cell_conflict`, `live_passages`).

## 1. Why the regex approach lost four times

In every T-304 round, the honest recoveries were an allow-list for one region (the sentence, or the table rows) and a deny-list for everything else
(qualifier words, token windows, the next line). Each fix closed the reviewer's examples, then fresh variants got through: 10/27, 11/16, 18/26, 26/37.
This design turns that around. **The whole cited passage must be explained by a small grammar, token by token. Any token the grammar cannot place means
the parse fails, so no facts are produced and the current block stands.** The design has no list of bad words. "Forecast", "modelled", "aspirational"
and "pro forma" are not listed anywhere. They fail because they are not in the grammar. A trend is backed only by exact equality between parsed facts
and the claim. There is no stemming, no subset matching and no synonym map (the T-303 lesson: `_syn_expand` turned Staff/Agency workers into a free pass).

## 2. Components

```
claim span ──► ClaimTrend parser ─┐
                                  ├─► matcher ──► True: this trend word is backed (the only new export path)
cited passage(s) ─► tokenizer ─► passage parser ─► list[Fact] | None (None = no confident parse)
```

New module `app/backend/app/tender/trendparse.py`: pure functions, no I/O, no imports from claimcheck. It is called from one place (section 7).

```python
@dataclass(frozen=True)
class Fact:
    metric: tuple[str, ...]   # lower-case label words, last word plural-folded ("missed","bin") ; never stemmed beyond a trailing "s"
    value: Decimal            # scale applied: £2.41m -> 2410000
    unit: str                 # "£" | "%" | "n"
    period: int               # year; FY2024 -> 2024; comparative current figure -> prior year + 1
    dated: bool               # False for the undated current figure of "Y (2023: X)"
    qualifier: str            # "actual" | "unknown"  (actual is assigned positively, section 3 P5; never by absence of a word)
    shape: str                # "table_cell" | "comparative" | "prose_clause"
    group: tuple              # (block no, row no) for a table row, (sentence no,) for prose: X and Y must share it
```

## 3. Passage parser rules (each one fails closed)

**P0. Input and caps.** The parser reads each cited passage in full, as the checker receives it. In production that is `live_passages`: whitespace collapsed and at
most 1,700 chars, so tables arrive flattened (`| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m |`). The tests also feed multi-line text, so
both forms are handled. The parser reads the **raw** text after `_norm_odd` (NBSP to space). It never uses `_fold_text`, which by its own docstring may
"never export what the raw reading blocks". Hard caps: more than 5,000 chars, 1,000 tokens or 200 facts gives None.

**P1. Tokenizer (one left-to-right pass).** It produces closed token classes: `WS` `\s+`, `WORD` `[A-Za-z]+`, `FIG` `£?\d+(?:[.,]\d+)*(?:bn|m|k)?%?`,
`PIPE` `|`, `DASHES` `-+`, `LP` `(`, `RP` `)`, `COLON`, `COMMA`, `SEMI`, `STOP` `.`, and `OTHER` (any single other character). A `FIG` that is exactly `(19|20)\d\d`
with no £ or % is re-typed `YEAR`; `FY` + `YEAR` becomes one `YEAR`. Any `OTHER` token in the passage (`*`, `†`, `>`, `2026E`'s `E` stays a WORD glued to the year, so
it is caught by P3/P6, fullwidth or Cyrillic letters, zero-width marks, `/` in "2023/24") gives None.
Example: `| Turnover* | £2.41m |` contains `OTHER(*)`, so there is no parse.

**P2. Whole-passage coverage.** The token stream is split into blocks: table blocks (runs of rows), sentences (ended by `STOP` + `WS`/end, `SEMI`, or a newline), and lines.
Every block must be consumed by exactly one enabled grammar: T (table), B (comparative), C (prose), CAP (caption), SRC (source line) or ST (status
sentence). If any block is left unconsumed, the passage gives None. Example: `T4 + "\nPro forma figures for the enlarged group."` has a trailer that matches no
grammar, so there are no facts.

**P3. Table header (slice A).** A table block must start with a header row of the form `corner | YEAR | YEAR [| YEAR ...]`.
- The corner cell must be empty or one of the words `Metric`, `Measure`, `Indicator`, `Item` or `KPI`.
- Every other header cell must be exactly one `YEAR`. The years must be distinct and strictly ascending or strictly descending.
- An optional `|---|` row of `DASHES` may follow the header.

Example: `| Draft | 2023 | 2024 |` fails (bad corner word). `| Metric | 2023 | 2024 forecast |` fails (the cell is not exactly a year).

**P4. Table body.** Every later row in the block must be `label | FIG | FIG ...`.
- The label is 1 to 5 `WORD` tokens and nothing else: no digits, brackets or dash.
- Each value cell is exactly one `FIG`.
- The row width must equal the header width. A flattened row is chunked at the header width, with one empty boundary cell (the `| |` join).
- A table must not repeat a label.
- Any row that breaks one of these rules rejects the whole table and, by P2, the passage. This includes a second header such as `| Ward | Jan | Feb |`, a headerless second table after a blank line, and `| | Actual | Forecast |`.

Example: `| Turnover | £2.41m | £2.97m | £3.41m |` under a 3-cell header fails on width.

**P5. Period and qualifier.** A fact's qualifier is `actual` only when its period has ended: `period < now_year` (where `now_year` is `_now_year()`, which tests can patch).
For the undated current figure of a comparative, the rule is `prior + 1 < now_year`. Otherwise the qualifier is `unknown`, and the matcher never binds an
`unknown` fact. The current year is excluded because it may be a part year (r4-30). Example on 2026-12-05: `| Metric | 2023 | 2028 |` makes the 2028 cells `unknown`.

**P6. Comparative sentence (slice B).** The whole sentence must be one of these shapes:
- `LABEL [was|were|:] FIG ( YEAR : FIG ) .`
- `LABEL [in YEAR] (was|were) FIG ( YEAR : FIG ) .`
- `LABEL (was|were) FIG in YEAR ( YEAR : FIG ) .`

`LABEL` is 1 to 5 `WORD` tokens. Nothing may come before the label or after the `)` except the sentence end. This yields Y (the first `FIG`) and X (the
bracketed `FIG`, dated with the bracket year). The X year must be lower than Y's year. When Y is undated, its period is X year + 1.
Example: `Turnover in 2022 was £2.97m (2023: £2.41m).` fails because 2022 < 2023 is false.

**P7. Prose clauses (slice C).** The whole sentence must be one of these shapes. `COP` = was|were|stood at|totalled. `is`/`are` are left out on purpose ("is to be").
- C1 `LABEL COP FIG in YEAR (and|,) FIG in YEAR .`
- C2 `LABEL : FIG in YEAR , FIG in YEAR .`
- C3 `LABEL : YEAR FIG , YEAR FIG .`
- C4 `LABEL COP FIG in YEAR .` and `In YEAR LABEL COP FIG .` (single fact)
- C5 `LABEL : FIG ( YEAR ) .` (single fact)
- C6 `We (employed|had|operated|collected|recorded|completed) FIG LABEL in YEAR and FIG in YEAR .`

Both figures of a pair must be dated. An undated Y is accepted only in P6. The figures in one sentence must share one unit.
Example: `Turnover was £2.41m in 2023 and £2.97m.` fails because Y is undated.

**P8. Caption and source lines.** These are fact-free lines made only of words from a closed positive set: key, financial, summary, performance, results, figures,
headline, audited, accounts, annual, report, statutory, table. They may end with `:`. A source line is `Source :` followed by the same words.
Example: `Key financial figures` passes. `Projected figures`, `Budget 2024`, `Source: board pack.` and `2027 plan` all fail.

**P9. Status sentence.** `LABEL (was|were|remained) (stable|unchanged|steady|flat) .` produces no fact. The matcher uses its label to veto (M7).
Example: `Profit was stable.` passes.

## 4. Claim parser and matcher

**M1. Claim grammar.** The claim is read raw after `strip_marks` and `_norm_odd`. The trend clause, from the sentence start to the next `,` `;` `.` or the end, must be exactly
`[In YEAR ,] [the|our] LABEL VERB [to] FIG [in YEAR]`. VERB comes from `_T_UP | _T_DOWN | _T_RATIO`. Bare up/down, "went up", "by N%" and "from X" are not
recovered. Every other clause of the claim sentence must contain no digit. Example: `Turnover rose 40% to £2.97m` has an extra figure, so it is not recovered.

The matcher returns True only when M2 to M7 all hold, for one passage P in the pool whose parse is not None:

| Rule | Condition |
|---|---|
| M2 | Exactly one `actual` fact Y in P has `metric == claim LABEL` and `value == claim FIG`, with the same unit. |
| M3 | X is the `actual` fact with the same metric, unit and `group` as Y and the latest period before Y. There must be exactly one such fact, and none of that metric with the same period. |
| M4 | If the claim has a year: it equals Y's period and Y is `dated`. If the claim has no year: Y is the latest fact of that metric in P. |
| M5 | Direction: up needs X < Y and down needs X > Y. Ratio words need `abs(r - k) <= 0.12k`, the same tolerance as `_t_pair_backs` (p06 stays EDGE). |
| M6 | Label equality is exact on the word tuple. The only folding is a trailing "s" on the last word. No stems, no generic-word dropping, no synonyms. |
| M7 | No P9 status sentence in P names the claim LABEL. |

## 5. Which rule stops each leak class the reviewer found

| Re-check | Leak class (rows) | Stopped by |
|---|---|---|
| 1 | Forecast/projected/target figure paired as current (f04, f05, f06) | P6/P7 shape fails on `forecast`, `(projected)`, `as a target`; P5 (2026 is not before now) |
| 1 | Undated Y followed by words (f01, m02, m06) | P7: an undated Y is allowed only in P6; `is budgeted`, `in grant income` and `was turnover` match no shape |
| 1 | Table row not tied to the metric; stale header; shifted row (t08, t10, t11, t12) | M2/M6 exact label; P4: a non-figure row rejects the table, P3: a table must start with a year header; P4 width |
| 2 | Lexicon misses `est.`, anticipated, proposed (r2-01..03); forecast in row label (r2-14, r2-15) | P6/P7 shape (no word list); P4 label has no brackets; M6 `Turnover forecast` != `Turnover`; P5 2027 |
| 2 | Undated Y then comma (r2-06, r2-07) | P7 (undated Y only in P6) |
| 2 | Label match on a generic word (r2-10, r2-11) | M6 whole-tuple equality, then M5 direction (Total turnover fell) |
| 2 | Second table Q1/Q2 or Unit 1/2 header inherits years (r2-12, r2-13) | P4 (non-figure row rejects), P2 |
| 3 | Non-actual words outside the list (r3x-03..07, r3x-26) | P6/P7 shape; P5 |
| 3 | Qualifier outside the token window (r3x-01) | P7: the sentence must end after the second `in YEAR`, so window size plays no part |
| 3 | Future year with no qualifier (r3x-02, r3x-18) | P5 |
| 3 | Undated Y with a qualifier in the next sentence or aside (r3x-08..10) | P7 (Y undated); P2 (the next sentence is not ST/CAP); `(` aside matches no shape |
| 3 | Prose pair of another metric (r3x-11) | M6 `Costs` != `Turnover` |
| 3 | Stem collision (r3x-14, r3x-15) | M6 (no stems) |
| 3 | Stale header across a blank line (r3x-16) | P3 (a table must start with a year header), P2 |
| 3 | Table footnote (r3x-17) | P1 `OTHER(*)` |
| 3 | Claim broader than label (r3x-20) | M6 |
| 4 | Function-word escapes `is to be`, `has to be`, `for 2030`, `from 2028`, `by 2030`, fullwidth year (r4-01..03, 05, 14, 15) | P6 exact shape (`is` is not COP, no prefix or suffix allowed); P5; P1 OTHER for fullwidth |
| 4 | Y dated before X (r4-04) | P6 X year < Y year |
| 4 | Qualifier in the next sentence or a footnote (r4-06..08) | P2 (no ST/CAP match); `(a)` after `)` breaks P6 |
| 4 | Heading line before (r4-09, r4-10, r4-17) | P8 positive set; P1 `OTHER(>)` and `OTHER(*)` |
| 4 | Claim `Average`/`per site`/X's year (r4-11..13) | M6; M4 (claim year must equal a dated Y) |
| 4 | Table caption/heading (r4-20, r4-38) | P8; P1 `*` |
| 4 | Corner cell Modelled/Draft (r4-21, r4-22) | P3 corner allow-set |
| 4 | Trailer at any distance, or with no qualifier word (r4-23..25, r4-35) | P2 (every line in the passage must parse, not just the next one) |
| 4 | Generic word dropped / claim year is the earlier column (r4-26, r4-28) | M6; M4 |
| 4 | `_T_PAIR` cubic backtracking | P1 (section 6) |
| 5 / T-347 | m04, f03, r3x-24, Repairs reported/completed, `should reach` | M2/M3 label equality; f03 and `should` match no P7 shape |

## 6. Linear time

- The tokenizer makes one `re.finditer` pass with a single compiled alternation. Every alternative is either a single character-class run (`\s+`, `[A-Za-z]+`, `-+`)
  or `\d+` followed by repeats that each must start with a distinct delimiter (`[.,]`). No two neighbouring quantifiers can match the same character, so the
  T-304 `_T_PAIR` and T-303 `_pound_cell_hits` shape (`\s*...\s*`) cannot appear. `OTHER` is a single `.`.
- The parser walks the token list once, with a small state machine per block and no regex. The matcher costs O(facts x trend words), with at most 200 facts and the
  existing `_T_CAP` of 12.
- **Input bound:** a passage over 5,000 chars gives None before tokenizing. Tests run through `apply_rules`, each under 0.5 s and with linear ratio checks at 1k
  versus 5k: `"Turnover £2.97m (2023:" + " " * 5000`, `"|" * 5000`, `"| " * 2500`, `"(2023: " * 700`, a 5,000-letter word,
  and `"£2.41m in 2023 and " * 250`. The existing `apply_rules_guarded` 10 s fail-closed guard stays as the backstop.

## 7. Where it plugs in, and what stays untouched

The single call site is `claimcheck._trend_unbacked`, inside the loop over claim trend words:

```python
# today:   if not _t_pair_backs(d, k, yft, qc, mw or None): return True
# T-346:   if not _t_pair_backs(d, k, yft, qc, mw or None) and not trendparse.backs(span, pool, d, k, yft, wst, _now_year()): return True
```

- `_trend_unbacked` gets a new `pool: list[str] | None = None` argument, and `_figures_supported` passes its existing `pool` at its one call. With `None`
  nothing changes.
- The `by N%` early `return True` sits before this line and stays first.
- The quote's-own-wording `continue` and `_t_pair_backs` are unchanged.
- `trendparse.backs` gets the raw span, not the folded `fs`.
- A per-slice switch `_T346_SLICES = frozenset({...})` turns grammars on. A grammar for a slice that is off leaves its blocks unconsumed, so P2 gives None.

The recovery only stops `_trend_unbacked` from returning True. Every other rule in `_figures_supported`, and the T-257/T-302 checks in `figures_supported`, still
run afterwards, so an export still needs `figures_in`, `_counts_ok` and the rest to pass.

**Untouched:** `_trend_bound`, `_t_pair_backs`, `_t_future`, `_t_metric_bound`, `_t_quote_future`, `_year_cell_conflict`, `_year_row_conflict`,
`_fy_row_conflict`, `_prior_cmp_conflict`, `_dates_ok`, `_quote_cells`, `figures_in`, `_counts_ok`, `apply_rules`, `apply_rules_guarded`, `blocking`. No
schema, API or UI change. The only test edits: rows a slice recovers move out of `LOST_R4` / `test_r4_lost_recoveries_block` in
`tests/test_tender_claimcheck_t304.py` into a new `tests/test_tender_claimcheck_t346.py` as expected exports. That is an intended contract change, and the
reviewer must confirm it row by row.

## 8. How the five honest rows recover (quoted from reviews/T-304-r1-attack.py)

| Row | Claim, quote | Parse | Bindings |
|---|---|---|---|
| t01 (A) | "Turnover rose to £2.97m in 2024", `\| Metric \| 2023 \| 2024 \| \| Turnover \| £2.41m \| £2.97m \|` | P3: corner Metric, years 2023 and 2024 ascending; P4: flattened row, width 3. Facts (turnover, 2410000, £, 2023), (turnover, 2970000, £, 2024), both actual | M2 Y=2024 cell; M3 X=2023 cell, same row; M4 claim 2024 = Y period, dated; M5 up |
| t13 (A) | "Missed bins fell to 80 in 2024", `\| Metric \| 2023 \| 2024 \|\n\|---\|---\|---\|\n\| Missed bins \| 120 \| 80 \|` | P3 plus DASHES row; P4 label (missed, bin) | Y 80 (2024), X 120 (2023), down |
| t14 (A) | "Staff rose to 82", `\| \| FY2023 \| FY2024 \| \| Staff \| 70 \| 82 \|` | Empty corner; FY+YEAR tokens, periods 2023 and 2024 | No claim year, so Y must be the latest staff fact (82, 2024); X 70; up |
| p10 (B) | "Turnover rose to £2.97m", "Turnover £2.97m (2023: £2.41m)." | P6 shape 1 with no copula. Y undated, period 2024 (2023+1 < 2026, actual); X 2023 | M4 no claim year, Y latest; M5 up |
| r2-18 (B) | "Turnover rose to £2.97m", "Turnover was £2.97m (2023: £2.41m). Profit was stable." | Sentence 1 P6 shape 1 with "was"; sentence 2 P9 status, label (profit) | As p10. M7: the status label profit != turnover |

Twins that must still block: t02 (fell, but the cells rise), t03 (2024|2023 descending, so £2.41m is the later figure and the claim "rose to £2.41m" fails M5), p11, p12,
r4-16, r4-34 and r4-36 (ratio).

## 9. Slice plan (each slice ships alone, on its own branch `p/sme-council-tender-drafting/T-346{A,B,C}`)

**Measurement rule for every slice:** 0 invented rows go from block to export against **current main**, on the NEW blind attack set in `eval/probes/T-346/`
(written separately, and the builder must not read it before the run), plus `reviews/T-304-r1-attack.py` (145), `reviews/T-293e-attack.py` (187),
`reviews/T-347-variants.py`, `reviews/T-347-r1-fresh.py` and `reviews/T-303-attack.py`. The run diffs the JSON output of main against the branch. Also report:
- honest rows recovered and honest rows still blocked, by name;
- the linear-time tests in section 6;
- the full suite green on the exact head (run `-rA` once so the totals are visible).

A single invented flip fails the slice. The fix is to tighten the grammar; it is never a deny word.

**Slice A: year-column tables (P0 to P5, P8, M1 to M7).** It is the most common tender layout and has the best structure.
- Tests that export: t01, t13, t14, r3h-02 "Planning applications", r3h-03 "Projects delivered", r3h-04 "Scheduled collections" (the labels are exact and nothing is
  deny-listed), and a descending-year table with the right direction.
- Tests that block: t02 to t12, r2-10 to r2-16, r3-04, r3-05, r3-09 to r3-13, r3x-14 to r3x-22, r4-20 to r4-38, plus a table followed by any prose line, a table
  with a duplicated label, and the slice B and C shapes (their grammars are off, so P2 gives None).
- Unit tests: every P3/P4 reject, both the flattened and the multi-line form, and `_now_year` pinned to 2025, 2026 and 2030.

**Slice B: `Y (YYYY: X)` comparatives (adds P6, P9).**
- Tests that export: p10, r2-18, r3h-06 only if `Targets met.` is later added to P9 (not in v1, so it blocks), and `Turnover was £2.97m in 2024 (2023: £2.41m).`
- Tests that block: p11, p12, r4-01 to r4-19, and the T-304 round-5 linear test (5,000 spaces after `(2023:`).

**Slice C: prose pairs (adds P7).**
- Tests that export: p01, `Missed collections were 0.9% in 2023 and 0.4% in 2024.`, `Complaints: 24 in 2023, 12 in 2024.`, `Recycling rates: 2023 58%, 2024 64%.`,
  and r2-17 (C6).
- Tests that block: p02 to p05, p07, p09, m01 to m06, f01 to f06, r2-01 to r2-09, r3-01 to r3-03, r3-06 to r3-08, r3-14, r3x-01 to r3x-13, r3x-23 to r3x-26, the
  T-347 variants, and `Missed bins were 1.2% in 2024 and complaints were 4.1% in 2023.`

## 10. Accepted costs (they stay blocked, the same as main today)

- r2-19, where the claim label is broader than the table label.
- r3h-01, r3h-05, r3h-07 and r3h-08, where extra prose does not parse.
- r3h-06 `Targets met.`
- The current-year column (r4-30).
- `2023/24` slash years.
- Corner cells such as `£m`.
- Bare "up/down" claims.
- Any passage with a heading outside the P8 set.

The writer can still cite the figures without a trend verb. Reconsider widening P8/P9 only with blind-set evidence, never by adding deny words.
