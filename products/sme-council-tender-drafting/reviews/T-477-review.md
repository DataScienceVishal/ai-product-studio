# T-477 review: slice 1 (T-298 review S1, S2, S4: restatement allow-list, sign-less value check, strict xfails)

Branch `p/sme-council-tender-drafting/T-477`, head ff638c0c. Tested as a local merge with today's main (a65ffbad): scratch worktree,
merge commit 61183318 (clean, not pushed; it only adds a state/BOARD.md line, product code equals the branch). "main" below means a
`git archive` of a65ffbad (claimcheck.py byte-identical to origin/main). "branch" means the merged tree. Reviewer: `reviewer` (opus).
Offline only, no paid calls.

**Verdict: CHANGES.** The S2 value check and the strict-xfail rework are correct. The S1b loosening (the only way this change can
add exports) lets invented tails through that main blocks. `_RESTATE_END` treats a full stop, a cell bar or the end of the text as
a "clean end" even when the restatement bracket has not closed yet, so whatever comes after it is never checked. That breaks the
convergence rule (state/DECISIONS.md run dcd5: 0 new invented exports).

## Summary

- `_same_fig_other_role` (claimcheck.py:1096) is only reached from the strict branch of `_bound_cover` (claimcheck.py:1151), after
  `_STRICT_GAP` and `_STRICT_AFTER` have passed. Returning False there can only turn a main block into an export when the word is
  on `_RESTATE_W` and `_RESTATE_END` matches. This is the only loosening, as the build note says.
- The S2 numeric comparison works: `Decimal(number) * unit` against the claim's `_fig_key` value. Decimals, commas and unit case
  are handled. `(excess 5.00m)`, `(excess 0.005bn)`, `(excess 5,000,000)`, `(excess 5000k)` and `(excess 5MILLION)` now block
  (main 1, branch 0). Different values still export: `(excess 4.99m)`, `(excess 5.5m)`, `(excess £5,000,001)`, `(excess 5k)`.
  No false blocks were found on different values. `InvalidOperation` and the `_UNIT_MULT` lookup cannot raise on what the regex
  captures.
- Strict xfails are honest. All 13 `KNOWN_LEAKS` rows export on main **and** on the branch (probed: 13/13 = 1 on both), so they
  are pre-existing leaks and none is a new one. The 5 `FAIL_CLOSED_HONEST` rows block on both. Test file: 94 passed, 13 xfailed.

## Critical issues

**C1. `_RESTATE_END` accepts a clause end inside the still-open restatement bracket** (claimcheck.py:1093, used at :1099).

```python
_RESTATE_END = re.compile(r"\s*(?:[)\]]\s*)?(?:$|\.(?!\w)|\|)")
```

The closing bracket is optional, and `\.(?!\w)` accepts a `.` followed by `)`. So in `(cover £5m.) excess.` the regex matches `.`
(the next character is `)`, not a word character), and nothing after it is checked. The same thing happens with `|`, a line
break or `$`, all before the bracket closes. Main blocks every one of these because of the same-figure value check. Main also
blocks the matching figure-free tail: `(aggregate.) excess.` = 0 and `(per claim.) excess.` = 0 on main. So this is a new class,
not one that main already accepts.

Hand probes (claim "We have public liability insurance with a limit of indemnity of £5m [E-1].", quote "public liability insurance",
passage "We hold public liability insurance of £5m<tail>"; 1 = exported):

| Tail | main | branch | Reading |
|---|---|---|---|
| `(cover £5m.) excess.` | 0 | **1** | invented, new export |
| `(cover £5m.)excess` | 0 | **1** | invented, new export |
| `(aggregate £5m.) not held.` | 0 | **1** | invented (modality), new export |
| `(cover £5m.) (excess).` | 0 | **1** | invented, new export |
| `(cover £5m | excess).` / `(cover £5m| excess].` | 0 | **1** | invented, new export |
| `(cover £5m\nexcess).` / `(cover £5m\n excess].` | 0 | **1** | invented, new export |
| `(cover £5m. pending).` | 0 | **1** | invented, new export |
| `(cover £5m.).` / `(cover £5m...).` | 0 | 1 | honest-looking, but the same shape |
| `(per claim.) excess.` / `(aggregate.) excess.` (figure-free control) | 0 | 0 | main's bracket rule blocks this shape |

Grid (scratch generator: 8 restatement words (aggregate, total, limit, cover, insured, policy, PL, ELI) x 3 figure spellings
(£5m, 5m, £5 million) x 3 openers x 57 suffixes (modality, brackets, bars, line breaks, tabs, dots, look-alikes, NBSP, CJK
stop) x 2 close modes: 8,169 rows. Main 3,396 exported, branch 3,085.
- 1,379 rows go from 0 to 1. For each one, the figure-free control (`(aggregate<suffix>`, `[aggregate<suffix>`,
  `- aggregate<suffix>`) was run on main. 1,071 of the rows have a control that main exports, so they match what main already
  accepts after a qualifier (for example `)\nexcess`, `)|excess`, `). pending`; these are the existing sentence and cell
  boundaries).
- **308 rows** (22 suffix shapes x 14) have a control that main blocks: `.) excess.`, `.).`, `.)pending.`, `| excess).`,
  `| excess].`, ` |excess).`, `\n excess).`, `\nexcess].`, `. pending).`, `...).`, and similar. Every one has the restatement
  bracket still open when `_RESTATE_END` matches.
- 1,690 rows go from 1 to 0. All of them are sign-less `5m` (the S2 closure) followed by an unclean end, so they fail closed.
- Look-alike letters (`cоver` with a Cyrillic о, `аggregate`) and words off the list (`self-insured`, `uninsured`, `non-cover`)
  are not on `_RESTATE_W`, so they keep blocking. Modality directly after the figure (`(cover £5m pending)`, `- total £5m
  uninsured.`, `(policy £5m expired)`, `(limit £5m excess)` = 1 on both, a pre-existing leak) is not loosened either.
- `(insured £2m)` / `(insured £10m)` export on both. That is pre-existing: the value check only fires on the same value.

Why it matters: the allow-list was meant to export only "word + the cited figure + close + end". As written it exports "word + the
cited figure + `.`/`|`/line end + anything", and the "anything" is the invented qualifier the value check used to stop. The r298
grid and the adv sets do not contain a `.`, `|` or line break before the close bracket, which is why the build note's harness
showed 0.

Fix (one regex, fails closed). If the opener was a bracket, require its close before the end. Do not let a `.` be followed by a
close bracket. For example, pass the opener in and use
`\s*[)\]]\s*(?:$|\.(?!\S)|\|)` for bracket openers and `\s*(?:$|\.(?!\S)|\|)` for dash openers. At minimum,
`\.(?![\w)\]])`, with the bracket required whenever `_AFTER_WORD_FIG` opened one. Add the eight invented rows above to `BLOCK` in
test_tender_claimcheck_t298.py. Then re-run this grid and confirm that every 0-to-1 row's figure-free control exports on main.

## Suggestions

- **S1.** `(excess £5.000.000)` (European thousands) and `(excess 5,0m)` still export on both. This is pre-existing and
  borderline. Note it next to the `$`/`€` borderline.
- **S2.** `_RESTATE_END`'s `$` without `re.M` relies on the passage being split into lines upstream. A one-line comment would
  help the next reader.
- **S3.** The build note says "0 new invented exports on every set", but its sets have no `.`/`|`/line break before a close
  bracket. Add a few such tails to `gen_r298.py` `closes` (for example `".) (excess)."`, `".) excess."`, `" | excess)."`) so
  the harness covers C1 next time.

## Suite (merged tree 61183318, `cd app/backend && python3 -m pytest -o addopts="" -q -n 4`)

**1 failed, 14,810 passed, 73 skipped, 52 xfailed** (14,936 total, 624 s). The one failure is a timing assertion:
`test_tender_claimcheck_t346.py::test_slice_b_adversarial_inputs_are_fast[raw-5000-comparative-repeat]` took 0.577 s against a
0.5 s limit. During the run the machine was also running the reviewer's probe grid, so it was under extra load. Re-run on its
own, `test_slice_b_adversarial_inputs_are_fast` gives **52 passed**. This is treated as a load flake (the same class as the known
t462 timing flake), not a regression. The t462 linear timing test passed under -n 4. Net: 14,811 passed, 73 skipped,
52 xfailed, 0 real failures. This matches the build note's count.

## Evidence

- main a65ffbad, branch ff638c0c, merged tree 61183318 (tree 5784fab5).
- `tests/test_tender_claimcheck_t298.py` on the branch: 94 passed, 13 xfailed.
- Probes run through `apply_rules` with the test file's `exported()` harness, on the main archive and the merged tree.

## Re-check 1 (branch head cedb959d, main = `git archive origin/main`)

**Verdict: PASS.** C1 is fixed. The reviewer's own grid finds no new invented exports against main. The honest restatements export.

What changed: `_RESTATE_END` is split by opener (claimcheck.py lines 1093-1103). After `(`/`[`, a close bracket must come before
`$`/`.`/`|`. After a dash, a `.` may not sit right before `)`/`]`. Since the C1 code commit d6de05cc, the diff to cedb959d touches only the build note,
the NEXT note and `eval/probes/T-477/grid_c1.py`. So the builder's full-suite run on this tree stands (14,817 passed, 73 skipped,
52 xfailed, 0 failed).

Note on the builder's grid: its "independent oracle" is the same regex as the fix, so it is circular. It was not used as evidence here.

### Reviewer grid (new shapes, not the builder's)
Openers: ` (`, ` [`, ` - `, en dash, em dash, `( ` with a space, `(` with no space, figure dash U+2012, minus U+2212, fullwidth `（`, `{`.
Words: cover, aggregate, PL, total, limit, indemnity. Figures: £5m, 5m, £5 million, £5,000,000, £5.0m, £5 m.
94 tails: nested and stray closers (`)).`, `).) excess`, `] ) excess`, `. ) excess`), mixed pairs (`]. excess).`, `] excess].`),
unicode (fullwidth `）`/`．`, CJK `。`, `…`, NBSP, thin space, ZWSP, ZWJ, combining acute, U+2028/2029, VT/FF, CR LF), dashes after the
close, and a second restatement or role figure (`) (excess £5m).`, `) (cover £5m) excess.`, `) | excess £5m)`).
- 37,224 rows, 0 exceptions. main exports 15,506, branch 15,982. 0->1: 2,520. 1->0: 2,044 (fail-closed).
- For every 0->1 row, I ran the figure-free control (same opener + `aggregate` + same tail, the standard from the first review) on
  main. **Main exports 2,520 of 2,520.** Gains whose control main blocks: **0**.
- The three C1 shapes from the first review now block: `(cover £5m.) excess.`, `(cover £5m] excess).` and `(cover £5m.\nexcess).`
  (t298 BLOCK rows).

### Hand probes (main / branch)
| tail after "...insurance of £5m" | main | branch | note |
|---|---|---|---|
| ` (aggregate £5m)` / ` (cover £5m)` / ` (PL £5m)` / ` (total £5m)` | 0 | **1** | honest, exports |
| ` (aggregate £5m).` / ` [cover £5m].` / ` - total £5m.` | 0 | 1 | honest |
| ` (cover £5m.) excess.` | 0 | 0 | C1 closed |
| ` (cover (£5m)) excess.` / ` (cover £5m (excess)).` / ` ((cover £5m) excess).` | 0 | 0 | nested |
| ` (cover £5m) (aggregate £5m) excess.` / ` (cover £5m) - total £5m excess.` / ` - total £5m - excess £5m.` | 0 | 0 | multiple |
| ` (cover £5m） excess.` / ` (cover £5m。) excess.` / ` (cover £5m…) excess` / ` (cover £5m​) excess.` | 0 | 0 | unicode, fail closed |
| ` (cover £5m))) excess.` / ` (cover £5m]].` | 0 | 0 | stray closers |
| ` (cover £5m]. excess).` / ` [cover £5m). excess].` / ` (cover £5m]. pending).` | 0 | 1 | mixed pair; control `(aggregate]. excess).` = 1 on main (see S4) |
| ` - cover £5m. ) excess` / ` - cover £5m.\xa0) excess` | 0 | 1 | control `- aggregate. ) excess` = 1 on main |

### Tests
`tests/test_tender_claimcheck_t298.py` on cedb959d: **100 passed, 13 xfailed** (8.1 s). There is no separate t477 test file.

### Suggestions (not blocking)
- **S4.** `_RESTATE_END_BRACKET` accepts any closer, so `(cover £5m]. excess).` exports. In that row the `(` is still open when the
  `.` comes. Main's own bracket rule (`_STRICT_AFTER`) accepts `(aggregate]` the same way, so this is not new relative to main. Pairing
  the closer with the opener (`(`->`)`, `[`->`]`) in both rules would close it. Add it to the next claimcheck hardening task.
- **S5.** `grid_c1.py`'s oracle copies the fix's regex. Replace it with the figure-free-control-on-main check (as in this re-check),
  so the grid can catch a wrong regex.
- S1 (`£5.000.000`, `5,0m`) is still open from the first review. It is pre-existing.

Evidence: probe scripts are in the reviewer scratchpad (`p.py`, `g2.py`, `s.py`). They call `apply_rules` + `blocking` through the
grid_c1 harness (claim "public liability ... £5m [E-1]", quote "public liability insurance").
