# T-321 build note: linear prefix scans in claimcheck (T-311 N1, S1-S3)

Branch `p/sme-council-tender-drafting/T-321` (from main 34e6ae70). Offline, no model calls, no spend.

## What changed (app/backend/app/tender/claimcheck.py)

Same bounded-tail pattern as T-311: look only at the short tail a match can span (walk back over whitespace or to the previous
separator, then run the original regex on that window with `pos`/`endpos`, which keep `^`, `$` and `\b` exact), and match forward
with a start position instead of slicing `text[end:]`.

| function | was | now |
|---|---|---|
| `_near_words` | `re.split` of the whole prefix per figure, `$` searches on the prefix | `_last_sep` walk back to the previous separator; forward `search(text, end)` |
| `_claim_signed`, `_signed_cell` | `$`-anchored search on `string[:start]` and `[end:]` slices | 4-char / whitespace-run windows |
| `_column_fit` | `re.search(r"\d\s*/\s*$", s[:start])`, `s[end:]` slice | `_digit_slash_before`, `_SLASH_DIGIT.match(s, end)` |
| `_signed_cells_only` | every claim figure rescanned the whole source | source figures indexed once by (digits, percent) |
| `_norm_words`, `_first_stem` | `text[m.end():]` copy per function word / figure | `match(text, pos)` |
| `sentence_spans` | `_ETC_END.search(text[:start])` per stop; recount of `[`/`]` over the growing marker segment | 4-char window; running count per segment |
| `_claimed_targets` | `_STYLE_BEFORE.search(seg[:start])`, `_starts_unit(seg[:start])`, slices | `_style_before_at`, `_style_after_at`, `_starts_unit_at` (T-290) |
| `_covers` | `finditer` over the whole prefix per cover word, `any()` over all terms found so far | `_last_tokens` (tail of a few tokens, sync point), `taken` bytearray |
| S3 | `_FY_HEAD`, `_FY_YY_TAIL`, `_fy_head_before` below `_is_year` | moved above it |

### Not exactly equivalent (one deliberate path): pound-figure cap

`_bound_cover` re-reads the clause before each pound figure, so a clause with thousands of pound figures is quadratic and I did not
find a cheap exact index (its `_COVER_CUT.finditer(text, 0, start)` uses `$` at `endpos`, so a per-text precomputed cut list needs
special cases). Per the task's fallback: over `_COVER_FIG_CAP = 200` pound figures in a span, `_cover_conflict` returns True (block)
and `_cover_bound` returns False (filler words stay); both fail closed. At or below the cap the answer is the old one. Real
claims hold a handful of pound figures. A reviewer may prefer a higher cap or an exact index as a later task.

Residual: `_last_tokens` falls back to tokenising from 0 when no whitespace or punctuation sync point is within ~1 KB, so a long
unspaced chain like `x'liability'x'liability'...` followed by a pound figure is still quadratic there (exactness kept).

## Evidence

- Differential (tests/test_tender_claimcheck_t321.py, oracle = verbatim old copies in tests/t321_old_impl.py): 14,000 random texts
  (>10,000 figures x label on/off for `_near_words`, plus `_claim_signed`, `_signed_cell`, prefix helpers, `_first_stem`), style
  helpers at every position, `_last_tokens` vs full tokenisation, 3,000 random texts for `sentence_spans`, `_covers`,
  `_norm_words` (both filler modes), `_claimed_targets`, `_signed_cells_only`, and 34 hand-picked inputs: **0 mismatches**. Also
  every Unicode code point 0..0x10FFFF: `isdecimal`/`isspace`/`isalnum` agree with `\d`/`\s`/`\w`/`[^\W\d_]`.
  A mutation (dropping the `$`-at-end rule in `_last_sep`) makes the test fail, so it has teeth.
- One-off end-to-end differential (not committed, needs the old module): `apply_rules` old vs new on 7,000 random claims against 4
  passages, comparing span, verdict and reason: **0 diffs**.
- Timing through `apply_rules` (same machine, old = main 34e6ae70):

| span | size | old | new |
|---|---|---|---|
| "2025 " repeated | 10 KB | 1.71 s | 0.06 s |
| "2025 " repeated | 30 KB | 13.7 s | 0.19 s |
| "2025 / " chain | 10 KB | 0.97 s | 0.06 s |
| "2025 / " chain | 30 KB | 8.0 s | 0.17 s |
| "1. " / ". " repeated (sentence_spans) | 30 KB | 1.9 / 2.6 s (measured after the other fixes, before this one) | 0.10 / 0.09 s |
| "cover of £5m for " (cover path, cap) | 15 KB | 4.3 s (after the other fixes, before `_covers` and the cap) | 0.09 s at 30 KB |

  (T-311's review measured 41 s and 15 s for the first two on a loaded host with a different passage.) The committed tests assert
  under 3 s at 30 KB for 10 adversarial units, linear growth (4x text within 9x time), and a bound on the `_last_sep` walk.

## Tests run

- `tests/test_tender_claimcheck_t321.py`: 59 passed.
- `tests/test_tender_claimcheck*.py` (all 41 files incl. t321): 6871 passed, 46 xfailed, 0 failed (8m40s).
- Other tests that import claimcheck (test_tender_ai, ai_gate, bughunt_t249, cite, draft, eval, export, l3, l4, review, run_m3, t199,
  t254, t266, t312), local Postgres reachable: 626 passed, 1 skipped.
- Not run: the rest of the repository suite (no claimcheck dependency).

## Review pointers

1. `_last_sep` / `_near_words` (separator semantics: `[.;:!?]` followed by whitespace or end of prefix, digit, `|`).
2. The cap (`_COVER_FIG_CAP`) is the only behaviour change.
3. `sentence_spans` marker balance: `extend()` keeps the running count; `_ETC_END` window uses `endpos`, relying on `\b` seeing the real previous character.
