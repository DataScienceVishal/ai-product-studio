# T-477 fix 1 build: C1 (restatement end marker inside the open bracket)

Branch `p/sme-council-tender-drafting/T-477`, merged with origin/main (b245e147). Offline, no paid calls.

## Diff
`app/backend/app/tender/claimcheck.py`: `_RESTATE_END` is split in two and chosen by the opener of the `_AFTER_WORD_FIG` match.
- bracket opener `(` / `[`: `\s*[)\]]\s*(?:$|\.(?!\w)|\|)`. The bracket must close first; a `.`, `|` or line end inside it never counts as a clean end.
- dash opener (`-`, en/em dash): `\s*(?:$|\.(?![\w)\]])|\|)`. No bracket to close; a `.` right before `)`/`]` is not an end.
`tests/test_tender_claimcheck_t298.py`: 6 rows added to `BLOCK` (`(cover £5m.) excess.`, `(cover £5m.) (excess).`, `(aggregate £5m.) not held.`,
`(cover £5m | excess).`, `(cover £5m\nexcess).`, `(cover £5m. pending).`). Honest rows (`(aggregate £5m)`, `(cover £5m)`, `(PL £5m)`, `(total £5m)` etc.)
stay in EXPORT/gain tests and pass. t298 file: 100 passed, 13 xfailed (was 94 passed, 13 xfailed; +6).

## Probes (main = git archive of origin/main, branch = this tree; 0 exceptions on every run)
- New grid `eval/probes/T-477/grid_c1.py` (8 restatement words x 3 figure spellings x 3 openers x 22 bodies x 28 end markers = 44,352 tails; rebuilt from
  the review's description, it includes `.)`, `|`, line breaks, tabs, NBSP, CJK stop, bracket mixes). main exports 18,480, branch 7,833; 0->1: 1,526;
  1->0: 12,173 (sign-less/unclean ends fail closed). **0->1 rows that are not a designed clean restatement: 0** (checked by an oracle independent of the
  claimcheck regexes: bracket opener closes then clause ends; dash opener ends at `.` not before a bracket, `|` or line break). The 1,526 gains are all
  `word + cited figure + clean end`. Note: a first run before the oracle was refined reported figure-free-control "NEW" rows only because
  `(insured)`/`- total` controls are blocked on main for their own reasons; they are the intended honest gains.
- adv4 14,640 probes: invented exp main 2,694 / branch 2,694, NEW 0, honest 2,364/2,364, regressed 0.
- adv6 50,568: border 1,834/1,834, clear 5,441/5,441, honest-cost 41/41, modality 243/243; NEW 0, regressed 0, gained 0.
- adv7 50,160: border 5,586/5,586, clear 9,396/9,396, honest-cost 0/0; NEW 0, regressed 0.
- r298 (gen_r298.py, 453,000 rows, quote = "<cover phrase> insurance"/"cover", unlabelled): main exports 92,983, branch 91,183; 0->1 288 (all are
  `aggregate`/`cover` + a figure + `)`/`]`/`.`/nothing, no second token), 1->0 2,088 (same-value tails after words off the allow-list and unclean ends).
  New invented exports: 0.
- Honest rows lost vs the slice-1 build (ff638c0c): the fix only removes exports whose restatement bracket is open at the end marker; rows like
  `(cover £5m.)` / `(cover £5m...)` alone (listed in the review as "honest-looking, same shape") now fail closed. All 11 honest-restatement rows
  and 288 r298 gains of the slice-1 build with a closed bracket still export. adv sets: 0 regressions.
- Harness scripts are the committed `eval/t294_rereview_harness/{run,an_adv,an6,gen_adv4,6,7}.py` and `eval/probes/T-298/gen_r298.py`
  (r298 probe quote needs the longer phrase "public liability insurance"; with the bare "public liability" every row is "quoted evidence too short").

## Not changed
Review suggestions S1 (`£5.000.000`, `5,0m` still export on main and branch), S2 (comment on `$`: added in code), S3 (gen_r298 closes extension: covered
by grid_c1.py instead).

## Suite (exact tree pushed, `cd app/backend && python3 -m pytest -o addopts="" -q -n 4`)
**14,817 passed, 73 skipped, 52 xfailed, 0 failed** in 614 s (Postgres 16 local).
