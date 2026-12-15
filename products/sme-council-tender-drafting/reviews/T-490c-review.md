# Review: p/sme-council-tender-drafting/T-490c (head e8f1507d) vs origin/main (b9763de9)

**Verdict: CHANGES**

## Summary
The diff (claimcheck.py +41/-11, new test file, build note) adds (a) B-488-3 support-side readings: "mn/mln/Mio" as million for a pound
figure, and space-grouped pound figures ("£12 500" -> £12,500) joined in `fact_tokens`; (b) B-488-4 extra-figure readings: more units
(mn, mln, Mio, MM, millions, thousand), the separators `·`, `_`, U+066C, "5 ,000" and "5e6". Part (b) only adds blocks and is sound.
Part (a) mostly works, but the join decision for the space-grouped figure looks at what follows **inside the evidence quote**, so a
truncated quote ending at the figure turns "£12 500 units" into £12,500 even when the passage says otherwise. An invented figure that
main blocked now exports.

## Evidence
- `python3 -m pytest -q -p no:cacheprovider tests/test_tender_claimcheck_t490c.py` (in wt490c): all passed (69 tests).
- Main copy: `git worktree add --detach <scratch>/wtmain490 origin/main`. Probe: `scratchpad/probe490/probe.py` runs
  `cc.apply_rules` + `cc.blocking` on both trees over 3 case files (52 + 25 + 6 cases).
- Full suite not run by me (caller is running it in wt490c).

## Critical issues
1. **Truncated quote defeats the join guard (invented figure exports).** `claimcheck.py` `_SPACE_GROUPED_GBP` / `_join_space_groups`
   (new, about line 341-346) is applied in `fact_tokens`, which also reads the evidence quote. The lookahead accepts `\s*$`, so when
   the model's quote stops right after the figure, the join happens no matter what the passage says next.

   | claim | passage | evidence_quote | main | branch |
   |---|---|---|---|---|
   | contract value £12,500 | "Price £12 500 units sold." | "Price £12 500" | block | **EXPORT** |
   | contract value £12,500 | "...was £12 500 staff hours." | "contract value was £12 500" | block | **EXPORT** |
   | contract value £1,000 | "Cost £1 000 staff." | "Cost £1 000" | block | **EXPORT** |
   | contract value £12,500 | "Price £12 500 units sold." | "Price £12 500 units sold" | block | block |

   Why it matters: this is the case the build note says stays blocked ("£12 500 staff is NOT joined"), and the quote is written by the
   model that is under check, so the gate depends on the model's own choice of where to stop. Fix: decide the join from the passage,
   not the quote. For example, join in the passage text first, find the quote in the (joined) passage, and only count a joined figure
   from the quote if the passage at that position was joined too; or drop `\s*$` as a terminator when reading a quote and judge an
   end-of-quote figure by the passage's trailing text. Add the four rows above as tests.

## Grid: support side (claim "Our annual contract value was <claim> [E-1].", quote = passage text)
`**` = verdict changed. All other changes than issue 1 go the intended way (honest forms now export, or a reading got stricter).

| | claim | evidence | main | branch |
|---|---|---|---|---|
| ** | £12,500 | £12 500. | block | EXPORT |
| ** | £12,500 | £12 500, 300 staff. | block | EXPORT |
| | £12,500 | £12 500 staff. | block | block |
| ** | £1,000 | £1 000 in 2024. | block | EXPORT |
| | £12,500 | £1 000 in 2024. | block | block |
| ** | £12,500 | \| £12 500 \| 2024 \| | block | EXPORT |
| | £12,500 | £12\n500 / £12\t500 | block | block |
| ** | £12,500 | £12 NBSP / thin / narrow-NBSP 500 | block | EXPORT |
| | £12,500 | £12 500 000. | block | block |
| ** | £12,500,000 | £12 500 000. | block | EXPORT |
| | £12,500 | £12 5000. / £12 500.50 / £12 500 1 000 / £12 500,000 / £12 500.000 | block | block |
| ** | £12 | £12 500. | EXPORT | block (stricter) |
| | £500 | £12 500. | block | block |
| | £12,600 | £12 500 and 600 others. | block | block |
| ** | £12,500 | £12 500 per day / to £13 000 / ) | block | EXPORT |
| | £12,500 / £12,500k / £12,500,000 | £12 500k / £12 500m | block | block |
| | £300 | £1 250, 300 staff. | block | block |
| ** | £5m, £5,000,000, £5.5m | £5 mn / £5mn / £5 mln / £5 Mio / Mn / MN / mio | block | EXPORT |
| | £50m | £5 mn. | block | block |
| | £5m | £5 MM / £5 mnemonic / £5 MMR / bare "5 mn" / £5 millions | block | block |
| | £5,000 | £5 mn. | block | block |
| ** | £5 | £5 mn. | EXPORT | block (stricter) |

## Grid: extra-figure check (claim "public liability ... £5m [E-1]", passage "... of £5m<tail>")

| | tail | main | branch |
|---|---|---|---|
| ** | (excess £5 mn) / (excess £5 Mio) / (excess £5 MM) / (excess £5e6) / (excess £5 ,000,000) | EXPORT | block |
| | (excess £50 mn) / (aggregate £5 mn) | EXPORT | EXPORT |
| | (excess £5 m) / (excess £5 000 000) / (panel 5 mm) | block | block |
| ** | claim £5,000: (excess £5 thousand) / (excess £5 ,000) | EXPORT | block |
| ** | claim £5: (excess £5 mn) | block | EXPORT (correct: £5m is not £5) |

No extra-figure row loosens in a way that lets an invented figure through.

## Suggestions (non-blocking)
- "(panel 5 mm)" with a £5m claim blocks (millimetres read as MM = million). Already so on main via "m"; fail-closed, acceptable, but
  worth a comment/test.
- The joining-word list includes "of" and "to": "£12 500 of 600" joins. Low risk, but "of" is the word most likely to sit between
  two separate quantities; consider dropping it.
- `_SPACE_GROUPED_GBP` is one long line; a verbose (`re.X`) pattern with comments would be easier to review.
- `_UNIT_MULT` has "millions" but `_SCALE` (support side) does not, so "£5 millions" is blocked on support yet read on the extra-figure
  side. Consistent with fail-closed; note it in the build note.
# T-490c review: re-check 1 (head 4adaac53)

## Re-check 1

**Verdict: CHANGES**

### Evidence
- `tests/test_tender_claimcheck_t490c.py` in wt490c at 4adaac53: all passed. Full suite not run by me (caller's run in progress).
- Probe: `scratchpad/probe490/probe.py` (apply_rules + blocking) on main (b9763de9) and 4adaac53. 83 original rows (cases, cases2, cases3)
  plus 19 new quote-truncation rows (cases4). Raw output: `scratchpad/probe490/*.r1`.

### Original leak rows: fixed
| passage | quote | claim | main | e8f1507d | 4adaac53 |
|---|---|---|---|---|---|
| Price £12 500 units sold. | Price £12 500 | £12,500 | block | EXPORT | block |
| ...was £12 500 staff hours. | contract value was £12 500 | £12,500 | block | EXPORT | block |
| Cost £1 000 staff. | Cost £1 000 | £1,000 | block | EXPORT | block |
| ...was £12 500 of 600. | (full) | £12,500 | block | EXPORT | block |
| Price £12 500\nunits sold. / NBSP variant | Price £12 500 | £12,500 | block | n/a | block |

### New blocking finding: a punctuation mark the model adds to the quote still joins
The quote-in-passage check tolerates a trailing "." or "," that is not in the passage. The join then sees that punctuation as the end of
the figure.

| passage | quote | claim | main | 4adaac53 |
|---|---|---|---|---|
| Price £12 500 units sold. | Price £12 500. | £12,500 | block | **EXPORT** |
| Price £12 500 units sold. | Price £12 500, | £12,500 | block | **EXPORT** |

This is the same leak as before: the model under check decides where the quote ends. Fix: decide the join from the passage, not the
quote. For example, join the passage, find the quote in it, and only count a joined figure from the quote if the same span in the passage
was joined. Or strip trailing punctuation from the quote before `fact_tokens`, and never join on punctuation that is the last character
of the quote. Add both rows above as must-block tests.

### Other changes from main (intended or acceptable)
- Exports where the passage really has the joining punctuation or word: "£12 500, 300 staff", "£12 500 and 600 others",
  "£12 500 per day", "£12 500 to £13 000", "| £12 500 |", "£12 500)", "£12 500 for 3 years", "£1 000 in 2024".
  "Price £12 500 and 300 units" with quote "Price £12 500 and" exports. That reading is ambiguous but plausible. Non-blocking.
- "£5 mn/mln/Mio/Mn/MN" support exports; £50m vs "£5 mn", mnemonic, MMR, MM and bare "5 mn" still block. Unchanged from the first review.
- Extra-figure rows: the same as the first review (only adds blocks, plus a correct export for claim £5 vs "(excess £5 mn)").
- Fail-closed cost (non-blocking but worth knowing): an honest "£12 500." passage with the usual quote that leaves out the final "."
  now blocks again (as on main), as do the NBSP, thin-space and "£12 500 000" forms when the quote ends at the figure. Most model quotes
  leave out the full stop, so a fix that decides the join from the passage would also bring back most of B-488-3's intended benefit.
