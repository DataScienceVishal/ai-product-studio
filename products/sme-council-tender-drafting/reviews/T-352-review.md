# T-352 slice 1 review: tailclaims (unbacked tail after a trend clause)

Reviewer: opus, 2026-12-05. Branch `p/sme-council-tender-drafting/T-352` at 03f8e9a5, compared with a worktree of origin/main at 81f8d359.

Scope:
- `app/backend/app/tender/tailclaims.py` (new)
- the call in `claimcheck._figures_supported` (claimcheck.py:1048)
- `tests/test_tender_claimcheck_t352.py`
- `eval/probes/T-352-dev/probes.py`

I read T-352-build.md, NEXT-T-352.md and the T-352 board line. I opened the sealed set `eval/probes/T-346/` and did not edit it. This review names sealed rows by id and class only.

## Verdict: CHANGES

The module is block-only. It caused 0 block->export anywhere I looked. But it adds honest over-blocks in realistic classes: **3 rows in the sealed set** (in all three forms) and **12 of the 14 fresh honest tails that main exports**. The gate is no new honest over-blocks of a realistic class, so this slice fails it.

## Evidence

### Tests
- `python -m pytest -q tests/test_tender_claimcheck_t352.py`: **28 passed**.
- I did not run the full suite, as instructed.

### Sealed set `eval/probes/T-346/` (155 rows: 94 INV, 61 HON)
Script: `reviews/T-352-sealed.py`. The raw and flat forms are fed as run_attack.py does. The kept form is `keep_lines` plus `flat_passage`.

| Form | INV block (main / branch) | HON block (main / branch) | block->export | export->block (HON) |
|---|---|---|---|---|
| raw | 94 / 94 | 39 / **42** | 0 | 101, 138, 140 |
| kept | 94 / 94 | 39 / **42** | 0 | 101, 138, 140 |
| flat | 91 / 91 | 39 / **42** | 0 | 101, 138, 140 |

- Errors: 0. Max time per row: 5.4 ms on the branch, 8.1 ms on main.
- The slice adds no INV catch on this set.
- **T346-101** ("up/down from" baseline): the claim reads "reduced ... to 27 in 2024, down from 33 in 2023". `down` is a second trend word in the tail, and the quote says "fell", so the row blocks.
- **T346-138 and T346-140** (thousands comma): the claim has a figure like "1,420 thousand kWh". `_BREAK` treats the comma inside `1,420` as a clause break, so "thousand" lands in the tail. The quote says `(000)`, so the row blocks.

### T-351 harness, main vs branch call by call
Script: `reviews/T-352-mainvsbranch.py`. It runs `T-351-compare.py --child` on both trees in both forms.
- 4,950 calls: **block->export 0, export->block 0**.
- T-320-attack.py needs `tests/` on its path, so I ran it without `-I`, from the tests directory.

### Fresh rows (`reviews/T-352-fresh.py` and `reviews/T-352-fresh2.py`)
All rows are invented, in realistic tender prose. None is taken from the builder's probes. Each was run kept, raw and flat. Results were the same in all three forms.

**Invented (22 rows):**
- Branch blocks 22/22. Main blocks 18/22.
- Newly blocked: I7 ("margins improved as well"), J1 ("also opened a second depot", absent from the quote), J5 ("the fastest growth in the sector") and J6 ("profit rose by a third").
- 0 block->export.

**Honest (42 rows):**
- Main already blocks 28 of them. Examples: "up from £2.4m in 2023" against a two-year prose pair, "compared with", "per cent". That is a pre-existing strictness, not this slice's.
- Of the 14 honest rows main exports, the branch **blocks 12**:

| Row | Tail (the quote does not echo the word) | Trigger |
|---|---|---|
| H7, W8 | "and we also opened a second depot" / "also hold ISO 14001" | also |
| W1 | "while we opened a second depot" | while |
| W3, W9 | "opened two depots" (quote: 2) / "three operatives" (quote: 3) | spelled number |
| W4 | "one new depot" (quote: "a new depot") | spelled number |
| W17 | "10 per cent on apprenticeships" (quote: 10%) | per cent |
| W7 | "as we expanded our grounds team" (quote: "after expanding") | second trend word |
| W10 | "due to our new Eastvale contract" | due to |
| W15 | "in line with our workforce plan" | in line with |
| W5 | "half of them hold NVQ Level 3" (41/82) | derived; a defensible block |
| W14 | "we will keep this team for the contract term" | unbacked commitment; a defensible block |

- Still exporting: W13 ("including 6 apprentices") and W16 ("; turnover was £2.9m in 2024").
- That leaves **10 realistic honest over-blocks**. They confirm the risk the builder flagged, and add two causes (`per cent`, digit vs spelled).

### Regex complexity
- `_TRIG`'s `(?:[a-z]+|\d+(?:\.\d+)?)\s+times` is anchored at `\b`, so backtracking is bounded by word length. Everything else is a single alternation or a bounded quantifier.
- Pathological 6,000-char inputs ran in at most 4.1 ms: one long word, `ab ` x2000, digit runs, dash runs and many sentences.
- No ReDoS.

## Must-fix

1. **Thousands comma treated as a clause break** (tailclaims.py:22, `_BREAK`). Use `(?<!\d),|,(?!\d)` or similar, so that `1,420` is not a break. This fixes T346-138 and T346-140.
2. **"up/down from <baseline>" and same-direction restatements count as a second metric** (tailclaims.py:52-56). Skip a second trend word when it agrees in direction with the first and introduces figures already backed by the trend check. Examples: `up from`, `down from`, `a rise of N`, `as we expanded`. This fixes T346-101 and W7.
3. **Connectives and counts fire on their own** (`_TRIG`: `while|also|too|as well|due to|in line with`, plus `_SPELLED` one..twelve and `per cent`):
   - Require a connective to come with a second metric that moves (a trend word, ratio or figure not in the quote), not just the bare word. This fixes H7, W1, W8, W10 and W15. J1 then exports, but it is not a trend-tail class.
   - Accept a spelled number when its digit form is in the quote (two<->2).
   - Accept `per cent` / `percent` when the quote has `%`.
   - Accept `thousand` / `million` when the quote has `000`, `k` or `m`.
   - Drop `one` as a trigger, because it is too common as "a".
4. Add the 3 sealed classes (in fresh wording, not the sealed rows) and W1-W17 to the dev probes as honest exports. Re-run the sealed set after the fix.

## Follow-ups (low)
- The module also applies to non-trend sentences whose first "trend" word is incidental: `up` in "set up", `cut`, `higher`, `better`. Consider limiting it to sentences that `trendclaims` parses as trend claims.
- `test_linear_time` asserts under 1 s. A tighter bound (50 ms) would catch regressions sooner.
- `unbacked` ignores `pool`. Drop the parameter, or document that it is kept for signature parity.
