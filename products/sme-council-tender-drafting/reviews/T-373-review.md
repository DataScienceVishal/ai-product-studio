# T-373 review (C1: abbreviation-aware backing split)

Reviewer gate. Branch `p/sme-council-tender-drafting/T-373` at `63c3b56f`, diff against `origin/main` (`7c89196a`, merge base `cb5654c4`; main has no app changes since the base). Main and the branch each ran in their own git worktree. The rules ran alone with `now_year` pinned to 2026, through `tests.test_tender_planclaims_t361._run` / `_flat` and `chunk_pages`. Every probe below is my own wording, in a new domain (parks and tree planting). None are builder twins or sealed text.

## Verdict: CHANGES

The honest fix works: 10 of my 14 honest probes go from eBB to eee, with 0 honest regressions and 0 harness flips. The problem is the noun-prefix route. It lets invented figures export in flat and chunk_pages form: **22 of 27 invented probes flip block->export (44 form flips)**. Seven of them are the same-sentence residual that main also exports. **The other 15 (30 form flips) are new classes that main blocks**, including plain-wording equivalents. The build note says "the only relaxation is abbreviation-joined sentences with a matching noun". That is literally true, but the joined sentence is much wider than intended, and the plan/actual check does not see the join.

## Critical issues

**C1. Plan wording is hidden behind the abbreviation, so a plan figure exports as an actual (`planclaims.py:142` vs `:450`).**
`_occurrences` still splits naively at `:142`. The figure's kind (`_kind_before_after`) is therefore computed on the piece after "approx."/"c."/"i.e.", which no longer holds "plan"/"will be". Meanwhile `_backed_elsewhere` now accepts the joined sentence as backing. Claim "We ran 342 tree planting events in 2023/24." (342 is the 2023/24 *plan* cell, table unreadable):
| id | prose | main | branch |
|---|---|---|---|
| I25 | In 2023/24, i.e. next year, we plan to hold approx. 342 tree planting events. | BBB | **Bee** |
| I25e (same, no abbreviations) | In 2023/24, next year, we plan to hold about 342 tree planting events. | BBB | BBB |
| I26 | Our 2023/24 budget, i.e. the plan, targets c. 342 tree planting events. | BBB | **Bee** |
| I10f | In 2023/24 there will be c. 342 planting days. | BBB | **Bee** |
| I10 | In 2023/24, i.e. next year, there will be c. 342 planting days. | BBB | **Bee** |

The prose literally says this is the plan, and the plan-as-actual claim still exports. Main blocks the abbreviation-free equivalent, so this is not the same-sentence residual.
Fix: use one sentence model everywhere. Use `_sentences` in `_occurrences` (`:142`) and compute the kind on the joined sentence with offsets mapped into it. Or, at minimum, have `_backed_elsewhere` refuse a joined-sentence backing whose `_kind_before_after` on the joined sentence is "plan" when the claim is past-tense. Then re-run the T-351 harness, because `:142` feeds the plan-as-actual rule.

**C2. Abbreviations that really end a sentence join two sentences, which reopens the T-367 F1 cross-sentence class (`planclaims.py:412-413`).**
The join list is case-insensitive and includes single letters and words that often end sentences: `c`, `p`, `v` (Schedule C., Grade C., Annex P.), `no` ("the answer is no."), and the month names ("approved in Jan."). Every one of these exports in flat and chunk_pages (main BBB, branch Bee):
- I1 "Our 2023/24 programme is set out in Schedule C. 342 tree planting events were held back in 2015."
- I2 "The 2023/24 bid scored a grade C. 342 trees were planted by a neighbouring council."
- I3 "The 2023/24 plan was not funded, so the answer is no. 342 tree events were cut in 2016."
- I4 "The 2023/24 plan was approved in Jan. 342 tree planting events were held in 2019/20."
- I15 "The 2023/24 plan is ready; see Annex P. 342 tree planting events were held in 2017."
- I18 "The 2023/24 plan starts in Sept. 342 tree planting events were logged in 2014."

Fix: match `c`, `p` and `v` lowercase only (circa and page are written lowercase; "C."/"P." are labels). Drop months from the join list: a figure after a month is a year, which `_figs` ignores anyway. Do not join on `no.` unless a digit follows, and see C3 for that case.

**C3. Reference numbers back the claim (`planclaims.py:428-431`, `:450`).**
After No./p./Ref./Fig., the figure *is* the reference. The noun after it is often a title word that matches the claim:
- I5 "Our 2023/24 plan is in cabinet report No. 342 Tree Strategy." (I5e without "No." blocks on main)
- I24 claim 2022/23: "Our 2022/23 report is on p. 342 Tree Planting Review."
- I7 "...filed under Ref. 342 Tree Works.", I8 "...map is Fig. 342 planting zones."

All are BBB on main and Bee on the branch. The builder's B2 only survives because ")" follows the figure.
Fix: in the cross-join route, a figure directly preceded by a reference abbreviation (`no|nos|p|pp|para|paras|fig|figs|ref|refs|sec|vol|ch|v|vs`) never backs.

**C4 (minor). Per-piece `_figs` resets the 200-figure cap.**
I19 has 205 numbers, then "approx. 342 tree planting events". It exports on the branch. The abbreviation-free equivalent I19e blocks on main because 342 falls past the cap. This is a fail-open edge, and C2/C3 do not fix it. Fix: count figures across the joined sentence, or stop after 200 in total.

## Same-class residuals (main exports the abbreviation-free equivalent; acceptable)
I6 (p. 342 tree … / "page 342 tree" exports on main), I9 (approx. 342 trees died), I11 (eventgoers), I16 (i.e. theirs had 342), I17 (342 over the season, stopword noun "over"), I22 (Smith v. 342 Tree Holdings), I23 (vs. approx. 342 … planned for next year). All of these flip only because the same-sentence rule ignores semantics. Note that the 4-letter prefix also matches claim stopwords ("over", "with", "from", "year"); I17 shows this. Consider ignoring a stopword list in `words`.

## What holds
- **Honest:** of 14 probes, H1-H6, H8, H9, H11 and H14 go eBB -> eee (20 form fixes). H7 and H10 (controls) stay eee. H12 ("approx. 318 (tree …)") and H13 ("318 such events") still block, which is fail-closed. **0 honest regressions.** The superset argument is sound: a piece that backed on main still backs, because `_holds_period` is set-based and the joined sentence contains the piece.
- **Fail-closed cases that hold:** I12 (tonnes), I13 (etc.), I14 (Approx. starts a new sentence), I20 (210 figures before 342 in one piece), I21 (Dept. not listed): BBB on both.
- **T-351 harness:** 21 scripts x {kept, flat} x {main, branch}, 42 pairs, **4,950 calls: 0 block->export, 0 export->block.**
- **t373 tests on main:** 12 failed, 26 passed of 38. The failures are A1-A4 and A6 in flat and chunk_pages, plus the two `_sentences` unit tests. A5 passes on main as a control. This matches the build note. On the branch: 38 passed. The t361 and t367 files give 172 passed.
- **Performance / regex:** flat passages of 140k-280k chars (20k "approx." chain, 20k "a c. b", 20k "x." pieces) take 0.013-0.031 s on the branch, against 0.018-0.031 s on main. No catastrophic backtracking.

## Suggestions
- S1. Add C1-C4 probes (I25, I26, I1, I3, I5, I19 style) as INV twins in the t373 file. All current INV cases put a non-claim noun after the figure or a ")" after it, so the tests never exercise a matching noun.
- S2. The `span` default `""` in `_backed_elsewhere` silently disables the noun route if a future caller omits it. Make it required.

## Commands
```
git worktree add <scratch>/wt-main origin/main ; git worktree add <scratch>/wt-br 63c3b56f
.venv/bin/python -I <scratch>/probe/run.py <backend>   # H1-H14, I1-I22 x raw/flat/chunk_pages + perf, main vs branch
.venv/bin/python -I <scratch>/probe/eq.py <backend>    # abbreviation-free equivalents, I23-I26, I10f
(cd <backend> && python -I reviews/T-351-compare.py <backend> --child <script> {kept,flat} out.json)   # 21 scripts x 2 modes x 2 backends
python -m pytest -o addopts="" -q tests/test_tender_planclaims_t373.py   # on main (file copied in) and branch
```
I did not run the full suite (per brief).
