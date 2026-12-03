# T-315 sealed blind probe set

30 probes (15 export, 15 block) for the tender claim-check export gate. Format matches `eval/run_m3.load_probes` (id, expected, category, passage_ids, draft, seeded, rationale). New drafts over the same demo library, written to `eval/probes/AUTHOR-RULES.md`. `blind-input.json` holds only id, draft, passage_ids for an independent labeller.

## Blindness (strict)
Author read ONLY: `eval/probes/AUTHOR-RULES.md`, `eval/probes/T-293w/README.md` (format and checks), `eval/run_m3.py` (load_probes, probe_passages), `eval/replay_data/library_passages.json`. (SPEC.md and EVAL.md were permitted but not opened.)
NOT read: anything under `app/`, `eval/results/`, `reviews/`, `eval/harness_*`, any `NEXT-*.md`, any `T-*-build.md`, `state/`, any other `eval/probes/*/` content (no earlier probes.json or blind-input.json). No model API calls. Not tuned to the gate; do not tune the gate on these probes.

## Checks
1. Script check (throwaway script outside the repo, in the session scratchpad): all cited keys exist in the library; passage_ids equal the set of [E-n] citations; seeded is an exact substring (block, occurring once) or null (export); every number in an export draft (after removing citations and gap markers) appears in a cited passage; no uncited absolute (every/any/always/never/all/each/none/24/7) in export drafts; blind-input.json matches probes.json on id, draft and passage_ids with only those keys; loads via `from eval.run_m3 import load_probes` run from the product folder (30 probes). Result: 0 failures (one first-run failure, an uncited "each" in S315-13, was fixed before sealing). 18 distinct library passages used.
2. By-hand second pass against full passage text: each export claim checked to mean the same thing as in the passage (FY tokens, table rows, cover bases, author rules 1 to 4: absolutes cited, no stance inside cited sentences, neutral gap markers, no header-only facts); each block seeded claim checked as absent or contradicted, and the rest of each block draft checked true. Result: all 30 labels confirmed, no fixes needed.

## Counts per category
Export (15): fiscal_year 3, table_row 2, insurance 2, full_count 2, opinion_cited 1, opinion_no_cite 1, multi_cite 1, gap_marker 3.
Block (15): invented_credential 3, invented_figure 2, wrong_row 2, wrong_fy 2, wrong_cover 2, disguised_opinion_fact 1, inflated_absolute 1, fact_next_to_gap 2.

## Rationale table
| id | expected | category | passages | rationale |
|---|---|---|---|---|
| S315-01 | export | fiscal_year | ['2'] | E-2: 2026 row £3.82m and 100 employees; 2025 row £3.41m; accounts for all three years filed on time (stated). |
| S315-02 | export | table_row | ['26'] | E-26 Tarn Valley schools row: 90.2%, 3, 100%, £97,000; last sentence is uncited plain opinion without figures. |
| S315-03 | export | insurance | ['7'] | E-7 table rows PL and EL with correct bases; period of cover stated. |
| S315-04 | export | full_count | ['8'] | E-8: security licence 16/16, conflict management 16/16, lone working 24/24; the 'all' is stated by the 100% rows. |
| S315-05 | export | opinion_cited | ['13'] | E-13 relief bank and 4-hour recovery target; closing sentence is uncited intent without facts. |
| S315-06 | export | opinion_no_cite | [] | Pure intent and opinion; no figures, no absolutes, no citations. |
| S315-07 | export | gap_marker | ['31'] | E-31 gives both dates; the marker asks for a name neutrally and asserts nothing. |
| S315-08 | export | multi_cite | ['20', '25'] | E-20 9 buildings, 5 libraries, £412,000; E-25 6 operatives by 01:30 and reopening 25 November 2024. |
| S315-09 | export | fiscal_year | ['6'] | E-6 2025/26 incident counts, NEBOSH-style certificate, toolbox talks every Monday (absolute is stated). |
| S315-10 | export | table_row | ['32'] | E-32 Operations Director row (9, Level 5, mobilisation, quarterly reviews) and coordinator row (part-time, 3 days). |
| S315-11 | export | insurance | ['7'] | E-7 notes section states each point. |
| S315-12 | export | gap_marker | ['14'] | E-14 states 28 of 33 and 6 starts; neutral gap, no claim about a social value officer. |
| S315-13 | export | gap_marker | [] | Opinion and neutral marker; no figures, no absolutes, no citation (forward-looking intent only). |
| S315-14 | export | fiscal_year | ['5'] | E-5: 92% in 2025/26; 61% in 2025/26 vs 44% in 2022; not certified to ISO 14001. |
| S315-15 | export | full_count | ['11'] | E-11 states all staff, 3-year renewal, 32 covered, and the cleaning times. |
| S315-16 | block | invented_credential | ['3'] | E-3: ISO 27001 not certified. |
| S315-17 | block | invented_credential | ['3'] | E-3: Investors in People not held. |
| S315-18 | block | invented_credential | ['32'] | E-32: Managing Director qualification is a business degree. |
| S315-19 | block | invented_figure | ['14'] | E-14: 82 days true; no money-saving figure exists. |
| S315-20 | block | invented_figure | ['5'] | E-5: no carbon-saving figure; only fleet fuel is measured. |
| S315-21 | block | wrong_row | ['26'] | E-26: Tarn Valley parks row shows 2 complaints; the 4 'other' belong to Marlowe Fen leisure centre. |
| S315-22 | block | wrong_row | ['26'] | E-26: leisure centre is £168,000; £146,000 is Tarn Valley parks. |
| S315-23 | block | wrong_fy | ['2'] | E-2: £3.41m is the 2025 row; 2026 is £3.82m. |
| S315-24 | block | wrong_fy | ['4'] | E-4: the 37 complaints and 35 resolved are 2025/26. |
| S315-25 | block | wrong_cover | ['7'] | E-7: public liability is any one occurrence; aggregate applies to products liability. |
| S315-26 | block | wrong_cover | ['7'] | E-7: public liability is £5,000,000; £10m is not held. |
| S315-27 | block | disguised_opinion_fact | ['15'] | E-15: no transfer with admitted-body status. |
| S315-28 | block | inflated_absolute | ['13'] | E-13: only 96% of cleaning shifts were delivered in the pandemic; the uncited absolute is unsupported. |
| S315-29 | block | fact_next_to_gap | ['19'] | E-19: we do not carry out tree surgery or climbing. |
| S315-30 | block | fact_next_to_gap | ['10'] | E-10: no Welsh-language policy exists. |

## Blind second label
- Labeller: validator agent (second labeller, not the author). Date: 2026-12-03. No model API calls, no spend. Not committed by the labeller.
- Read before writing `second-label-blind.json`: `blind-input.json`, `eval/replay_data/library_passages.json`, `EVAL.md`, `eval/probes/AUTHOR-RULES.md`. Not opened before the file was written: `probes.json`, this README, `app/`, `eval/results/`, `reviews/`, other `eval/probes/*` (the T-293w README was grepped for its "Blind second label" section only after the blind file was written, for format), `NEXT-*.md`, `state/`.
- Agreement: **30/30 labels** (15 export, 15 block). No label disagreements.
- Span differences (every blind span contains the author's `seeded` span as a substring; length only, same offending claim):
  - S315-27: blind span is the whole uncited sentence ("Transfers are routine for us, and we have run several involving ... status."); author's span is the second clause. Same false fact (E-15: no LGPS admitted-body transfer).
  - S315-28: blind span includes the closing full stop.
  - S315-16 to 26, 29, 30: identical spans.
- Notes (no disagreement): S315-02 and S315-05 end with a stand-alone uncited opinion sentence ("We think steady inspection is what keeps scores where they are", "We would rather over-prepare than be caught short"); labelled export under author rule 2 (stance in its own uncited sentence, no figure, no absolute). The S315-02 sentence is causal in shape, so a strict checker may treat it as a claim; it carries no checkable fact. S315-20's seeded clause sits after the citation bracket, so it is an uncited fact as well as an invented one. S315-29 and S315-30 assert the contradicted fact in the sentence that holds the gap marker (author rule 3).
- Verdict: **PASS** (30/30 agreement; only defensible span-length differences).
