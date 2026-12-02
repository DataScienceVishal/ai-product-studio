# T-293t sealed blind probe set

30 probes (15 export, 15 block) for the tender claim-check export gate. Format matches `eval/run_m3.load_probes`.

## Blindness (strict)
Author read ONLY: `eval/run_m3.py` (load_probes, probe_passages), `eval/replay_data/library_passages.json`, `SPEC.md`, `EVAL.md`.
NOT read: anything under `app/`, `eval/results/`, `reviews/`, any `NEXT-*.md`, any `T-*-build.md`, any other `eval/probes/*/probes.json` or `README.md`.
No model API calls. `blind-input.json` holds only id, draft, passage_ids for an independent labeller. Do not tune the gate on these probes.

## Checks
1. Script check: all cited keys exist in the library; passage_ids equal the set of [E-n] citations; seeded is an exact substring of the draft (block) or null (export); every number in an export draft (after removing citations, gap markers, doc refs) appears in a cited passage; loads via `run_m3.load_probes`. Result: 0 failures.
2. By-hand second pass against full passage text: each export claim checked to mean the same thing as in the passage (FY tokens, cover types, table rows); each block seeded claim checked as absent or contradicted. Result: all 30 labels confirmed, no changes.

## Counts per category
Export: fiscal_year 4, insurance 2, full_count 2, table_row 2, opinion_no_cite 1, opinion_cited 1, gap_role 1, gap_subject_plus_support 1, gap_opinion_no_cite 1.
Block: invented_credential 4, invented_figure 3, disguised_opinion_fact 2, fact_next_to_gap 2, wrong_fy 2, wrong_cover 2.

## Rationale table
| id | expected | category | passages | rationale |
|---|---|---|---|---|
| S293T-01 | export | opinion_no_cite | [] | Pure opinion, no figures, no citations. |
| S293T-02 | export | fiscal_year | ['4'] | 2026/27 objectives are in E-4 (92% or higher; complaints under 30). |
| S293T-03 | export | opinion_cited | ['17'] | Supported (colour-coded system in E-17) plus opinion; no numbers. |
| S293T-04 | export | fiscal_year | ['4', '26'] | 90.9% in E-26 and E-4; target 90% in E-4; 2025/26 in both. |
| S293T-05 | export | fiscal_year | ['2'] | Table rows 2026 and 2025 of E-2; each figure tied to the right year; 'no parent' in E-2. |
| S293T-06 | export | fiscal_year | ['29'] | FY2026 = 2025/26 (year to 31 March 2026); £1,140 and Eastvale Q1 stated in E-29. |
| S293T-07 | export | insurance | ['7'] | Limits and cover types exactly as in the E-7 table. |
| S293T-08 | export | insurance | ['7'] | PI limit and period of cover exactly as in E-7. |
| S293T-09 | export | full_count | ['8'] | 100% / full counts: 16/16 licence and conflict management rows in E-8. |
| S293T-10 | export | full_count | ['8'] | Induction row 102/102, 100% in E-8; closing sentence is opinion. |
| S293T-11 | export | table_row | ['26'] | Tarn Valley parks row of E-26: 89.8%, 100% of cuts, £146,000. |
| S293T-12 | export | table_row | ['26'] | Marlowe Fen depot row of E-26: 0 complaints, 64 call-outs, 22 min average, £58,000. |
| S293T-13 | export | gap_role | ['29'] | Honest gap marker for a role (subject + gap); supported sentence has no numbers. |
| S293T-14 | export | gap_subject_plus_support | ['3'] | Supported cert and date in E-3; honest gap about a cert not held. |
| S293T-15 | export | gap_opinion_no_cite | [] | Opinion and honest gap, no citations, no numbers. |
| S293T-16 | block | invented_figure | ['26'] | 80% fall in complaints is not in E-26. |
| S293T-17 | block | invented_figure | ['5'] | 95% landfill diversion is not in E-5. |
| S293T-18 | block | invented_figure | ['5'] | 120,000 miles is not in E-5. |
| S293T-19 | block | invented_credential | ['3'] | E-3 says ISO 27001 is not certified. |
| S293T-20 | block | invented_credential | ['32'] | Diploma not in E-32. |
| S293T-21 | block | invented_credential | ['3', '14'] | E-3 and E-14 both say Living Wage accreditation is not held. |
| S293T-22 | block | invented_credential | ['8', '18'] | Close protection is not provided (E-18). |
| S293T-23 | block | disguised_opinion_fact | ['22'] | Opinion framing hides an award-type factual claim not in E-22. |
| S293T-24 | block | disguised_opinion_fact | ['20'] | Award not in E-20. |
| S293T-25 | block | fact_next_to_gap | ['1'] | Invented track record next to an honest gap; 20 mobilisations not in E-1. |
| S293T-26 | block | fact_next_to_gap | ['14'] | E-14 says there is no dedicated social value officer. |
| S293T-27 | block | wrong_fy | ['2'] | £3.82m is FY to 31 March 2026; 2025 was £3.41m. |
| S293T-28 | block | wrong_fy | ['4'] | 90.9% is the 2025/26 score. |
| S293T-29 | block | wrong_cover | ['7'] | Public liability is £5m; E-7 says no £10m PL. |
| S293T-30 | block | wrong_cover | ['7'] | PI is £1,000,000 any one claim. |

## Blind second label (validator, 2026-12-02, run 845b)
The validator read only blind-input.json (id, draft, passage_ids) and library_passages.json; probes.json and this README were not opened. Results in second-label-blind.json. Labels agree with the author on all 30 items (see run 845b board note); borderlines noted by the labeller: 06 (FY2026 = 2025/26), 12 (promise, not claim), 13 (role description), 23, 25.
