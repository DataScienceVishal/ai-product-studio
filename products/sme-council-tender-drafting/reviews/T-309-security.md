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

## Re-check 1 (security agent, 2026-12-03, branch at 76734525, fix commit 9ff9431b)

### Verdict: PASS

S1 and S2 are fixed. Two low/info notes below do not block. Probes (not committed) live in the session scratchpad `probes/`
(`p3.py` = earlier probe 3, `p2.py` = earlier probe 2, `count.py`, `mem_fuzz.py`). They ran with `/tmp/v13/bin/python` (3.13)
against this branch and a detached worktree of `origin/main` (b20ca196). Product code was not modified.

**S1, same-span companion loop** (6 cited passages of 1700 chars, header and row quotes alternating, figure not in the passages, caches cleared before each run):

| claims | main | T-309 before fix | T-309 now |
|---|---|---|---|
| 20 | 191 ms | 948 ms | 188 ms |
| 60 | 503 ms | 8,892 ms | 542 ms |
| 150 | 1,048 ms | 54,379 ms | 1,294 ms |
| 300 | 2,108 ms | n/a | 2,591 ms |

All verdicts are still `unsupported`, so the check still fails closed. Growth is now linear and within about 25% of main. Call counts at 300 claims:
`_parse_tables` was called 6 times per run (once per distinct passage), and the `_passage_tables` cache had 269,994 hits and 6 misses.
`_header_companion` is still called O(n^2) times (58,250 calls in the 20+60+150+300 series), because the claims were not grouped
by span. Each call is now a few substring tests on cached text, so this is not a CPU problem at the 6000-token output cap. The new
`test_s1_tables_parsed_once_per_passage_not_per_claim` checks the parse count, which fixes the root cause deterministically. I accept it
in place of a wall-clock budget test.

**S2, quote tokenisation per table** (`_figures_supported`, 6 passages of 1700 chars of small tables): short 0.7 ms (main 0.3), 2 KB
2.4 ms (main 1.8, before fix 188), 20 KB 21.9 ms (main 38.9, before fix 1,754). Fixed.

**Caches** (`_passage_tables` and `_frags`, both `functools.lru_cache(maxsize=512)`, process-wide):
- Bounded: yes. Measured with tracemalloc after filling each cache with 2,000 distinct keys. `_passage_tables`: 0.9 MB retained for
  1700-char passages (the production cap from `live_passages`), and 15.4 MB even for 30 KB passages. `_frags`: **62.4 MB** retained
  with 512 quotes of about 24 KB each (see L1).
- Leak between tenants or passages: none found. Both functions are pure functions of the full key string. The cache compares full
  strings, so a hit can only return what parsing the caller's own text would return. No caller changes the cached `_Tbl` objects or
  tuples: `found`/`holders` are local lists and `t.header + [...]` makes a new list. The lazy `ntexts`/`nheader` fields are derived
  only from the table's own cells, so a race between threads is harmless (both threads write the same value). `lru_cache` is thread-safe.
  The fuzz below compared cached and fresh results: 0 mismatches between `_passage_tables(p)` and a fresh `_parse_tables(p)` (all fields
  including `ntexts`/`nheader`), and 0 mismatches between `apply_rules` with a warm cache and with a cold cache on the same input.
- Timing side channel: a cache hit only shows that the same exact passage text was checked recently. Probing that needs the exact
  text already and a full LLM round trip. Not exploitable.

**Fuzz:** 74,936 random iterations in 90 s (seed 3091). Each one ran `_passage_tables`, `_parse_tables`, `_rows_of_quote`, `_header_companion`,
`_table_fy_alias`, `_table_fy_label` and `apply_rules` with 1 to 6 claims, using pipes, separators, FY forms, "Year to 31 March", the new
period qualifiers, NBSP, Arabic-Indic digits, cite markers and dense tables. Result: **0 exceptions**. (The first run's exceptions came
from a bug in my harness, an empty passage dict, and not from product code.)

**Tests:** `tests/test_tender_claimcheck_t309.py` and `tests/test_tender_claimcheck_t293e.py`: 196 passed (Python 3.13).

### Notes (non-blocking)
- **L1 (low): `_frags` memory ceiling.** Its keys are model-controlled quotes. The per-response output cap allows about one quote of about
  24 KB, but across many requests the cache can keep 512 such quotes: about 62 MB per worker process. That is bounded but large. Suggest
  not caching quotes over about 2 KB, or `maxsize=128`. Can be done as follow-up work.
- **I1 (info, privacy): cached document text outlives the request.** Up to 512 passages (customer document text) and 512 quotes stay in
  the worker's memory after the request ends. They also stay after the tenant deletes the document, until they are evicted or the
  process restarts. Nothing reaches logs or responses, and memory is per process. Note it in the data inventory or retention section of
  SECURITY.md ("transient in-process caches, bounded, not persisted").
- S3 (quadratic `_years`) is not re-checked here. It is tracked as T-311.
