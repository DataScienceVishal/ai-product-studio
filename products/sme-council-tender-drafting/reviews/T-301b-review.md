# T-301b review (slice 2 part 1: FY scope rule a, date-subject rule e, harness recorder)

Branch `p/sme-council-tender-drafting/T-301b` head d2b6b2b1, checked merged with origin/main f55bee70 in a throwaway worktree.
Reviewer: reviewer agent, 2026-12-06.

## Verdict: CHANGES

The invented leaks this slice targets are closed, and no invented claim flips from block to export. The cost is too high, though: rule e
blocks 9 of 22 new honest paraphrase probes that export on main. The bar allows only a few fail-closed over-blocks, and 41% is not a few.
The fix is small and local (see M1).

## Merge with main
`git merge origin/main` conflicted in one file only, `state/DECISIONS.md` (both sides appended lines; resolved by keeping both).
`claimcheck.py` merged cleanly. Because the verdict is CHANGES, the merge was **not** committed or pushed. The builder must redo it
(keep both DECISIONS lines).

## Evidence

### Tests (merged tree, Postgres local, targeted, not the full suite)
- 25 claimcheck files that test FY, date or label coverage (t230, t232, t239, t242-t246, t293, t293b-h, t294, t301b, t311, t317c, t320,
  t321, t338, t344, t350b): **4493 passed, 3 skipped, 19 xfailed, 0 failed** (774 s).
- `test_tender_claimcheck_t301b.py` on the branch: 18/18 pass.
- The same file run against main's claimcheck.py: **9 fail** (8 invented rows + the helper test). This matches the build note. The
  2 invented rows main already blocks and the 7 honest twins pass on both, so the tests check behaviour.

### Harness probe `eval/harness_t293c/probe_t301b.py` (invented exporting / honest blocked)
| item | main f55bee70 | branch (merged) |
|---|---|---|
| a FY from another sentence | 2/4, 0/0 | **0/4**, 0/0 |
| b whole-span FY | 18/38, 0/6 | 18/38, 0/6 |
| c Year/Target | 3/4 | 3/4 |
| d transposed | 3/3 | 3/3 |
| e other item's date | 8/14, 0/3 | **0/14**, 0/3 |
| f VOCAB_ONLY | 30/30 | 30/30 |

### Fresh reviewer probes (22 honest paraphrases, 14 invented; script in the reviewer scratchpad, shape identical to the t301b tests)
Totals: **honest blocked: main 1/22, branch 10/22 (9 new). Invented exporting: main 5/14, branch 3/14. Block-to-export flips: 0.**

| probe | kind | main | branch |
|---|---|---|---|
| "Our accreditation is valid to 3 Sep 2027" vs "ISO 9001 certificate valid to ..." (whole span) | honest | export | **block** |
| same, own span "Our accreditation is valid" | honest | export | **block** |
| "Our certification runs until ..." vs "ISO 9001 certificate is valid until ..." | honest | export | **block** |
| "Our public liability cover runs to 31 Mar 2027" vs "Public liability insurance: £10m, policy expires 31 March 2027" | honest | export | **block** |
| "Our insurance is valid until 31 Mar 2027" vs the same PL passage | honest | export | **block** |
| "Our accreditation expires on 14 Feb 2027" vs "...CHAS membership expires on 14 February 2027" | honest | export | **block** |
| "Our quality certificate expires on 3 Sep 2027" vs table row "ISO 9001 \| 3 September 2027" | honest | export | **block** |
| "It remains valid until 3 Sep 2027" vs ISO passage | honest | export | **block** |
| quality-management certificate, ISO quality accreditation, PL "policy expires", EL cover, EL "insurance in force", CHAS registration, Cyber Essentials renewal, cyber accreditation, ISO table row, numeric date 03/09/2027, FY heading, FY second clause, "certificate (ISO 9001)" | honest (13) | export | export |
| "In the year to 31 March 2026 (2025/26) ..." vs "Financial year 2025/26. Year to 31 March 2026. ..." | honest | block | block (not a regression) |
| "Our policy is valid to 3 Sep 2027" vs ISO passage | invented | export | **block** (fixed) |
| "In 2025/26 we completed 1,240" vs "Our 2025/26 plan ... Last year we completed 1,240" | invented | export | **block** (fixed) |
| PL claim given the EL passage's date; EL claim given the PL passage's date | invented | export | export (shares "liability insurance"; known limit of word overlap) |
| FY lent by a second claim item quoting "Our 2025/26 plan" (own-span label route) | invented | export | export (items b/c family, out of scope) |
| ISO 14001 vs 9001, ISO 27001 vs table, row swap, CE vs CHAS, CHAS vs CE, SafeContractor vs CHAS, DBS vs ISO, other FY, MOT vs EL | invented (9) | block | block |

## Critical issues

**M1. Rule e over-blocks honest paraphrased subjects. `app/tender/claimcheck.py`, `_t301b_words` / `_date_subject_unbacked` (new, about lines 1043-1080).**
Why it matters: tender writers usually say "our accreditation", "our cover" or "our certification" rather than repeat the certificate's
name. Every such sentence now comes back as "No claim covered the facts" and the user must rewrite true text. That costs trust in the
checker. The 12009-case harness missed it because its honest rows repeat the passage's nouns.
Two causes:
1. No equivalence between generic item nouns (accreditation/certificate/certification/registration/membership/accredited;
   insurance/cover/policy/indemnity).
2. Stepping back stops as soon as the date clause holds any content word. In "Public liability insurance: £10m, policy expires 31 March
   2027", the clause "policy expires ..." stops the walk, so "public liability" in the same sentence is never seen.
Fix:
- Map generic item nouns to a group token before the overlap test. Let a group token match only when the claim names no specific item word
  (CHAS, ISO, Cyber, liability, ...). Without that restriction, "Our CHAS membership" would match a Cyber Essentials certification clause.
- Add "remain(s)", "stay(s)", "still", "force", "place" to `_DATE_CUE_WORDS`. Treat a pronoun-only subject ("It remains valid") as
  asserting no item, the same as "Valid".
- Add the probes above as honest and invented twins in `test_tender_claimcheck_t301b.py`.
A reviewer monkeypatch with the plain group map plus the extra cue words (no product code edited) cut honest blocks from 10/22 to 2/22
(`table_quality_cert`, plus `fy_year_ending_label`, which main also blocks). Invented results did not change (3/14 exporting, the same 3 as
before). The specific-word restriction above still needs adding on top, so CHAS/CE-style swaps keep blocking through rule e itself and
don't rely on other rules.

## Suggestions (not blocking)
- S1. In `_label_covers`, `draft[min(s_ for s_, e in covered if e == max(prev)):max(prev)]` is safe (prev is non-empty) but hard to
  read. Name it `subject_start`.
- S2. In `_date_subject_unbacked`, `nums_w` is loop-invariant. Compute it once above the loop.
- S3. The PL-vs-EL date swap still exports because the two items share "liability insurance". A follow-up could require the
  distinguishing modifier (public vs employers') to agree when both clauses name a liability type. Log as low.
- S4. The `fy_plan_lent_own` shape (a second claim item whose quote holds "Our 2025/26 plan") still exports. Add it to the b/c/d slice.
- Recorder fix (`*rest` passthrough) is correct and needed.

## Security / performance
Pure functions, block-only, no I/O, no new injection surface. `scope()` stays lazy in `_fy_unscoped`. `_date_subject_unbacked` is linear
in segments × clauses per date. No concern.

## Re-check 1 (round 2)

Branch head d3a034da (round 2 6f4a14d1 merged with main; `claimcheck.py` is identical to origin/main d0b3c3ea apart from this branch).
Baselines: origin/main d0b3c3ea and round 1 (a7c366bd), each in a throwaway worktree. Reviewer: reviewer agent, 2026-12-10.

### Verdict: PASS

M1 is fixed. No invented row flips from block to export against main in any set. The lexicon gap is real, but it only reopens rows that
main exports too, never one that main blocks. Honest blocks are no worse than main.

### Evidence
- Targeted tests: `test_tender_claimcheck_t301b.py` and `test_tender_claimcheck_t301b_r2.py` pass, 58/58. The full suite was not run here
  because the lead is running it.
- Differential harness (`eval/harness_t293c`, gen_cases, run_tree and compare, with an empty recorder file so the claimcheck suite is not
  re-run): 2745 cases. **m-blk/b-exp 0 in every set.** m-exp/b-blk 6, all invented slice2 rows (fy_from_other_sentence_plan_whole,
  date_other_item_same_sentence, r2_date_other_item_same_sentence, own and all placements). 4 grid rows change one verdict but block on both.
- `probe_t301b.py`: main a 2/4, b 18/38, c 3/4, d 3/3, e 8/14, f 30/30 invented exporting. Branch a **0/4**, b 18/38, c 3/4, d 3/3,
  e **0/14**, f 30/30. Honest blocked 0 on both. Per-row diff: 0 new invented exports.
- Fresh probes in `reviews/T-301b-probe-r2.py`: 42 invented rows (21 lexicon-gap, comma step-back and cue-word swaps, each in whole and
  own placement) and 16 honest paraphrases. Every example is invented.

| | main | round 1 | round 2 |
|---|---|---|---|
| invented exporting (of 42) | 16 | 6 | 7 |
| honest blocked (of 16) | 2 | 8 | 2 |
| invented block->export vs main | - | 0 | **0** |

- Lexicon gap: every swap naming an item that is not in `_T301B_SPECIFIC` blocks on all three trees. This covers Gold membership vs CHAS,
  Constructionline, SMAS, Achilles UVDB, `ISO45001`, PAS 91, Gas Safe, NICEIC, CE+, and CE+ vs Constructionline. Most are caught by the
  older span-vs-quote rules before rule e. `ISO45001` is caught by the code-number guard (the `\d{3,}` part of `_t301b_named`).
- Comma step-back: insurance-type swaps against the PL passage ("Our motor fleet insurance / vehicle insurance expires 31 March 2027" vs
  "Public liability insurance: £10m, policy expires 31 March 2027", whole span) **block on round 1 and export on round 2**. The step-back now
  reaches "Public liability insurance:" and matches on the literal word "insurance". Main also exports both, so this is not a regression
  against main and does not fail the bar. Cyber insurance vs PL and contract works vs EL export on all three trees.
- Gains in round 2: PI vs a mixed insurance list now blocks in own placement (S3 works). Honest `cl_accreditation`, PL and EL in an
  insurance list, `cw_insurance_generic`, `pl_stays` and `iso_quality_system` all export again. The 2 honest blocks (`ceplus_short`, and
  `fleet_mot` with "MOTs" plural) also block on main, so they are not rule e.

### Follow-ups (not blocking)
- F1 (low). Treat insurance types like liability types, so that a comma step-back cannot lend "insurance" to a motor, fleet or cyber
  policy. One-line patch in `claimcheck.py`:
  `_T301B_LIAB_WORDS = "public employer employers professional product motor fleet vehicle cyber".split()`
  I tested this as a monkeypatch (no product code edited). It turns all 6 motor, vehicle and cyber vs PL probe rows from export to block,
  changes no other probe row, and both t301b test files still pass 58/58. Leave out "contract" and "works", because "work" is too common
  in claim text. Add the 6 rows as invented twins.
- F2 (code quality). In `_date_subject_unbacked`, `liab_clash` depends only on `want` and `seg_liab`, so compute it once before the
  `for seg` loop. `found` is just `bool(segs)`.
- F3. `_T301B_SPECIFIC` is a hand-made list. Today the older rules hide its gaps, but if those rules are relaxed the gaps will show. A
  sturdier rule would let group tokens match only when every content word of the claim subject is a generic noun. That over-blocks
  "quality management certificate" vs "ISO 9001 certificate", so it needs its own probe run. Log it; don't do it now.
- S4 (`fy_plan_lent_own`) is still open in the b/c/d slice, as the build note says.
