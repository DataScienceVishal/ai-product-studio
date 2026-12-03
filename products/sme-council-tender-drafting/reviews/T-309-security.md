# T-309 security and privacy gate: parsed-table FY model in claimcheck

- Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-309` (claimcheck.py +149, two test files, T-309-build.md)
- Reviewer: security agent, 2026-12-03
- Probes (not committed): `/tmp/claude-0/sec309/probe.py`, `probe2.py`, `probe3.py`, `fuzz.py`. Run against detached worktrees of
  the branch and of `origin/main`, Python 3.11, backend requirements-dev in a scratch venv. Repo code not modified.

## Verdict: CHANGES

One new superlinear CPU path that the model's output can trigger (S1), and one multiplier on quote length (S2). No ReDoS in
the new regexes, no exceptions, no logging, no new dependencies. Fail-closed behaviour holds.

## Threat model used

The passage text comes from customer-uploaded documents and is untrusted. In production it is whitespace-collapsed and cut to
`APP_PASSAGE_CHARS = 1700`, with at most 6 passages (`live_passages`, claimcheck.py ~3386). The model output (`claims`, `span`,
`evidence_quote`) can be steered by prompt injection in those passages or in the draft. A user can edit the draft up to
30,000 chars (`DraftIn`, routes/tender.py:453). The output cap is `CHECK_CAP = 6000` tokens, so roughly 150 to 200 short claims
at most. `apply_rules` runs in a shared `ai-worker-*` thread. `heartbeat()` is only called between drafts, so a long
`apply_rules` can let the lease run out and the task be taken over and run again (up to the attempts cap).

## Findings

### S1 (medium, CHANGES): the companion loop in `apply_rules` is quadratic in claim count, and each step parses every passage table again
New code at `apply_rules` (rule 3): every claim that fails `figures_supported` scans **all** `model_claims`, and calls
`_header_companion` for each other claim with the same span. `_header_companion` calls `_passage_tables` on every cited
passage each time, and `_rows_of_quote` runs `match_tokens` again on every row for every fragment. Nothing is cached.

Probe 3: 6 cited passages, each 1700 chars ("Bins table | Item | Count | --- | --- |" plus 60 rows). Every claim has the same
span and a figure that is not in the passages. Quotes alternate between a header quote and a row quote. All verdicts stay
`unsupported`, so the result fails closed. Only the cost changes:

| claims | main | T-309 | factor |
|---|---|---|---|
| 20 | 168 ms | 948 ms | 5.6x |
| 60 | 449 ms | 8,892 ms | 20x |
| 150 | 1,219 ms | **54,379 ms** | 45x |

150 claims fits within the 6000-token output cap. A crafted document ("list every row as its own claim with this sentence")
can make one check cost close to a minute of CPU. That holds the GIL in a shared worker process, can exceed the lease, and
then runs again.

Fix options (any one is enough, ideally the first two together):
1. Memoise the table parse per passage string (for example `functools.lru_cache` on a function that returns tuples), and
   store the token text of each row and of the header on `_Tbl` once.
2. In `apply_rules`, group claims by `span.strip()` once (a dict), and run the companion search only within that group,
   with a small cap (for example the first 8 companions). The span-equality check is already first, but the group can
   still be the whole claim list.
3. Add a regression test that times 150 same-span claims over 6 dense 1700-char passages, with a budget (for example under 2 s).

### S2 (low, CHANGES with S1): quote tokenisation is repeated once per table
`_rows_of_quote` calls `quote_fragments(quote)` once per table, and `_table_fy_label` and `_table_fy_alias` call it for every table
of every passage. Cost is (number of tables) x (quote length).

Probe 2, `_figures_supported` on 6 passages of 1700 chars made of small tables (about 55 tables each):

| quote | main | T-309 |
|---|---|---|
| short | 10.5 ms | 18.7 ms |
| 2 KB | 3.3 ms | 188 ms |
| 20 KB | 78.9 ms | **1,754 ms** |

Probe 1 with a 218 KB quote took 9.8 s in `_table_fy_alias` alone. That size is not reachable in production because of the
output cap. Fix: compute `quote_fragments(quote)` once per call to `_table_fy_label`, `_table_fy_alias` and
`_header_companion`, and pass it in.

### S3 (info, pre-existing, not a blocker for T-309): `_years` (strict) is quadratic in span length
For every year match, `_year_ctx` runs `_YEAR_WORD_CUE.search(text[:start])`, which is `$`-anchored and searches the whole prefix.
T-309 adds one more strict `_years(sp)` call (`_table_fy_label`, line ~962), on top of the existing call in `_single_year`.

| span | main | T-309 |
|---|---|---|
| 10 KB "&#124; 2025 " repeated | 1,527 ms | 2,245 ms |
| 30 KB "&#124; 2025 " repeated | 11,780 ms | 18,623 ms |
| 30 KB "in 2025 we did 1. " repeated | 8,130 ms | 13,198 ms |
| 200 KB "&#124; 2025 " (unreachable) | n/a | 333 s |

A 30 KB span is reachable: a user-edited draft of up to 30,000 chars, and a model that returns the whole draft as one span.
Recommend a separate board task: search only a bounded tail (for example `text[max(0, start-40):start]`) in `_year_ctx`, or cap
span length before the rules run. If that is not fixed, T-309 should at least not add the extra call. For example, check
`_FY_LEAD`/`_fys` first, or reuse the `_years` result from `_single_year`.

## Checks that passed

- **ReDoS in the new regexes:** `_FY_HDR`, `_FY_PHRASE`, `_FY_LEAD`, `_FY_TAIL_QUAL`, `_PLAIN_YEAR`, the inline
  `[.!?]\s+[A-Z#*\[]` and the dynamic `keyed` regex were each run with `search` on 200 KB of: all pipes, "| " repeated, digits,
  "| 2025 " repeated, "year to 31 March " repeated, "in the financial year to 31 March (2025) " repeated, one 200 KB row,
  many separators, all spaces, "in" plus 200 KB of spaces, "2025/" repeated, "2025-26-" repeated, "in 2025/26 (" repeated,
  and random pipes/digits/March text. Worst case 118 ms (`_FY_TAIL_QUAL.search` on "| " repeated). All linear, with no
  nested quantifiers. `keyed` is built only from `(?:19|20)\d\d` digits, so there is no regex injection.
- **`_passage_tables` on 200 KB:** at most 1,021 ms (table-big, 16k rows) and 690 ms (13k separators). Linear in input. At the
  real 1700-char cap it takes under 10 ms.
- **Memory:** peak at most 9.6 MB (tracemalloc) for any 200 KB probe. The table model holds one copy of the passage's cells.
- **Exceptions / fail closed:** 180,000 random calls (seed 309) of `_passage_tables`, `_title_fy`, `_table_fy_label`,
  `_table_fy_alias`, `_header_companion` and `_figures_supported`. Inputs mixed pipes, separators, FY forms, "Year to 31 March",
  numeric dates, ellipses, cite and gap markers, NBSP, Roman and superscript digits, and Arabic-Indic digits. Result: **0
  exceptions**. Code review agrees: `header[0]` is safe because width >= 2, `(y1, y2), = mine` is guarded by `len(mine) == 1`,
  `next(iter(fys))` is guarded by `len == 1`, and an empty quote gives `None`/`False`. Every new helper returns the span unchanged
  or `False` on any shape it does not recognise. The companion path only clears rule 3 when `figures_supported` holds for the
  companion quote as well.
- **Logging / secrets:** the diff adds no `log.*` or `print` calls and does not handle secrets. Document text does not reach logs.
- **Dependencies:** no new imports. Only `re`, which was already imported. No requirements changes.
- **Tests:** `tests/test_tender_claimcheck_t309.py` and `tests/test_tender_claimcheck_t293e.py`: 133 passed on the branch.

## Required before PASS
1. S1: memoise the table parse and row tokens per passage, and group/cap the companion search in `apply_rules`. Add a timing
   regression test (150 same-span claims, 6 dense 1700-char passages, under about 2 s).
2. S2: compute the quote fragments once per helper call.
3. S3: open a board task for the pre-existing quadratic `_year_ctx`. It does not block T-309, but T-309 should not add a
   second strict `_years` pass on long spans without a guard.
