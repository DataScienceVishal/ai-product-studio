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

## Re-check 1 (round 2, 63080c87)

**Verdict: CHANGES.** One narrow item remains, with a one-line fix. Everything else holds.

Setup: separate worktrees for `origin/main` (7c89196a; no app changes since the base), round 1 (63c3b56f) and round 2 (63080c87). Same runner, same pinned clock.

### Round-1 probes (27 invented, 14 honest, raw/flat/chunk_pages), main vs round 2
- Invented: **C1-C4 are all closed.** I1-I8, I10, I10f, I15, I18, I19, I22, I24, I25 and I26 are BBB again (as on main).
- 5 invented cases still flip in flat/chunk_pages: I9, I11, I16, I17 and I23. All five are the same-sentence residual: the abbreviation-free equivalents (I9e, I11e, I16e, I17e, I23e) export on main. Accepted, as in round 1.
- Honest: unchanged from round 1. H1-H6, H8, H9, H11 and H14 are eee (20 form fixes). H7 and H10 are eee controls. H12 and H13 still block (fail-closed).
- Perf: 140k-280k-character inputs take 0.013-0.023 s.

### Fresh attacks on the round-2 rules (22 probes: J1-J14 attacks plus J15-J20 plan-kind probes, against main / round 1 / round 2)
- **R-1 (open). A lowercase "no." that ends a sentence joins the next sentence when that sentence starts with a digit.** This is the C2 class again (`planclaims.py:422` `_NO_END` is `(?i)`):
  `J1` claim "We ran 342 tree planting events in 2023/24." with prose "The 2023/24 plan was rejected; the answer was no. 2016 saw 342 tree planting events."
  Results: main **BBB**, round 2 **Bee**. The year is not a figure, so the `_REF_END` skip does not fire. 342 is not at the start of its piece, so the noun route backs it.
  Fix: make `_NO_END` case-sensitive: `re.compile(r"(?:^|[\s(\[])Nos?\.$")`. The reference form is written "No."; a sentence-final answer is "no.".
  I prototyped this in scratch. J1 goes to BBB, all 41 round-1 probes and J2-J20/K1-K8 are unchanged, and t361 + t367 + t373 give 240 passed, 1 failed. The one failure is `test_round2_split_rules`, which asserts that "The answer is no. 342 events." joins; that expectation would flip to 2 pieces. Add J1 as an INV twin.
- Same-class residuals: they flip on round 2, but the abbreviation-free equivalent exports on main.
  - J2 "p. 12 para 342 tree planting notes" (J2e "page 12 para 342" is eee on main).
  - J6 "we plan, i.e. we budget for, approx. 342". The comma cuts the clause; J6e is eee on main.
  - J7 "target (est.) is approx. 342". The "." inside "(est.)" is a clause stop in `_kind_before_after`; J7e "target (est.) is 342" is eee on main.
  - J14 and J15 "The 2023/24 target was approx./c. 342 …". Main's plan-kind read misses "target was"; J14e and J14f are eee on main. This main residual is worth its own ticket.
- Holding (BBB on round 2): J3 (Nos. 341 and 342), J4 (pp. 12 and 342), J5 (cf. Ch. 9), J9 (vol. 2 no. 342), J10, J11, J12 (et al.), J13. J16-J20 (target is / aim for / will hold / expect / budget allows + approx.) are BBB, so the masked-dot kind read works.
- **Honest cost (minor, fail-closed):** K4 is eee on main and **eBB** on round 2. It has 205 figures, then "approx.", then the backing sentence "In 2022/23 we held 318 …". `_figs` now runs once over the joined sentence, so its 200-figure cap swallows the backing figure. The build note's "strict superset of main" is no longer literally true. Say so in the note; it is acceptable. K1-K3 and K5-K8 (plan words before the abbreviation in actual sentences) all stay eee, so there are no honest regressions from the masked kind read.

### T-351 harness, main vs round 2
21 scripts x {kept, flat}: **42 pairs, 4,950 calls, 0 block->export, 0 export->block.**

### t373 tests (round-2 file, 69 cases)
- On main: 17 failed. These are the honest A1-A4/A6 and H2-1/H2-2 cases in flat and chunk_pages, plus 3 split unit tests. **The INV2 twins R2-1..R2-8 pass on main, which is correct: main blocks them.**
- On 63c3b56f: 15 failed. 14 are INV2 twins (R2-1, -2, -3, -5, -6, -7, -8 in flat and chunk_pages) and 1 is `test_round2_split_rules`. R2-4 passes on round 1 because the "?" already separates the period, so it does not guard anything. Consider swapping it for J1.
- On round 2: 69 passed.
- Note: INV2 reuses my round-1 wording and domain almost verbatim, which is fine because these probes are not sealed. Re-checks should still use fresh probes.

### Commands
```
git worktree add <scratch>/wt-{main,r1,br} {origin/main,63c3b56f,63080c87}
.venv/bin/python -I <scratch>/probe/{run,eq,r2,r2e}.py <backend>
(cd <backend> && python -I reviews/T-351-compare.py <backend> --child <script> {kept,flat} out.json)   # 42 pairs
python -m pytest -o addopts="" -q tests/test_tender_planclaims_t373.py   # branch file copied onto main and r1
```
Full suite not run (per brief).

## Re-check 2 (round 3, aa49be69)

**Verdict: PASS.**

Round 3 changes only `_NO_END` (`planclaims.py:422`): "No."/"Nos." now joins only when capitalised. The tests change by the R2-9 twin and the flipped split test, and the build note now corrects the superset claim and records J14 as a main residual.

- **All probe scripts, main vs aa49be69, 3 forms** (run.py 41, eq.py 18, r2.py 22, r2e.py 13):
  - Identical to Re-check 1 except **J1, which is now BBB**, the same as main.
  - J9 ("vol. 2 no. 342") still blocks.
  - The only invented flips left are same-sentence residuals whose abbreviation-free equivalents export on main: I9, I11, I16, I17, I23, J2, J6, J7, J14, J15.
  - Honest results: 20 form fixes, K4 the only (fail-closed) cost, as documented in the build note.
- **Fresh probes on the capital-only rule** (r3.py):
  - L1 "met? No. 2016 saw 342 …" is BBB.
  - L3 "NO." is BBB.
  - L5 and L6 (honest, "per Minute No. 12") go eBB to eee.
  - L4 "Minute No. 12, which lists 342 tree planting events from 2015" is Bee. This is the same-sentence residual: L4e without "No." is eee on main.
  - L2 "got a firm No. 2016 saw 342 …" is Bee. A capitalised "No." ending a sentence before a digit-led sentence is contrived, and L2e is eee on main. I accept it as a residual and do not block on it.
- **T-351 harness, main vs aa49be69:** 42 pairs, 4,950 calls, **0 block->export, 0 export->block.**
- **t373 tests (72 cases):**
  - On 63080c87: 3 fail. These are R2-9 flat, R2-9 chunk_pages and `test_round2_split_rules`, as expected.
  - On main: 17 fail (honest cases and split unit tests). R2-9 passes there because main blocks it.
  - On aa49be69: 72 passed.
- Full suite not run (per brief).
