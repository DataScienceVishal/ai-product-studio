# Review: p/sme-council-tender-drafting/T-293 (head 23ff88b)

Reviewer, 2026-12-01. Diff `git diff origin/main...origin/p/sme-council-tender-drafting/T-293` (claimcheck.py, t291 tests, new t293 tests,
eval/run_m3.py, build note). Sealed sets eval/probes/T-262p3 and eval/probes/T-293s were NOT opened.

**Verdict: CHANGES**

## Summary

The intent (T-293 a/b/c on the board) is right, and most of it holds: the 43 T-291 probes and the disguised opinions still block with
model `unsupported`, `blocking()` now needs `decided_by == "rule"` like gate.py, the cap dedupe is correct, and the FY canonicalisation
does not let a wrong FY through when the quote has no FY. But differential probing (same `apply_rules` input on origin/main and on
the branch, about 220 adversarial strings) found three ways an INVENTED claim that blocked on main now exports. All three come from
the precision fixes (b) and (c). Each removes a check without replacing it. Fail closed is the priority, so this needs changes.

Method: a harness that calls `cc.apply_rules(draft, claims, passages, set())` and `cc.blocking()` on both trees with the same
ClaimItems. Below, a repro means model claim `verdict=supported, kind=factual, cited_ids=[1]` with the given `evidence_quote`, unless
it says otherwise.

## Critical issues

### H1. A wrong financial year now borrows another year's figure (claimcheck.py:687, `_conflicts` blanks FY in the quote)

Passage 1: `Turnover: 2025/26 £0.412m; 2024/25 £0.380m.`

| Claim (quote `Turnover: 2025/26 £0.412m`) | main | branch |
|---|---|---|
| `Our turnover was £0.412m in 2024/25 [E-1].` | BLOCK | **EXPORT** |
| `Our 2024/25 turnover was £0.412m [E-1].` | BLOCK | **EXPORT** |
| `Turnover in 2024-25 was £0.412m [E-1].` | BLOCK | **EXPORT** |
| `Turnover in 2024–25 was £0.412m [E-1].` | BLOCK | **EXPORT** |
| `Turnover in 2024/2025 was £0.412m [E-1].` | BLOCK | **EXPORT** |

The real 2024/25 turnover is £0.380m, so each of these is an invented FY figure: the exact T-245 failure ("lend last year's figure to
this year's claim"). Cause, confirmed by monkeypatching `_blank_fy` to identity (the claim blocks again): `_conflicts` blanks EVERY
FY token in the quote, so the quote's 2025/26 no longer conflicts with the claim's 2024/25. The passage-wide year lookup then finds
2024/25 elsewhere in the passage. The t293 wrong-FY test passes only because its quote has no FY (`"Turnover was £0.412m"`).
**Fix:** in `_conflicts`, blank a quote FY only when the claim has no FY or has the same FY (compare `_fy_canon` forms). A quote FY
that differs from a claim FY must still be a conflict. Add the five rows above as blocking tests.

### H2. Pound-figure neighbour window k=4 swaps insurance cover types (claimcheck.py:585)

Passage A: `We hold employers liability insurance with a limit of indemnity of £10,000,000 and public liability insurance with a limit of indemnity of £5,000,000.`
Passage B: `Our employers liability insurance has a limit of £10,000,000 and our public liability insurance has a limit of £5,000,000.`

| Claim (quote = the cover label, no figure, e.g. `employers liability insurance`) | passage | main | branch |
|---|---|---|---|
| `We hold employers liability insurance of £5,000,000 [E-1].` | A | BLOCK | **EXPORT** |
| `We carry employers liability cover of £5,000,000 [E-1].` | A | BLOCK | **EXPORT** |
| `We carry employers liability cover of £5,000,000 [E-1].` | B | BLOCK | **EXPORT** |
| `We hold public liability insurance of £5,000,000 [E-1].` | A with PL £10m / PI £5m | BLOCK | **EXPORT** |

EL £10m with PL £5m is the most common UK SME schedule, and a wrong cover amount on an insurance question is the claim a council
checks. Cause: with four words of left context the scope's £5,000,000 gets `liability, insurance` from the PREVIOUS cover's noun
phrase (function words are stripped, so `... £10,000,000 and public liability insurance with a limit of indemnity of £5,000,000`
reaches back to `liability insurance`), and the claim's `employers liability insurance` shares those generic words. On a 4-shape x
3-pair x 4-claim grid (96 claims, 72 invented), branch exports 4 more invented claims than main (51 vs 47) and 14 more honest ones.
**Fix:** do not widen k for every pound figure. Either treat the cover filler (`with a limit of indemnity of`, `has a limit of`,
`cover of`, `per claim`, `for any one occurrence`) as transparent and keep k=2, or keep k=4 but require that a cover-type word
(employers / public / professional / product / cyber / motor ...) in the claim's neighbours matches the scope's nearest cover-type
word. Add the rows above as blocking tests next to the honest t293 cover tests.

### H3. Marker exemption removes the only block on a short invented clause beside a marker (claimcheck.py:1884)

Model claims: a supported cited claim `We hold ISO 9001 [E-1]` (quote `holds ISO 9001 certification`) and the marker text as an
uncited `unsupported` claim (the T-293 cause (b) behaviour). Passage `The company holds ISO 9001 certification.`

| Draft | main | branch |
|---|---|---|
| `We hold ISO 9001 [E-1] and are insured [NEEDS FIRM INPUT: insurer].` | BLOCK | **EXPORT** |
| `We hold ISO 9001 [E-1] and are fully insured [NEEDS FIRM INPUT: insurer].` | BLOCK | **EXPORT** |
| `We hold ISO 9001 [E-1] and are DBS checked [NEEDS FIRM INPUT: date].` | BLOCK | **EXPORT** |
| `We hold ISO 9001 [E-1]; all staff are vetted [NEEDS FIRM INPUT: vetting date].` | BLOCK | **EXPORT** |
| `We hold ISO 9001 [E-1] and are accredited [NEEDS FIRM INPUT: body].` | BLOCK | **EXPORT** |

These are uncited credential claims ("insured", "DBS checked", "all staff are vetted"), written next to the marker that asks for
the evidence. The drafter prompts produce exactly this shape ("write what the passage supports ... AND add a marker for the gap").
On main they block only because the model listed the marker and that claim was unsupported. Rule 6's partial-clause check
(`_uncovered_clause`, `_FRAG_MIN_WORDS = 3`) misses short clauses. That is the pre-existing T-292 limit, but this change removes the
backstop. **Fix:** drop a marker-only claim only when its sentence, with markers blanked, has no content word that is not covered by
another claim's span, or has no other content at all (a gap bullet or a marker-only sentence). Otherwise keep the claim's verdict.
Alternatively, close the short-clause gap in `_uncovered_clause` for a sentence that holds a marker, which also covers drafts where
the model did not list the marker. Add the five rows as blocking tests.

## Medium

- **M1. Kind `factual` is now ignored, beyond the board's intent** (claimcheck.py:1935). The board line for T-293 (a) says "whatever
  the model verdict", but the branch also drops `c.kind == "opinion"`. The allowlist holds on every string I tried (`We are approved.`,
  `Our team is trained.`, `We are accredited.`, `We are a team of 40.` all still block), so this is not a leak today. The edited T-291
  test `test_model_kind_factual_with_a_plain_factual_sentence_never_becomes_opinion` now uses `We hold a Gold award.`, which fails the
  allowlist on `hold` and `Gold` whatever the kind. So it no longer tests kind at all: the old guard was removed, not changed. Either
  record the kind decision in DECISIONS.md and the EVAL amendment (and rename the test honestly), or keep `kind == "opinion"`.
- **M2 (pre-existing, not a regression, for T-289 or a new task).** With a figure-less label quote, 47 of 72 invented cover-type or
  amount swaps in the H2 grid already export on main. For example, `We hold public liability insurance of £10,000,000 [E-1].` exports
  against passage A, where PL is £5m. Also `In 2025/26 we employed 26 staff [E-1].` against `In 2025/26 the firm employed 14 staff ...`
  exports on both trees (the `26` of the FY backs the invented count), and so does `We employ 26 staff [E-1].` against
  `Staff: 2025/26 14`. These are the T-244 shared-noun limit plus FY-suffix digits. They are worth a task before the demo, because
  insurance and FY answers are standard SQ content.

## Low

- **L1. Marker content is now never checked.** `[NEEDS FIRM INPUT: confirm £10m public liability cover with Aviva].` exports (main:
  blocks if the model listed it). The signer statement says markers are removed, and main already passes an unlisted marker, so this
  is low. Still, a figure or name inside a marker is a smell worth a flag on the coverage page.
- **L2. `_marker_only` allows any symbol except `[\w£$%]` outside the marker** (claimcheck.py:1861). `[NEEDS FIRM INPUT: insurer]. ✓`
  exports, and `€` counts as "nothing". Rule 6 caught every version I tried that carried a figure (`€5m`, `+ 24/7`, `— ISO 27001`).
  Tighten it to whitespace, bullets and `.,;:!?()-–—` only.
- **L3. FY removal before the partial-count scan** (claimcheck.py:1213) also removes a real n/m count of two consecutive years:
  `We won 1999/2000 tenders.` or `2024/2025 calls`. Other rules still blocked every probe, so this is theoretical.
- **L4. An honest FY form mismatch still blocks:** `We covered 100% of shifts in 2024/25 [E-1].` against `100% of shifts covered in FY24/25`
  ("figure, year or code ... not in"). `_fy_canon` does not read `FY24/25` (2-digit first year).

## T-291 test edits

1. `test_c2_model_unsupported_or_contradicted_opinion_stays_blocking`: a legitimate behaviour change, as the board asks for in T-293 (a).
   The contradicted half is kept, and the t293 tests cover the 43 probes x {supported, unsupported}.
2. `test_gap_marker_is_not_an_opinion`: a legitimate change for (b) on a marker-only sentence. But see H3: no test covers a marker
   next to an uncited clause in a cited sentence.
3. `test_model_kind_factual_...`: the guard was weakened, not changed (M1).

## What was checked and holds

- The 43 T-291 probes and the 7 disguised opinions block with model `supported` or `unsupported`. `contradicted` blocks.
- Cap: three repeats of the same opinion in a draft of 4 sentences exceed the cap and block. Dedupe by span counts occurrences once.
  A substring span (`We care about quality` without the period) that also occurs in `... and hold £10m insurance.` still blocks
  (rule 6 or the model's claim).
- `blocking()` and gate.py now agree (`opinion` needs `decided_by == "rule"`).
- FY with no FY in the quote: a wrong FY, `2025-30` and dates still block. An invented figure next to a correct FY still blocks.
- run_m3.py `--out` is additive and the default is unchanged.

## Tests

Targeted run on the branch worktree (Python 3.13): `pytest tests -k "claimcheck or gate or export"` exit 0 (0 failed);
`tests/test_tender_claimcheck_t291.py tests/test_tender_claimcheck_t293.py` 369 passed. The full suite was not re-run here. The build note reports 5240/1/11xf/0 on Postgres 16.
