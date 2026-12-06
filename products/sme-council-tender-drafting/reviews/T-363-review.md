# T-363 review: DOCX tables as GFM pipe tables

Reviewer run, 2026-12-06. Branch `p/sme-council-tender-drafting/T-363` at `1e835565`, diff against `origin/main`.
Files: `app/backend/app/tender/parse_worker.py` (+36/-5), `app/backend/tests/test_tender_docx_tables_t363.py` (new, 14 tests), `T-363-build.md`.

## Verdict: CHANGES

The rendering is correct for the simple tables the tests use, and it does fix the target gap (3 of 3 invented claims now block). But
the new format turns three kinds of ordinary DOCX evidence into tables the readers mark as "could not be read". Every claim that cites
such a passage, honest ones included, is then blocked with "A table in the cited passage could not be read; check this figure by
hand." On main those honest claims export. The new rows are also no longer separated, so the tender-pack extraction checks change, and
one demo pack question (S01 2.3) gets a false `limit_mismatch` flag.

## What I ran

| Command (in `app/backend`, a clean worktree of the branch) | Result |
|---|---|
| `pytest -q -o addopts="" tests/test_tender_docx_tables_t363.py` | 14 passed (4.6 s) |
| `pytest -q -n 8 -o addopts=""` on the 22 test files that mention docx / parse_worker / upload / chunk_pages / pipetable / trendclaims, plus `test_tender_planclaims_t362*.py` | **1757 passed, 14 skipped, 1 xfailed** (69 s). The 14 skips are existing `fail closed, as on main` skips in t350/t366b. |
| Adversarial probes (below), `.docx` built with python-docx, then `parse_docx`/`ingest.parse_upload` -> `chunk_pages` -> `cc.apply_rules`. They run the **main** `parse_worker.py` (from `git show origin/main:...`) and the branch's on the same bytes. | see tables below |

Note for the Studio Lead: the shared checkout at `/home/user/ai-product-studio` was switched from this branch to `main` while my first
test run was going. That run showed 11 "failures", which were main's code running against the new tests. I re-ran everything in a separate
`git worktree`. Overlapping runs should not run `git checkout` in the shared clone while a subagent is testing in it.

## Critical issues

### C1. A horizontally merged cell makes the row narrower than the header, so honest claims are blocked
`parse_worker.py:207-210` (`if prev is not None and c._tc is prev: continue`). Writing a merged cell once removes grid columns from that row.
`pipetable.read` then gets a row whose width differs from the separator. It reports the whole run in `unreadable`, and apply_rules fails closed.
The test `test_merged_cell_written_once_not_by_text` pins this output: `| Title |\n| --- |\n| a | 1 | 1 |` is itself an unreadable table.
Council tables commonly have merged cells: a title row across the table, a group header ("Outturn" over the year columns), or "n/a" across two years.

| Case (invented figures) | Claim | main | branch |
|---|---|---|---|
| A: body cell `n/a` merged over 2020/21 and 2021/22 | HONEST "Visits reached 5,900 in 2022/23." | export | **BLOCK** |
| A | HONEST "Loans were 310 in 2021/22." (a different, unmerged row) | export | **BLOCK** |
| B: first row "Table 4 Library performance" merged across all columns | HONEST "Visits reached 5,900 in 2022/23." | export | **BLOCK** |
| B | HONEST "Visits reached 5,400 in 2021/22." | export | **BLOCK** |
| F: two-level header ("Outturn" merged over the year columns) | HONEST "Visits reached 5,900 in 2022/23." | export | **BLOCK** |

The block reason in each case is `'A table in the cited passage could not be read; check this figure by hand.'`

A row that starts after column 1 (`w:gridBefore`) has the same effect. python-docx returns only the cells that are present (see the
`_Row.cells` docstring). Probe: a row with `gridBefore=2` gives `| 610 | 640 |` under a 4-column header. HONEST "We recorded 640 in
2022/23." exports on main and is **BLOCKED** on the branch.

**Fix:** keep the grid width. Write a merged cell's text once and an empty cell for each further grid column it spans (or repeat the
text). Pad `row.grid_cols_before` / `grid_cols_after` with empty cells. Treat a first row that is one cell spanning the whole table as a
caption line, not a header. I checked a patched `table_markdown` with those three rules: A, B and F honest claims all **export**, and the A and B
invented twins ("5,900 in 2021/22") still **block**. Add tests for these cases through `chunk_pages` -> `apply_rules`.

### C2. `chunk_pages` separates the header from the body or cuts a table mid-row, so honest claims are blocked
The build note says the table is one entry and "split_long only splits a table over 10,000 chars". That is true in `parse_worker`,
but `chunking.chunk_pages` decides where passages break, and it splits the table in two ways:
1. `looks_like_heading("| Ward | 2018/19 | 2019/20 |")` is True: the capitalised alpha words make it look like a title. So the header row becomes an `h` unit,
   and the rest of the table becomes one `p` unit (lines joined by spaces). When the text before the table already holds MIN_WORDS..MAX_WORDS words,
   the header stays with the earlier passage and the separator and body start the next passage. pipetable cannot read a separator with no header.
2. `_split_long` cuts any unit over 400 whitespace tokens. Each `|` counts as a token, so a 4-column row is about 9 tokens and an 8-column row about 17.
   About 44 rows of 4 columns, or 23 rows of 8, is enough. The cut lands mid-row, which makes both pieces unreadable.

| Probe | main | branch |
|---|---|---|
| 110-word paragraph, then a 32-row x 4-col table (about 1 k chars). Passages: `[lead + header]`, `[| --- |... body]` (unreadable=1) | | |
| HONEST "Area Aco visits totalled 107." (row quote) | export | **BLOCK** |
| HONEST "Area Atd visits totalled 158." | export | **BLOCK** |
| 60-row x 4-col table alone (1,794 chars, far under 10,000). Passage 1 is 400 words and ends mid-row `\| ward43 \| 229` (unreadable=1) | | |
| HONEST rows 5, 20 and 30 "... totalled N." | export x3 | **BLOCK x3** |
| HONEST rows 41 and 50 (in the readable or headerless passage) | export x2 | export x2 |

On main each row was its own blank-line block, so neither split could cut a row. The E2E tests miss this because the fixtures put a
one-sentence lead before a 2 or 3-row table.

Tables over 10,000 chars (400 rows x 4 cols): `split_long` splits them per row, then `blocks()` regroups the rows. Only the first passage keeps the header (42 rows readable). The other 9 passages
are headerless pipe rows: no table and no `unreadable`, so rules do not fire there, the same as main. That is acceptable for now, but it is the same root cause.

**Fix (pick one, test through chunk_pages):** (a) in `parse_worker`, emit a long table as several pipe tables of whole rows, each
at most about 350 whitespace tokens, each repeating the header and separator, separated by a blank line. This also replaces the per-row `split_long` for
tables over 10,000 chars. And/or (b) in `chunking.py`, keep a pipe-led block whole: no `looks_like_heading` on lines that start with `|`, and
split it only at row boundaries, repeating the header. With (a) alone, the header still becomes an `h` unit, so C2.1 also needs a change in chunking.

### C3. Tender-pack extraction: question rows are no longer delimited, so a demo pack gets a false limit_mismatch
This also changes tender packs, not only evidence. All 12 demo packs are `.docx`, with 7 to 18 tables each, and their question tables move to the new format.
`extract._NEXT_QUESTION` (`\n\s*(?:q...)?\d+...`) and the "own block ends at a blank line" logic in `_locate` relied on the old
`2.3 | Explain ... | 3% | 400 words` rows, each its own blank-line block. Now rows start with `|` and are separated by a single newline,
so a question's window runs on into the next question's row.

Probe: `check_item` on the held-out key items (eval/keys, 8 packs, 219 items, 189 located by quote in both renderings):
`flag_old=4, flag_new=5`. The one difference: **S01 2.3** (true limit 400). On main, `stated=None` and there are no flags. On the branch,
`stated=100` and `['limit_mismatch']`. The window now includes row 2.4: "no more than 100 words of supporting statement".
`quote_ok` found the same items in both (189/189), so quote verification is unaffected.

**Fix:** make extraction row-aware. Allow an optional leading `|` in `_NEXT_QUESTION` (`\n\s*\|?\s*(?:q(?:uestion)?\s*)?\d+...`), and treat a
newline followed by `|` as the end of a question's own block. Re-run `test_tender_extract.py` and `test_tender_eval.py`, and add an S01 2.3 regression test.

## Checked and fine

- **Round trip on simple tables:** `pt.read`, `planclaims._tables` (the same reader) and the chunked form parse header/body correctly, including the empty cell
  (`| Parks visits |  | 5,400 |`) and capitalised body labels that chunk_pages turns into heading units (`Home Visits`, `Day Care Places`).
- **Vertical merges:** python-docx yields the root cell for `vMerge=continue`, so the label repeats in each row (`| Libraries | 2022 | 5,900 |`)
  and the table is readable. Good.
- **Pipe escaping:** `A|B` becomes `A/B` and reads as one cell. **Newlines and tabs** become spaces. **Single-row tables** have no separator, and **one-column tables** read.
- **Quote matching on short model-style quotes** (`Parks visits | 5,400`, `| Parks visits |  | 5,400 |`, `Cyber Essentials Plus | Held`, ...): the
  same verdict on main and the branch for all 10 probes. `_ROW_SPLIT` (`\|\s*\|`) now also splits at an empty cell, but none of the probes changed because of it.
- **Stored data:** nothing re-parses existing `EvidenceItem`/`DocumentPage` rows (`ingest.parse_upload` is called only from the upload route,
  `routes/tender.py:201`), so stored text stays in the old format until the file is uploaded again. Old and new formats will coexist; that is fine, the readers handle both.
- **Sandbox and performance:** no new imports (only `clean`, already in the worker), no new resource use. A 1000x10 table parses in 0.42 s on the branch vs 0.37 s on main,
  and 200x60 in 0.42 s vs 0.43 s. The sandboxed worker takes 0.52 to 0.54 s, far under `MAX_CPU_SECONDS = 15`.
- **Quota:** the counting code is unchanged. Character counts grow about 2 to 3% (demo packs: S01 30,062 -> 30,857 chars, piece counts unchanged
  on all 12), so a file right at the page cap may now count one page more. This is acceptable; mention it in the build note.

## Suggestions (not blocking)

1. Nested tables: `cell.text` leaves out a nested table's text, so `in1`/`in2` in my probe were dropped. This was the same on main, but the build note says nested tables are "read as flat text"; they are dropped.
2. Case C (plan column, capitalised label): INVENT "We provided 44 day care places in 2022/23." (the plan column) **exports** on both main and the branch,
   while the "home visits" twin blocks. That is a planclaims vocabulary gap, not caused by this change. Log it as a follow-up.
3. The E2E fixtures are all 2 or 3-row tables after a one-line lead. Add a long-lead, a 40+ row and a merged-cell fixture so C1 and C2 stay covered.
4. In `test_merged_cell_written_once_not_by_text`, the expected string is an unreadable table. After C1, the expectation should keep the grid width.

## Required before PASS
1. C1: keep the grid width (merged spans, gridBefore/After) and treat a full-width title row as a caption. Add tests.
2. C2: no table split mid-row or separated from its header by `chunk_pages`. Add tests with a long lead and a 40+ row table.
3. C3: extraction windows stop at the next question row in pipe tables. Add an S01 2.3 regression test.
4. Re-run the full suite and the honest-twin sets (t361, t362, t363). Report the honest-export counts on the merged, long and long-lead fixtures, main vs branch.

---

# Re-check 1 (round 2: code b748e327, NEXT note ad7f0211)

Run in a fresh worktree of `origin/p/sme-council-tender-drafting/T-363` at `ad7f0211` (not the shared clone). I re-ran the round-1 probes unchanged,
except that the chunk_pages input now passes the parser's page dicts whole, so the new `tables` flag reaches chunk_pages as it does on the upload path
(`routes/tender.py:240`, `chunk_pages(parsed.pages)`).

## Verdict: PASS

C1, C2 and C3 are fixed. The new tests and my probes found no honest-claim regressions.

## Evidence

**Related tests:** `pytest -q -n 8 -o addopts=""` on the 30 test files that mention docx / parse_worker / upload / chunk_pages / pipetable /
trendclaims / extract / evidence-map, plus `test_tender_planclaims_t362*.py`: **2234 passed, 15 skipped, 1 xfailed, 0 failed** (74 s). The builder's full suite on b748e327:
12828 pass, 0 fail.

**C1, merged cells and gridBefore** (main vs branch, same .docx bytes, parse -> chunk_pages -> apply_rules):

| Case | Honest exported, main / branch | Invented blocked, main / branch |
|---|---|---|
| A: merged `n/a` body cell | 2/2 / 2/2 (round 1: 0/2) | 0/1 / 1/1 |
| B: full-width title row (now a caption line) | 2/2 / 2/2 (round 1: 0/2) | 0/1 / 1/1 |
| F: two-level group header | 1/1 / 1/1 (round 1: 0/1) | 0/1 / 0/1 (the years are in a body row, so the rules do not fire: fail open, same as main) |
| gridBefore=2 row (`\|  \|  \| 610 \| 640 \|`) | 1/1 / 1/1 (round 1: 0/1) | 0/1 / 1/1 |
| **Total** | **6/6 / 6/6** | **0/4 / 3/4** |

Case G (merged trailing cell) blocks all three claims on both main and the branch, for a reason unrelated to the parser. The table now reads (`tables=1`).

**C2, chunking:** no table is cut mid-row or separated from its header, and every passage reads:
- 44 rows: 2 passages, tables (4 cols, 34 rows) + (4, 10). 60 rows: (4, 34) + (4, 26).
- 400 rows: 13 passages, each a readable 34-row table, with the header repeated through `split_table` and then `_table_groups`.
- 110-word lead + 32 rows: `[lead]`, `[header + 32 rows]`; the header is no longer a heading unit.

Honest row-quote claims: 60 rows, 5/5 exported on main and 5/5 on the branch (round 1: 2/5). Long lead + 32 rows, 2/2 and 2/2 (round 1: 0/2).

Plan-as-delivered twins on long tables with unique labels (branch): 50 rows, honest 10/10 exported and invented 7/10 blocked; long lead + 32 rows, 7/7 and 6/7.
The 4 misses are rows whose plan figure (90, 95, 100) also appears as an outturn figure in another row of the same passage. The same claims block on a 2-row table,
so this is planclaims' figure-anywhere design, not the parser. On main the plan rule never fires on DOCX tables (round 1: 0/3 in the builder's E2E).

**C3, extraction:** `check_item` on the held-out key items (8 packs with keys, 219 items, 189 found by quote in both versions): flags main 4 / branch **4**
(round 1: 5). `stated_word_limit` differs on **0** items, and S01 2.3 is back to `stated=None` with no flag. The other 4 demo packs
(S04, S08, S11, S12) have no key file, so their parse was only compared on piece counts: unchanged on all 12 packs, characters +2 to 3%.

**The `tables` flag** is set only by `parse_worker._flag_tables`, called only from `parse_docx`. The kind is sniffed server-side from the bytes (`ingest.sniff`),
and `parse_txt`/`parse_pdf` build their page dicts themselves, so an upload cannot inject the key:
- a .txt holding a pipe table: `kind=txt`, flag `[None, None, None]`;
- a .txt starting with `{"text":"x","tables":true}`: same, and chunking is identical to main.

**md/txt chunking unchanged:** I ran main's `chunking.py` and the branch's on all 33 `demo-data/evidence` .md/.txt files, both on the raw text and through
`ingest.parse_upload`. Results were **66/66 identical** (heading, text, pages). The sealed evidence-map and eval tests are in the 2234 green tests above.

**Quote probes** (10 model-style short quotes): the same verdict on main and the branch.

## Follow-ups (not blocking, for the board)
1. `_flag_tables` flags any DOCX page with a line starting with `|`, including a typed paragraph such as "| Note". That line is then kept whole instead of being heading-checked. Harmless, but it could be keyed on table origin instead.
2. Two-level headers (case F) are read with the years in a body row, so the rules do not fire (fail open). This is a possible future reader improvement.
3. Known since round 1: `|` becomes `/` in cells, nested-table text is dropped, and the planclaims vocabulary and repeated-figure gaps (the "44 day care places" claim, plus the figure-overlap misses above).
4. Before merging, run the full suite on the exact merged tree, as NEXT-T-363 says.
