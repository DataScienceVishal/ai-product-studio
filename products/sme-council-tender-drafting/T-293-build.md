# T-293 build note: honest-draft false blocks (claim-check gate)

Branch `p/sme-council-tender-drafting/T-293`. Offline only, no model call. Nothing was tuned on eval/probes/T-262p3 (not opened).
Causes were found by probing the rules with invented claims. Fail-closed first: every change only removes a flag in a narrow, tested shape.

## What changed (app/backend/app/tender/claimcheck.py)

(a) Opinion route (`apply_rules`, `blocking`)
- A sentence the RULES confirm is a pure opinion (whole sentence, every word on OPINION_VOCAB, no figure, code, name or commitment word,
  uncited) becomes `opinion`, decided_by `rule`, whatever the model's verdict (supported or unsupported) or kind. `contradicted` still blocks.
  Allowlist, the "draft needs a supported cited claim" condition and the 25% cap (min 1) are unchanged.
- T-292: claims are deduplicated by span for the cap, and only occurrences in uncited sentences count toward it.
- T-292: `cc.blocking()` accepts `opinion` only when `decided_by == "rule"`, exactly like `gate.py`.

(b) Gap markers: a claim whose span lies wholly inside `[NEEDS FIRM INPUT: ...]` markers (outside the marker only spaces, bullets,
punctuation) is dropped by rule and its place counts as covered. Only if EVERY occurrence of the span is marker-only. A span that
partly overlaps a marker and says something outside it, or that also occurs outside a marker, keeps its verdict and blocks.

(c) Rule false flags (real causes)
- Financial year in the QUOTE: `_conflicts` read "2025" and "26" of "Turnover for 2025/26" as figures the claim lacks, which switched off
  the row/sentence fallback (so a claimed £0.412m or 93.1% in the same sentence was flagged). FY tokens are now blanked in the quote there.
- FY spellings: new `_fy_canon` rewrites "2025-26", "2024–25", "2025/2026" to "2025/26" (second year must be the year after the first, so "2025-30"
  and "2026-03-12" are untouched); used by `_no_phrases`, `_years`, `_strip_years`. `_is_year` only knew the 2-digit slash form.
- "FY2025/26" in a claim: "FY" was checked as an organisation name; now skipped in `names_in`.
- "100% of shifts": the rule was not about "100%". `_PARTIAL` read the FY "2025/2026" as "2025 of 2026" and "FY24/25" as "24 of 25"
  (partial counts). FY tokens are now removed before the partial-count scan. A real "24/25 staff" (no FY, no 4-digit year) is still a partial count.
- Insurance cover figures: neighbour-word test for a pound figure of the passage kept only 2 words each side, so "public liability
  insurance with a limit of indemnity of £5,000,000" did not back "£5,000,000 of public liability insurance". Pound figures of the
  scope now keep 4 words each side. The amount itself must still match.

## eval/run_m3.py
`--out DIR` on `run` and `report` (default unchanged: results/t262p3, or its dry/ subfolder). Checked with `run --dry --probes <tmp file> --out <tmp dir>`.

## Tests
tests/test_tender_claimcheck_t293.py (165 tests): opinion passes whatever the model said (supported/unsupported x opinion/factual);
contradicted blocks; the 43 T-291 probes still block with model supported and unsupported; 7 disguised opinions block; cap, dedupe,
repeat, cited-occurrence; blocking() needs rule; 6 marker spans exempt; partial overlap and outside-occurrence block; FY forms (8) in quote
and claim; invented figure, wrong FY, 2025-30, a date still block; FY not partial, real partial counts still block; cover figure supported
and invented cover figure blocks. Three T-291 tests that encoded the superseded behaviour (model-supported only, kind opinion only, marker claim blocks) were updated. Full backend suite on the final tree (`cd app/backend && python -m pytest -q tests`, Postgres 16, Python 3.13): 5240 passed, 1 skipped, 11 xfailed, 0 failed (exit 0).

## Known limits (unchanged)
- "£5,000,000 of cyber insurance" against "Public liability insurance ... £5,000,000" passes because "insurance" is a shared neighbour word
  (the T-244 shared-noun limit; not widened by this change beyond what 4 words add).
- A bare "24/25" without FY or a 4-digit year is still read as a count, not a year.
- Not measured on a sealed set: needs a NEW sealed draft set and paid calls (T-293 scoring, T-229).

## run 6d47 fixes

Merged origin/main (one conflict, claimcheck.py `_missing_in_context`). Resolution: took main's T-294 cover-filler (`_cover_bound`) and dropped the branch's k=4 pound-figure window, so H2 is closed by main's fail-closed approach. After the merge main's later `_fy_ok` (T-294, `_FY_TOKEN`) silently shadowed the branch's `_fy_ok` (T-293, `_FY`); the branch helper is renamed `_fy293_ok`.

- H1: `_conflicts` uses `_blank_fy_for(quote, span)`: the quote's FY is blanked only when the claim has no FY or its FYs include the quote's. Five H1 rows are blocking tests, plus an honest same-FY row.
- H2: closed by main's cover filler (k=4 reverted). The four H2 rows are blocking tests; two honest cover rows pass.
- H3: new `_content_beside_marker`: a marker-only claim is dropped only when the sentence, with markers and other claims' spans blanked, holds no content. Five H3 rows block, with and without the model listing the marker; marker alone / after a covered claim is still dropped.
- M1: `c.kind == "opinion"` restored on the opinion route. T-291 test now uses a pure-opinion sentence with kind=factual (blocks); new t293 test `test_m1_kind_factual_never_becomes_opinion`.
- L2: `_marker_only` allows only whitespace, bullets and `.,;:!?()-` en/em dash outside the marker; tests added.
- Side effect: three strict xfails in test_tender_claimcheck_t294.py (FY spelling variants of honest counts) now pass because the branch's FY canon is in `_no_phrases`; xfail marks removed from those three. The invented-count FY xfails (M2) stay.
- Tests: full suite 5413 passed, 1 skipped, 16 xfailed, 0 failed.

### run 6d47 re-review fixes (review2 C1, L1)

- C1: `_blank_fy_for` blanks the quote's FY only when the claim names no FY and no year at all (`_years(span, loose=True)`), or its FYs include the quote's. Bare year, "2024 to 2025", "FY2024" claims now conflict. Blocking tests added (turnover x5, staff x2); honest same-year spellings and a no-year claim still export.
- L1: `_content_beside_marker` uses the same allowed-character set as `_marker_only`; test added.
- review2 M1/L2 left for a follow-up.
- Full suite: 5427 passed, 1 skipped, 16 xfailed, 0 failed.
