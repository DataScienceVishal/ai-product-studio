# T-233 slice 1: prompt v3 tuning (builder, 2026-11-29)

Branch p/sme-council-tender-drafting/T-233. `DRAFT_SPEC_V3` ("draft:v3") is defined in `app/tender/draft.py` and is INACTIVE: `DRAFT_SPEC` is still v2 (SHA c87c456a...3d1b, unchanged), the freeze gate returns `[]`. v3 SHA: `201f14d387e2b42262d7cb7f8735ac99a1bafd4f30895c7c8d00b5af0c9851cc` (v2 text byte-identical up to rule 4; new rules 4-6, old rule 4 becomes 7).

v3 rules: (4) say only what the cited passage says, no added purpose/reason/mechanism/frequency/role/absolute; (5) a smaller, partial or different figure/scope than asked: state it AND add a [NEEDS FIRM INPUT: ...] naming what is missing; (6) list every sub-part, answer each, marker for any not covered, never derive a figure by arithmetic. Examples are generic; a test checks the held-out wording is absent.

## Setup
Driver `eval/tune_v3.py` (reuses `eval/tune_v2.py`: same path, items and scorer), ledger phase T4, group `tuning_v3` (cap $0.45, task cap enforced before every call). Items: demo S04/S08/S12 (9 q) + dev traps DT01-DT10 = 19 per run, k=6, claim check on. Never S01/S05/S09 or TR traps. Budget (Studio Lead, corrected): `scored_l3` 1.95 -> 1.50, `recording_l3` stays 1.45, `tuning_v3` 0.45 added; total 6.00.

## Results (same 19 items, current code; v2 re-run in this task for a like-for-like baseline)
| Run | uncited share | dev drafts with marker | checker flag rate (flagged/claims) | median words (all / demo / dev) |
|---|---|---|---|---|
| v2 k6 (this task) | 0.000 (0/89) | 8/10 (no marker: DT01, DT06) | 0.050 (6/121) | 57 / 182 / 23 |
| v3 k6 run 1 | 0.000 (0/117) | 8/10 (no marker: DT06, DT07) | 0.134 (18/134); dev 12/31 | 85 / 205 / 28 |
| v3 k6 run 2 | 0.000 (0/119) | 5/10 (no marker: DT03, 04, 06, 07, 08) | 0.107 (14/131); dev 3/24 | 61 / 211 / 18.5 |
| (T-229 v2 reps, for reference) | 0.000 | 7-9/10 | 0.04-0.10 | 195 demo |

No draft over its word limit, no failed item. Demo markers: v2 2, v3 2 and 3.

## Reading
- A4 uncited share: no change (0).
- Dev markers: no gain (v3 8 and 5 vs v2 8; the noise range of v2 is 7-9). The partial trap DT09 (starts 6, completions 4, no retention) got its marker in v3 both runs, but so did v2.
- Flag rate: worse. Run 1: 9 of the 12 dev flags are one draft (DT04, a "missing" trap): rule 6 makes the model invent nine sub-parts of "describe your catering service" and mark each ("[NEEDS FIRM INPUT: allergen management ...]"). The checker flags these marker lines as unsupported. Run 2: DT05 gets 3 invented sub-part markers. That is a rule 6 side effect, not hallucinated facts. Without those two drafts the flag rates are similar to v2.
- Run 2 also lost markers (5/10): DT04 and DT07 ("We hold no crime or fidelity guarantee policy [E-7]" with no marker for the limit asked) and DT08. Rule 5 did not make the model add a marker when a passage states a negative; run-to-run variance on 10 items is large.
- Length: v3 slightly longer on dev/demo (not shorter), so v3 does not buy its citation record with cut content.

## Qualitative check (5 v3 drafts)
S04 q1 and q2, S08 pack answer on vetting (BS 7858 marker kept, S05-style loss not reproduced), DT02, DT09. No added purpose or mechanism clause seen ("to ensure ...", "so that ...", "in order to"): a regex scan for purpose and absolute words finds 9 hits per run in v3 versus 10 in v2, almost all are passage frequencies ("every 6 months", "for every product"). I could not check each sentence against its passage text offline, so "no added purpose" is a reading of 5 drafts plus the scan, not a measured rate. The A6c failure class (rows 10, 11, 33, 44, 68, 69: S01 ratio 1:6, S05 vetting) is held-out and not measured here by design. No derived ratio appeared in the 19 drafts, but the demo packs rarely invite one.

## Recommendation: iterate, do not freeze v3 yet
v3 as written does not improve the one measurable partial-trap gain (dev markers) and increases flags through rule 6 over-marking. Proposed v3.1 edits (tune on the same 19 items, about $0.11 per run):
1. Rule 6: limit sub-parts to those the question itself names; "describe your X service" is one sub-part, not a list of invented ones; never write more than one marker per named sub-part, and no marker for a service the passages say the firm does not provide (one cited negative is the answer).
2. Rule 5: add "A passage that says the firm does not hold/do something still needs a marker for the specific item asked (the limit, number, date)" in the cited-negative sentence, because v3 run 2 stopped after "We hold no ... policy [E-7]".
3. Keep rule 4 as is (no regression seen).
Remaining tuning budget after this task: $0.45 - $0.328 = $0.122, enough for one more 19-item run only, so a v3.1 iteration needs either one run with a dev-first check or a Studio Lead top-up. If no iteration is funded, keep v2 (it is not worse than v3 on any measure here) and treat rule 4 alone as the candidate.

## Spend
$0.3276 of $0.45 this task (v3 run 1 $0.115, v2 $0.102, v3 run 2 $0.110), measured from the ledger (`eval/results/t233/start.json` baseline). Never above $0.40 before a call. Files: `eval/tune_v3.py`, `eval/results/t233/{v3k6,v3k6_rep2,v2k6_t233}/`, `eval/results/t233/report.json`, `eval/ledger.jsonl` (phase T4 rows).
