# DESIGN T-346: trend backing as a structured parse

Status: design only (architect, 2026-12-05). This is revision 2, after reviews/T-346-design-review.md returned CHANGES; section 11 maps each item to its fix.
Nothing is built yet. Inputs: reviews/T-304-review.md (re-checks 1 to 5, recommendation at re-check 4 "To pass"), T-304-build.md, NEXT-T-304.md,
reviews/T-304-r1-attack.py, T-347-build.md, reviews/T-347-r2-build.md, reviews/T-347-review.md, reviews/T-303-review.md, and
`app/backend/app/tender/claimcheck.py` (`_figures_supported`, `_trend_unbacked`, `_t_pair_backs`, `_year_cell_conflict`, `live_passages`).

## 1. Why the regex approach lost four times

In every T-304 round, the honest recoveries were an allow-list for one region (the sentence, or the table rows) and a deny-list for everything else
(qualifier words, token windows, the next line). Each fix closed the reviewer's examples, then fresh variants got through: 10/27, 11/16, 18/26, 26/37.
This design turns that around. **Every cited passage must be explained by a small grammar, token by token. Any token the grammar cannot place means the
parse fails, so no facts are produced and the current block stands.** The design has no list of bad words. "Forecast", "modelled", "aspirational" and
"pro forma" are not listed anywhere. They fail because they are not in the grammar. A trend is backed only by exact equality between parsed facts and the
claim. There is no stemming, no subset matching and no synonym map (the T-303 lesson: `_syn_expand` turned Staff/Agency workers into a free pass).

## 2. Components

```
claim span ──► claim parser (tokens) ─┐
                                      ├─► matcher ──► True: this trend word is backed (the only new export path)
ALL cited passages ─► tokenizer ─► passage parser ─► list[Fact] per passage | None (any None => no recovery)
```

New module `app/backend/app/tender/trendparse.py`: pure functions, no I/O, no imports from claimcheck. It is called from one place (section 7).

```python
@dataclass(frozen=True)
class Fact:
    metric: tuple[str, ...]   # lower-case label words, last word plural-folded ("missed","bin"); never stemmed beyond a trailing "s"
    value: Decimal            # scale applied: £2.41m -> 2410000
    unit: str                 # "£" | "%" | "n"
    period: int               # year; FY2024 -> 2024; comparative current figure -> prior year + 1
    dated: bool               # False for the undated current figure of "Y (2023: X)"
    qualifier: str            # "actual" | "unknown"  (actual is assigned positively, P5; never by absence of a word)
    shape: str                # "table_cell" | "comparative" | "prose_clause"
    group: tuple              # (passage no, block no, row no) for a table row, (passage no, sentence no) for prose: X and Y must share it
```

## 3. Passage parser rules (each one fails closed)

**P0. Input, cut and caps.** The parser reads every cited passage in full, exactly as the checker receives it.
- In production that is `live_passages`: `" ".join(t.split())[:limits.passage_chars]`, with `APP_PASSAGE_CHARS = 1700` (draft.py:37). The whitespace is collapsed
  (no newlines) and the text may be **cut**.
- **A passage with `len(p) >= PASSAGE_CUT` gives None.** The length check runs on the passage **exactly as received, before `_norm_odd`** or any other normalisation, so `£3.41 m` → `£3.41m` cannot shrink a cut passage under the limit (N2). The cut test includes a `£x m` gap. `PASSAGE_CUT` is imported from `draft.APP_PASSAGE_CHARS`. A cut can drop a qualifier trailer and leave a clean
  prefix that still parses (r4-23/24/35 in production only).
- A guard test asserts `Limits().passage_chars == APP_PASSAGE_CHARS`, and that no code builds `Limits(passage_chars=...)` with a smaller value. If a smaller per-call
  limit is ever added, it must be passed into `backs()`. That guard test fails first.
- The parser reads the **raw** text after `_norm_odd` (NBSP to space). It never uses `_fold_text`, which by its own docstring may "never export what the raw
  reading blocks".
- Hard caps: more than 1,000 tokens or 200 facts gives None.

**P1. Tokenizer (one left-to-right pass, compiled with `re.ASCII`).** It produces closed token classes:
- `WS` `[ \t\n]+`, `WORD` `[A-Za-z]+`, `PIPE`, `DASHES` `-+`, `LP`, `RP`, `COLON`, `COMMA`, `SEMI`, `STOP`, and `OTHER` (any single other character).
- `FIG` uses a strict number grammar: `£?(?:[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)(?:bn|m|k)?%?`, with the condition that no digit, `,` or `.`
  followed by a digit comes right after it.
- **Any other digit run gives None.** That covers `2,97`, `1,2,3`, `2.41.5` and digits glued to a letter, such as `2026E`. Before tokenizing, any non-ASCII digit or
  letter anywhere in the passage gives None (`２０３０`, Cyrillic `о`).
- A `Decimal` conversion error also gives None.
- A `FIG` that is exactly `(19|20)[0-9][0-9]` with no £, scale or % is re-typed `YEAR`. `FY` immediately followed by a `YEAR` (with or without a space) becomes one
  `FY_YEAR` token.
- Any `OTHER` token gives None. That includes `*`, `†`, `>`, `/` (so "2023/24" fails) and zero-width marks.

Examples: `| Turnover* | £2.41m |` contains `OTHER(*)`, so there is no parse. `£2,97m` is a bad digit run, so there is no parse (not 297m).

**P2. Whole-passage coverage.** The token stream is split into blocks, using only P1 tokens (a `.` or `,` inside a `FIG` never splits anything).
- The blocks are: table blocks, sentences (ended by `STOP` + `WS`/end, `SEMI`, or a newline) and lines.
- Every block must be consumed by exactly one enabled grammar: T (table), B (comparative), C (prose), ST (status sentence), or CAP/SRC (caption and source lines,
  which arrive in slice B).
- If any block is left unconsumed, the passage gives None.

Example: `T4 + "\nPro forma figures for the enlarged group."` has a trailer that matches no grammar, so there are no facts.

**P3. Table header (slice A).** A table block must start with a header row of the form `corner | YEAR | YEAR [| YEAR ...]`.
- The corner cell must be empty or one of the words `Metric`, `Measure`, `Indicator`, `Item` or `KPI`.
- Every other header cell must be exactly one `YEAR`, or exactly one `FY_YEAR`. The header must not mix the two.
- The years must be distinct and strictly ascending or strictly descending.
- An optional `|---|` row of `DASHES` may follow the header.

Example: `| Draft | 2023 | 2024 |` fails (bad corner word). `| Metric | 2023 | 2024 forecast |` fails (the cell is not exactly a year).

**P4. Table body.** Every later row must be `label | FIG | FIG ...`.
- The label is 1 to 5 `WORD` tokens and nothing else: no digits, brackets or dash.
- Each value cell is exactly one `FIG`.
- The row width must equal the header width. A table must not repeat a label.
- Any row that breaks one of these rules rejects the whole table and, by P2, the passage. This includes a second header such as `| Ward | Jan | Feb |`, a row of
  text cells, and `| | Actual | Forecast |`.
- In the multi-line form, a blank line or a non-pipe line ends the table. A following pipe row then has to start a new table with its own year header, so the raw
  r3x-16 fails.
- **Flattened-table policy (decided): a table whose rows are joined on one line by `| |` (always the case in production) may have only ONE body row.** A
  flattened table with two or more body rows gives None. Once r3x-16 (`| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Vehicles | 40 | 32 |`) is flattened, nothing in
  the text separates its second "table" from a genuine second row, so the parse refuses both. Rows separated by real newlines may be many.

Example: `| Turnover | £2.41m | £2.97m | £3.41m |` under a 3-cell header fails on width. Flattened `| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Staff | 70 | 82 |`
gives None (2 body rows).

**P5. Period and qualifier.** A fact's qualifier is `actual` only when its period has certainly ended. `now_year` is an explicit argument (production passes
`_now_year()`).
- A calendar `YEAR`: `period < now_year`. The current year is excluded because it may be a part year (r4-30).
- An `FY_YEAR`, and the undated current figure of a comparative: `period + 1 < now_year`. A UK FY2025 can end in March 2026.
- Anything else is `unknown`, and the matcher never binds an `unknown` fact as X or Y.

Examples (`now_year` 2026): `| Metric | 2023 | 2028 |` makes the 2028 cells `unknown`. `FY2025` is `unknown` and `FY2024` is `actual`.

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

**P8. Caption and source lines (slice B).** These are fact-free lines made only of words from a closed positive set: key, financial, summary, performance, results,
figures, headline, audited, accounts, annual, report, statutory, table. They may end with `:`. A source line is `Source :` followed by the same words.
In slice A, any caption line leaves a block unconsumed, so it gives None.
Example: `Key financial figures` passes (slice B on). `Projected figures`, `Budget 2024`, `Source: board pack.` and `2027 plan` all fail.

**P9. Status sentence (slice B).** `LABEL (was|were|remained) (stable|unchanged|steady|flat) .` produces no fact. The matcher uses its label to veto (M7).
Example: `Profit was stable.` passes.

## 4. Claim parser and matcher

`backs(span, pool, quote, d, k, yft, nm, wst, now_year)` returns False at the first failed check.

**M0. Binding to the caller's trend word (no folded/raw drift).**
- Let `raw = _norm_odd(strip_marks(span))`. If `_fold_text(raw) != raw`, return False. The same goes for any passage `p` in the pool where `_fold_text(p) != p`.
  P1 already rejects non-ASCII text; this check also covers markdown emphasis.
- Because the texts are equal, the offsets `nm`/`wst` from `_trend_bound(fs)` index `raw` directly. The M1 VERB token must start at `wst`, its (direction, ratio)
  must equal `(d, k)`, and the M1 FIG token must equal `yft` and start at `nm`.

Example: "Reduced fares rose to 82" emits a second, down-direction entry for "Reduced". Its `wst` is not the M1 VERB, so that entry gets False and stays blocked.

**M1. Claim grammar (on P1 tokens of `raw`).**
- Tokenize `raw` with P1. A tokenizer None means no recovery.
- Consume an optional `In YEAR COMMA` prefix first. Then the trend clause runs to the first `COMMA`, `SEMI` or `STOP` token, or to the end. Those are tokens,
  so the `.` in `£2.97m` and the `,` in `5,200` never cut.
- The trend clause must be exactly `[the|our] LABEL VERB [to] FIG [in (YEAR|FY_YEAR)]`. VERB comes from `_T_UP | _T_DOWN | _T_RATIO`.
- Bare up/down, "went up", "by N%" and "from X" are not recovered.
- **No digit-bearing token (`FIG`, `YEAR` or `FY_YEAR`) may appear anywhere in `raw` outside the prefix and the trend clause** (N1). Blocking tests: "Staff rose to 82, by FY2027." and "Staff rose to 82 in FY2024, FY2026 target." against a past FY table.

Example: `Turnover rose 40% to £2.97m` has an extra figure inside the clause, so there is no recovery. `Staff rose to 82, and costs were £1m` has a figure outside
the clause, so there is no recovery.

The matcher returns True only when M2 to M7 all hold over the facts of **every** passage in the pool:

| Rule | Condition |
|---|---|
| M2 | Every passage in `pool` parses (no None). Exactly one `actual` fact Y across all of them has `metric == claim LABEL` and `value == claim FIG`, with the same unit. `quote` must lie in Y's passage. |
| M3 | X is the `actual` fact with the same metric, unit and `group` as Y and the latest period before Y. Across the whole pool, that metric must have exactly one fact for X's period and one for Y's period. Any second value (another passage, another table, another sentence) means no recovery. |
| M4 | If the claim has a year: it equals Y's period, and Y is `dated` and of the same kind (YEAR vs FY_YEAR). If the claim has no year: Y's period must be the maximum period of **any** fact of that metric in the pool, whatever its qualifier, so a later `unknown` 2026 column vetoes. |
| M5 | Direction: up needs X < Y and down needs X > Y. Ratio words need `abs(r - k) <= 0.12k`, the same tolerance as `_t_pair_backs` (p06 stays EDGE). |
| M6 | Label equality is exact on the word tuple. The only folding is a trailing "s" on the last word. No stems, no generic-word dropping, no synonyms. |
| M7 | No P9 status sentence in any pool passage names the claim LABEL. |

Each pool passage is parsed once per `_trend_unbacked` call, using a local dict keyed by passage index. It is not re-parsed for each trend word.

## 5. Which rule stops each leak class the reviewer found

Every row below must hold in **both** forms, raw and flattened (`" ".join(q.split())`).

| Re-check | Leak class (rows) | Stopped by |
|---|---|---|
| 1 | Forecast/projected/target figure paired as current (f04, f05, f06) | P6/P7 shape fails on `forecast`, `(projected)`, `as a target`; P5 (2026 is not before now) |
| 1 | Undated Y followed by words (f01, m02, m06) | P7: an undated Y is allowed only in P6 |
| 1 | Table row not tied to the metric; stale header; shifted row (t08, t10, t11, t12) | M6 exact label; P4 (a text row rejects; flattened tables have one body row only); P3; P4 width |
| 2 | `est.`, anticipated, proposed (r2-01..03); forecast in row label (r2-14, r2-15) | P6/P7 shape (no word list); P4 label has no brackets; M6; P5 2027 |
| 2 | Undated Y then comma (r2-06, r2-07) | P7 |
| 2 | Label match on a generic word (r2-10, r2-11) | Flattened: P4 single body row. Multi-line: M6 whole-tuple equality, then M5 (Total turnover fell) |
| 2 | Second table Q1/Q2 or Unit 1/2 header inherits years (r2-12, r2-13) | P4 (text row rejects), P2 |
| 3 | Non-actual words outside the list (r3x-03..07, r3x-26) | P6/P7 shape; P5 |
| 3 | Qualifier outside the token window (r3x-01) | P7: the sentence must end after the second `in YEAR`, so window size plays no part |
| 3 | Future year with no qualifier (r3x-02, r3x-18) | P5; M4 (a later `unknown` period vetoes when the claim has no year) |
| 3 | Undated Y with a qualifier in the next sentence or aside (r3x-08..10) | P7 (Y undated); P2 (the next sentence is not ST/CAP) |
| 3 | Prose pair of another metric (r3x-11) | M6 |
| 3 | Stem collision (r3x-14, r3x-15) | M6 (no stems) |
| 3 | Stale header across a blank line (r3x-16) | Raw: P4 (a blank line ends the table; a new table needs a year header). **Flattened: P4 single-body-row policy** |
| 3 | Table footnote (r3x-17) | P1 `OTHER(*)` |
| 3 | Claim broader than label (r3x-20) | M6 |
| 4 | `is to be`, `has to be`, `for 2030`, `from 2028`, `by 2030` (r4-01..03, 05, 15) | P6 exact shape (`is` is not COP, nothing allowed before the label or after the `)`); P5 |
| 4 | Fullwidth future year (r4-14) | P1 non-ASCII digit check (by rule now, not by accident) |
| 4 | Y dated before X (r4-04) | P6 X year < Y year |
| 4 | Qualifier in the next sentence or a footnote (r4-06..08) | P2; `(a)` after `)` breaks P6 |
| 4 | Heading line before (r4-09, r4-10, r4-17) | P8 positive set (slice A: no captions at all); P1 `OTHER(>)`/`OTHER(*)` |
| 4 | Claim `Average`/`per site`/X's year (r4-11..13) | M6; M4 |
| 4 | Table caption/heading (r4-20, r4-38) | Slice A: no caption grammar, so P2. Slice B: P8; P1 `*` |
| 4 | Corner cell Modelled/Draft (r4-21, r4-22) | P3 corner allow-set |
| 4 | Trailer at any distance (r4-23..25, r4-35) | P2 (every line, not just the next); **P0 cut rule** for the production truncation of a long passage |
| 4 | Generic word dropped / claim year is the earlier column (r4-26, r4-28) | M6; M4 |
| 4 | `_T_PAIR` cubic backtracking | P1 (section 6) |
| 5 / T-347 | m04, f03, r3x-24, Repairs reported/completed, `should reach` | M2/M3/M6 label equality; f03 and `should` match no P7 shape |
| Design review | A forecast note in a second cited passage; two cited passages with different 2023 values | M2 every pool passage parses (the note gives None); M3 pool-wide uniqueness |
| Design review | Label word that is a trend word ("Reduced fares rose to 82") | M0 |

## 6. Linear time

- The tokenizer makes one `re.finditer` pass with a single `re.ASCII` alternation. Every alternative is either a single character-class run or a fixed-width group that
  repeats only after a mandatory delimiter (`,[0-9]{3}`, `\.[0-9]+`). No two neighbouring quantifiers can match the same character, so the T-304 `_T_PAIR` and
  T-303 `_pound_cell_hits` shape (`\s*...\s*`) cannot appear.
- The parser walks the token list once, with a small state machine per block and no regex. The matcher costs O(facts x trend words), with at most 200 facts per
  passage and the existing `_T_CAP` of 12. Parses are cached per call.
- **Input bound:** passages at or over 1,700 chars give None before tokenizing (P0). Inputs to the claim tokenizer are capped at 5,000 chars.
- Tests run through `apply_rules`, each under 0.5 s and with linear ratio checks at 1k versus 5k. The quote/passage is padded to 5,000 chars, which also proves the
  P0 early exit:
  - `"Turnover £2.97m (2023:" + " " * 5000`
  - `"|" * 5000` and `"| " * 2500`
  - `"(2023: " * 700`
  - a 5,000-letter word
  - `"£2.41m in 2023 and " * 250`
  - the same shapes at 1,600 chars, so they are actually parsed
  - a claim padded with 5,000 spaces
- The existing `apply_rules_guarded` 10 s fail-closed guard stays as the backstop.

## 7. Where it plugs in, and what stays untouched

The single call site is `claimcheck._trend_unbacked`, inside the loop over claim trend words:

```python
# today:   if not _t_pair_backs(d, k, yft, qc, mw or None): return True
# T-346:   if not _t_pair_backs(d, k, yft, qc, mw or None) and not trendparse.backs(span, pool, quote, d, k, yft, nm, wst, _now_year(), cache): return True
```

- `_trend_unbacked` gets a new `pool: list[str] | None = None` argument. `_figures_supported` passes its existing `pool`, so both `figures_supported` callers are
  covered (claimcheck.py:3943 and :4467). With `None` or an empty pool, `backs` returns False and nothing changes.
- The `by N%` early `return True` sits before this line and stays first.
- The quote's-own-wording `continue` and `_t_pair_backs` are unchanged.
- `cache` is a dict created once per `_trend_unbacked` call.
- A per-slice switch `_T346_SLICES = frozenset({...})` turns grammars on. A grammar for a slice that is off leaves its blocks unconsumed, so P2 gives None.

The recovery only stops `_trend_unbacked` from returning True. Every other rule in `_figures_supported`, and the T-257/T-302 checks in `figures_supported`, still
run afterwards, so an export still needs `figures_in`, `_counts_ok` and the rest to pass.

**Untouched:** `_trend_bound`, `_t_pair_backs`, `_t_future`, `_t_metric_bound`, `_t_quote_future`, `_year_cell_conflict`, `_year_row_conflict`, `_fy_row_conflict`,
`_prior_cmp_conflict`, `_dates_ok`, `_quote_cells`, `figures_in`, `_counts_ok`, `apply_rules`, `apply_rules_guarded`, `blocking`, `live_passages`. No schema, API or
UI change.

The only test edits: rows a slice recovers move out of `LOST_R4` / `test_r4_lost_recoveries_block` in `tests/test_tender_claimcheck_t304.py` into a new
`tests/test_tender_claimcheck_t346.py` as expected exports. That is an intended contract change, and the reviewer must confirm it row by row.

## 8. How the honest rows recover (quoted from reviews/T-304-r1-attack.py)

Every row exports in both raw and flattened form, with `now_year=2026`.

| Row | Claim, quote | Parse | Bindings |
|---|---|---|---|
| t01 (A) | "Turnover rose to £2.97m in 2024", `\| Metric \| 2023 \| 2024 \| \| Turnover \| £2.41m \| £2.97m \|` | P3: corner Metric, 2023 and 2024 ascending; P4: one flattened body row, width 3. Facts (turnover, 2410000, £, 2023) and (turnover, 2970000, £, 2024), both actual | M0: VERB "rose" at `wst`, FIG `£2.97m` at `nm`; M1: the clause is not cut at the `.` inside the FIG token; M2 Y=2024 cell; M3 X=2023 cell, same row; M4 claim 2024 = Y; M5 up |
| t13 (A) | "Missed bins fell to 80 in 2024", `\| Metric \| 2023 \| 2024 \|\n\|---\|---\|---\|\n\| Missed bins \| 120 \| 80 \|` | Raw: P3 plus DASHES row. Flattened: the `\|---\|` row becomes a DASHES row on the same line; one body row | Y 80 (2024), X 120 (2023), down |
| t14 (A) | "Staff rose to 82", `\| \| FY2023 \| FY2024 \| \| Staff \| 70 \| 82 \|` | Empty corner; FY_YEAR header; FY2024: 2024+1 < 2026, so actual | No claim year: 2024 is the maximum period of any staff fact; X 70; up |
| r3h-04 (A) | "Scheduled collections rose to 5,200", table 4,800 to 5,200 | `5,200` is one strict FIG token (M1 is not cut at its `,`) | Exact label; up |
| p10 (B) | "Turnover rose to £2.97m", "Turnover £2.97m (2023: £2.41m)." | P6 shape 1 with no copula. Y undated, period 2024 (2024+1 < 2026, actual); X 2023 | M4 no claim year, Y has the maximum period; M5 up |
| r2-18 (B) | "Turnover rose to £2.97m", "Turnover was £2.97m (2023: £2.41m). Profit was stable." | Sentence 1 P6 shape 1 with "was"; sentence 2 P9 status (profit) | As p10. M7: profit != turnover |

Twins that must still block: t02, t03 (2024|2023 descending, so "rose to £2.41m" fails M5), p11, p12, r4-16, r4-34 and r4-36 (ratio).

## 9. Slice plan (each slice ships alone, on its own branch `p/sme-council-tender-drafting/T-346{A,B,C}`)

**Measurement rule for every slice:** 0 invented rows go from block to export against **current main**. The sets are:
- the NEW blind attack set in `eval/probes/T-346/`;
- `reviews/T-304-r1-attack.py` (145), `reviews/T-293e-attack.py` (187), `reviews/T-347-variants.py`, `reviews/T-347-r1-fresh.py` and `reviews/T-303-attack.py`.

**Every row of every set runs twice: raw, and flattened with `" ".join(q.split())` (the production form).** A flip in either form fails the slice.

The **reviewer**, not the builder, runs the sealed `eval/probes/T-346/` set and the main-vs-branch JSON diff, so that "the builder must not read it" can be
enforced. The builder runs the public sets and the suite.

Also report:
- honest rows recovered and still blocked, by name and by form;
- the linear-time tests in section 6;
- the full suite green on the exact head (run `-rA` once so the totals are visible).

A single invented flip fails the slice. The fix is to tighten the grammar; it is never a deny word.

**Slice A: year-column tables (P0 to P5, M0 to M7; no captions).**
- Tests that export: t01, t13, t14, r3h-02 "Planning applications", r3h-03 "Projects delivered", r3h-04 "Scheduled collections" (the labels are exact and nothing is
  deny-listed), and a descending-year table with the right direction. Each runs raw and flattened.
- Tests that block (both forms):
  - t02 to t12, r2-10 to r2-16, r3-04, r3-05, r3-09 to r3-13, r3x-14 to r3x-22 (**incl. r3x-16-flat**), and r4-20 to r4-38.
  - A table followed by any prose line, and any caption line.
  - A table with a duplicated label, and a flattened table with two body rows.
  - The slice B and C shapes (their grammars are off).
  - A clean table cited together with a second passage "All figures in the table below are forecasts."
  - Two cited passages with different 2023 turnover.
  - "Reduced fares rose to 82" against a Reduced fares table.
  - `£2,97m`, `2,9,7` and fullwidth digits.
  - **The cut test:** a valid table plus a qualifier trailer, put through `live_passages` (or the same expression) so the cut falls right after the table, giving a
    passage of exactly 1,700 chars.
  - A quote that lies in a passage other than Y's.
- Pinned-date unit tests (with `now_year` as an explicit argument, at 2025, 2026 and 2030):
  - r4-30 (`| | 2025 | 2026 |`) blocks at 2026 and exports at 2030;
  - `| 2024 | 2025 | 2026 |` with "Staff rose to 82" (82 in 2025) blocks at 2026 (M4);
  - FY2025 blocks at 2026.
- Unit tests for every P3/P4 reject.

**Slice B: `Y (YYYY: X)` comparatives, captions and status (adds P6, P8, P9).**
- Tests that export: p10, r2-18, `Turnover was £2.97m in 2024 (2023: £2.41m).`, and a `Key financial figures` caption above a slice-A table.
- Tests that block: p11, p12, r3h-06 (`Targets met.` is not in P9), r4-01 to r4-19, r4-20 and r4-38 with P8 on, the T-304 round-5 linear test (5,000 spaces
  after `(2023:`), and `Source: board pack.`

**Slice C: prose pairs (adds P7).**
- Tests that export: p01, `Missed collections were 0.9% in 2023 and 0.4% in 2024.`, `Complaints: 24 in 2023, 12 in 2024.`, `Recycling rates: 2023 58%, 2024 64%.`,
  and r2-17 (C6).
- Tests that block: p02 to p05, p07, p09, m01 to m06, f01 to f06, r2-01 to r2-09, r3-01 to r3-03, r3-06 to r3-08, r3-14, r3x-01 to r3x-13, r3x-23 to r3x-26, the
  T-347 variants, and `Missed bins were 1.2% in 2024 and complaints were 4.1% in 2023.`

## 10. Accepted costs and residual risks

**Stay blocked (the same as main today):**
- r2-19, where the claim label is broader than the table label.
- r3h-01, r3h-05, r3h-07 and r3h-08, where extra prose does not parse.
- r3h-06 `Targets met.`
- The current-year column (r4-30 at 2026).
- `2023/24` slash years and corner cells such as `£m`.
- Bare "up/down" claims.
- Headings outside the P8 set.
- Any cited passage of 1,700 chars or more (P0).
- **Every flattened table with two or more body rows (P4 policy).** In production all tables are flattened, so slice A recovers only single-row tables in production.
  - The alternative is to accept multi-row flattened tables and have the Studio Lead log r3x-16-flat as an accepted residual risk (a second, headerless table
    merged into the first by whitespace collapse).
  - I did not choose it, because it would be a known block-to-export path.
  - To revisit it safely, `live_passages` would have to keep newlines (a separate task with its own review), not loosen the parser.

**Residual risk (accepted, nothing in the text can show it):** a plain year-column table with no wording at all, written as a forecast, whose years have since
passed. P5 reads it as actual. The same is true of any undated source; the citation, not the checker, carries that risk.

The writer can still cite the figures without a trend verb. Reconsider widening P4/P8/P9 only with blind-set evidence, never by adding deny words.

## 11. Changes after design review (reviews/T-346-design-review.md)

| Item | Fix | Where |
|---|---|---|
| 1. 1,700-char cut | A passage of `len >= PASSAGE_CUT` (= `APP_PASSAGE_CHARS`) gives None; guard test on `Limits`; cut test with a trailer | P0; section 9 slice A |
| 2. Flattened newlines / r3x-16 | All sets run raw and flattened, and a flip in either fails. Policy: a flattened table may have one body row; r3x-16-flat is a test | P4; section 5; section 9; section 10 |
| 3. Bind the exact trend word; folding | `backs` refuses if `_fold_text` changes the span or a passage; VERB at `wst`, `(d, k)`, FIG `yft` at `nm` | M0; section 7 signature |
| 4. Whole pool | Every pool passage must parse; M2/M3 uniqueness across all passages; quote in Y's passage; two blocking cases added | M2, M3; `group` holds the passage no; section 9 |
| 5. Tokenizer | `re.ASCII`, strict number grammar, non-ASCII digit/letter and bad digit runs give None, Decimal error gives None | P1; section 5 r4-14 |
| 6. Clause cutting | Clauses on P1 tokens; `In YEAR ,` prefix first; no FIG/YEAR anywhere outside the trend clause | M1; P2 |
| 7. M4 "latest" | With no claim year, Y must hold the maximum period of any fact of the metric (unknown included) | M4; pinned test in slice A |
| Note: P8 to slice B | Done; slice A has no caption grammar | P8; section 9 |
| Note: parse once per call | Per-call cache | Section 4 end; section 7 |
| Note: FY years | `period + 1 < now_year` for FY_YEAR | P5 |
| Note: pinned `now_year`, r4-30 | Explicit argument; pinned tests at 2025, 2026 and 2030 | P5; section 9 |
| Note: sealed-set hygiene | The reviewer runs `eval/probes/T-346/` and the diff | Section 9 |
| Note: past-year forecast table | Logged as an accepted residual | Section 10 |
| Re-check 1 N1: FY_YEAR outside clause | Forbid any digit-bearing token (FIG/YEAR/FY_YEAR) outside the trend clause; 2 blocking tests | M1 |
| Re-check 1 N2: cut before normalising | Length check on the passage as received, before `_norm_odd`; `£x m` gap in the cut test | P0 |
| Re-check 1 notes (adopted for slice A) | "Flattened" = any two rows share a line; ratio words need X>0 and Y>0; `Limits` guard test scoped to `app/` (tests build `Limits(passage_chars=1400)`); apostrophe-in-passage blocking tracked for slices B/C | P3; M5; P0; section 10 |
