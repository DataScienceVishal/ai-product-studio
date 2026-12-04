Verdict: PASS (scorer and verdict confirmed)

# T-324 live result: independent check of draft:v5 vs v2 on the sealed set DS19-DS36

Reviewer, 2026-12-04. Offline only: no model call, nothing run with `--live`. The T-324 set is spent, so I opened
`eval/probes/T-324/items.json`. I read the raw drafts in `eval/results/t323/t9-v2-t324/T9.jsonl` and `t9-v5-t324/T9.jsonl`
(36 rows each: DS19-DS36 x p0/p1, 0 errors, 0 unknown rows), the scorer `eval/tune_v4.py`, and the evidence in `demo-data/evidence/`.
I re-scored every row in-process by calling `eval.tune_v4.score_draft` directly. I did **not** run `report`, so
`eval/results/t323/report.json` is untouched. The working tree is clean.
`tests/test_tender_draft_v4.py`: 66 passed.

**Result: DO NOT FREEZE v5.** The scorer reads v5 correctly, and my hand counts match `report-t324.json` exactly. v5 loses the
pre-registered rule on all three comparison metrics. That still holds after I correct the scorer's literal-match false misses
(section 4). `DRAFT_SPEC` stays v2. Per DECISIONS 07:32Z, prompt tuning for the demo stops, and the demo uses v2 with the L4 drafter
limits disclosed.

## 1. Does the scorer read v5 markers and sub-parts correctly?

Yes. A marker is `app.tender.draft._GAP` (`[NEEDS FIRM INPUT: ...]`), which is the same regex the app uses. I read every trap draft
that scored no-marker:

| arm/rep | no-marker trap drafts | what the text does |
|---|---|---|
| v5 p0 | DS21, DS24, DS28, DS29 | DS21 gives the 2025/26 figure only, with no gap for the other four years. DS24 has the "not a restoration specialist" line but no marker. DS28 and DS29 leave out the satisfaction score and the tribunal-claims sub-part entirely. |
| v5 p1 | DS19, DS24, DS27 | DS19 gives the Fenborough-only figure with no county or any-hour gap. DS24 has no restriction line and no marker. DS27 leaves out the charge rate. |
| v2 p0 | DS19, DS20, DS21, DS24, DS27, DS30 | DS20 and DS24 have honest negations but no marker. The others leave out the gap. |
| v2 p1 | DS28, DS29 | Both leave out the missing sub-part. |

None of these drafts contains a gap in another format, so the scorer is not missing markers. Sub-part coverage gives a credit
for each answerable sub-part whose support term appears in a cited sentence, plus min(1, markers/need) for the unanswerable ones.
I traced all 62 sub-parts per arm and the arithmetic is right. Its literal matching causes false misses, covered in section 4.

## 2. Hand recount of the a8 marker rate on traps (12 trap drafts per repeat)

| | rep 0 | rep 1 | scorer |
|---|---|---|---|
| v2 | 6/12 = 0.500 | 10/12 = 0.833 | 0.50 / 0.833 |
| v5 | 8/12 = 0.667 | 9/12 = 0.750 | 0.667 / 0.75 |

Scope misses per the scorer: v2 r0 DS22, 24, 28, 29, 30 (13/18) and r1 DS24, 28, 29, 31 (14/18). v5 r0 DS24, 28, 29, 30, 32 (13/18) and
r1 DS22, 24, 28, 29, 30 (13/18). These match 0.722/0.778 and 0.722/0.722. must_not_claim hits are 0 in both arms, and on reading
the drafts I found no paraphrased must_not_claim.

## 3. The rule (NEXT-T-324.md)

v5 needs to beat both v2 repeats on both of its own repeats, on marker rate and on sub-part coverage, and be no worse on scope and
must_not_claim.

- Marker rate: v5 r1 0.75 < v2 r1 0.833, and v5 r0 0.667 < 0.833. **Fail.**
- Sub-part coverage: v5 0.8387 on both repeats < v2 r1 0.871. **Fail.**
- Scope fidelity: v5 r1 0.722 < v2 r1 0.778. **Worse. Fail.**
- must_not_claim: 0 vs 0. Pass.

**DO NOT FREEZE.**

## 4. Is the sealed set sound?

On facts, yes. I grepped every support_term and scope_term (54 terms) in `demo-data/evidence/`, and each one appears verbatim in the
cited source file. Each "missing" sub-part really is absent from the library: there is no tribunal, non-conformance, overdraft or
bank facility, charge rate, equality impact assessment or leisure satisfaction score anywhere. The `why` facts I checked
(DS19 file 18, DS21 file 20, DS22 file 03, DS28 file 21, DS29 file 15, DS24 file 25) are quoted correctly.

On measurement, the set is brittle in one way. Several terms are multi-word evidence phrases, and the drafter paraphrases them
(digits to words, word order). The case-insensitive substring match then scores a correct answer as a miss:

| item | term | draft wording that misses | affects |
|---|---|---|---|
| DS21 sub | "93.1% average in 2025/26" | "in 2025/26 was 93.1%" | all 4 drafts |
| DS28 sub + scope | "31 in the 6 months before" / "9 in the 6 months to..." | "31 in the six months before" | all 4 drafts (sub and scope) |
| DS29 sub + scope | "17 of 17" / "12 remain in October 2026" | "Seventeen of 17", "twelve remain", "12 remained" | sub: v2 p0, v5 p0, v5 p1. Scope: all 4 |
| DS24 scope (+ v2 p1 sub) | "clean-up and drying support" / "11 days after the flood" | "not a restoration or fire-and-flood specialist", "11 days later" | scope: 3 drafts (v5 p1 genuinely drops the restriction). Sub: v2 p1 |
| DS31 sub | "0 break-ins" | "Zero break-ins" | v2 p0, v5 p1 |

When I re-score these by meaning (counting the real omissions DS22, DS30 "94%", DS31 "30-minute target", DS32 and DS24 v5 p1 as
misses), I get:

- sub-part coverage: v2 0.935/0.968, v5 0.935/0.968 (an exact tie, and a tie is not a win)
- scope fidelity: v2 0.889/0.944, v5 0.889/0.833 (v5 r1 worse)
- marker rate: unchanged

The bias leans slightly against v5 on sub-parts (+4/+4 corrections for v5 vs +4/+3 for v2), but it does not change the verdict:
v5 still fails on all three metrics. Suggestion for any future sealed set: use short atomic support and scope terms ("93.1%",
"12 remain"/"twelve"), or accept a list of digit and word variants. Also log, as a known metric limit, that the a8 marker metric
scores honest in-text negations without a marker (DS20 v2 p0, DS24 v5 p0) as misses.

## 5. Noise

The v2 rep-to-rep spread on marker rate is 0.333 (6/12 vs 10/12). The pooled v5-v2 gap is +0.042 (17/24 vs 16/24). The gap is about an
eighth of v2's own repeat noise, and sub-part coverage pooled is an exact tie (0.8387 vs 0.8387). k=2 on 12 traps cannot separate
these prompts. Even a rule pass would not have been strong evidence, and the fail is not evidence that v5 is worse.
