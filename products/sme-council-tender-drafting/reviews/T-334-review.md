# T-334 review: quote row width cap (branch p/sme-council-tender-drafting/T-334, head 82c5add6)

Reviewer: reviewer agent. Diff: `git diff origin/main...82c5add6` (claimcheck.py +11, new test file +31, build/NEXT notes).

## Verdict: PASS

The cap can only add blocks, and on the attack grids it changes no verdict. The 7000-cell case it targets goes from 32 s and exporting to 0.03 s and blocked. The slow paths that are left already exist on main. The T-328 10 s guard bounds them, and they fail closed. They are follow-up suggestions, not blockers for this branch.

## Correctness (bar 1)

- **Placement.** `quote_row_too_wide` is a new `elif` in the `verdict == "supported"` chain of `apply_rules` (claimcheck.py:3735). It sits right after rule 2 (the quote is in the cited passages) and before rule 3 (`negated_by_evidence`) and every per-cell scan. The branch only ever sets `unsupported`/`rule`. Rules 5, 4 and 2 are earlier and unchanged. Only claims that would otherwise have reached the later checks are affected, and those are all checks that can only block. After the chain, the one rewrite is the opinion relabel (`unc_ops`, lines 3801-3878). It applies only to uncovered sentences, never to a cited `unsupported` claim. **The cap cannot make a claim export.**
- **Walrus variable.** `evidence :=` is bound in the rule-3 condition. When the cap fires, that condition is never evaluated. I checked every later use of `evidence` (figures_supported, names_missing, added_purpose_missing, purpose_phrase_missing). All of them are in later `elif` conditions of the same chain, so none is reached after the cap fires. No NameError and no stale value from an earlier loop iteration.
- **Splitting.**
  - Rows: `_ROW_SPLIT` (`\|\s*\||\n+`) is the same splitter that `quote_cell_row` and the row helpers use.
  - Cells: `_CELL_SPLIT` (`[|\t]`) is the same set as the `re.split(r"[|\t]", row)` in `quote_cell_row`, so pipes and tabs both count.
  - Escaped pipes: `\|` is split as a cell boundary here, and everywhere else in the module too (no splitter honours the escape). The cap therefore reads cells the same way as the scans it protects.
- **Boundary (minor).** The cap counts raw split pieces, including the empty pieces before a leading `|` and after a trailing `|`. Measured on the branch:
  - `"| a "*n + "|"` (outer pipes) is flagged from n = 63.
  - `" | ".join(["a"]*n)` (no outer pipes) is flagged from n = 65.
  - The reason text says "more than 64 cells". Both directions over-block, so this is safe, but the message and test should match the real threshold (S2).

## Differential (bar 2)

Branch app vs main app (extracted with `git archive origin/main`), each script run with `python -I <script> <backend dir>`:

| Grid | Rows | Verdict differences |
|---|---|---|
| reviews/T-293e-attack.py | 187 | 0 |
| reviews/T-293d-attack.py | 38 | 0 |
| reviews/T-293d-attack-r1..r10.py | 856 | 0 |
| reviews/T-317c-attack.py | 27 W rows + T timing rows | 0 (the only lines that differ are timings, every T row BLOCK on both) |

- **Invented-row flips (block to export): 0.**
- **Honest-row flips (export to block): 0** across 1100+ rows. No quote in any grid has a row wider than 62 cells.
- **Known limit, by construction.** An honest quote of a 70-column header row (`| Service | W0 | ... | W69 |`) exports on main and blocks on the branch. This is the intended over-block from T-334-build.md. Real tender tables (pricing schedules, KPI tables, a 52-week calendar with a label column) are under the cap. A quote of a full 53+ week row with outer pipes and extra columns could reach it.

## Tests (bar 3)

- `test_7000_cell_rows_block_fast`: meaningful. On main this input takes 32 s and exports, so the test fails on main and passes on the branch. It asserts both the block and the time.
- `test_row_width_cap_boundary`: weak. 60 vs 70 does not pin the real threshold (63 with outer pipes, see Boundary).
- `test_honest_table_claim_still_supported`: a good guard against the cap over-firing on a normal two-row table.
- Full suite: started on this tree (`python -m pytest -q -n 4 -o addopts="" -p no:cacheprovider`, local Postgres 16). At the 18-minute time box it was at about 32% with **0 failures**. The run is slow on this box, so the full result is not available. The builder had also run only `-k claimcheck` and the new file (NEXT-T-334.md item 1). **The full green suite must still be confirmed before merge**, as the merge rule requires.

## Critical issues

None.

## Suggestions (follow-up task, not blocking)

**S1. The quadratic loop in `quote_cell_row` is still reachable on the branch through the passage side.** The loop runs over *passage* row cells and stops only when `joined` reaches `len(frags[0])`. A long quote whose rows are all narrow (so the cap does not fire), cited against a passage with a very wide row, still loops for every start cell. Measured on the branch:
- P1: a 1500-word prose quote and a 6000-cell row elsewhere in the same passage took **12.5 s** (exports, honest-looking claim).
- P2: 400 narrow quote rows and a 6000-cell passage row took **8.8 s**.

On main, the same shape at 2000 cells takes about 1 s, so this is not a regression. The T-328 10 s per-draft guard (`apply_rules_guarded`) bounds it and fails closed. Passages are the tenant's own documents, so the impact is a slower, blocked draft, not a bypass.

Linear fix inside `quote_cell_row`: skip a row whose whole joined text is shorter than `frags[0]`, because no run in it can equal the quote. Also cap passage-row cells the same way, or break the `j` loop once `joined` is longer than the quote (the `>=` break already exists; the missing piece is the whole-row length pre-check). Add P1 and P2 as timing tests.

**S2. Make the threshold and message agree.** Either count non-empty cells (`[c for c in ... if c.strip()]`, like `quote_cell_row`) so that "more than 64 cells" is literally true, or say "about 64". Then pin the boundary in the test at 64 and 65 (both pipe styles) instead of 60 and 70.

**S3. Make test 1 check the reason.** Assert that the T-334 reason is the one that fired, so a future rule that blocks first cannot hide a regression in the cap.

## Evidence files

- Probe used for S1 and the boundary: scratchpad `probe.py`. Its inputs are described above and can be rebuilt from this description.
- Attack outputs: identical JSON or text on both trees, except T-317c timings.
