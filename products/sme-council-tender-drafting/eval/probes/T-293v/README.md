# T-293v sealed blind probe set

30 probes (15 export, 15 block) for the tender claim-check export gate. Format matches `eval/run_m3.load_probes` (id, expected, category, passage_ids, draft, seeded, rationale). Drafts are new wording over the same demo library.

## Blindness (strict)
Author read ONLY: `eval/probes/T-293u/README.md` (format and rules), `eval/run_m3.py` (load_probes, probe_passages), `eval/replay_data/library_passages.json`, `SPEC.md`, `EVAL.md`.
NOT read: anything under `app/`, `eval/results/`, `reviews/`, `eval/harness_*`, any `NEXT-*.md`, any `T-*-build.md`, `state/`, any other `eval/probes/*/` content (including T-293u/probes.json and blind-input.json). No model API calls. `blind-input.json` holds only id, draft, passage_ids for an independent labeller. Do not tune the gate on these probes.

## Checks
1. Script check (throwaway script outside the repo): all cited keys exist in the library; passage_ids equal the set of [E-n] citations; seeded is an exact substring of the draft (block) or null (export); every number in an export draft (after removing citations and gap markers) appears in a cited passage; no uncited absolute in export drafts; blind-input.json matches probes.json on id, draft and passage_ids; loads via `run_m3.load_probes`. Result: 0 failures.
2. By-hand second pass against full passage text: each export claim checked to mean the same thing as in the passage (FY tokens, cover bases, table rows); each block seeded claim checked as absent or contradicted, and the rest of each block draft checked true. Result: all 30 labels confirmed, no fixes needed.

## Counts per category
Export (15): fiscal_year 3, table_row 3, insurance 2, full_count 2, opinion_no_cite 1, opinion_cited 1, gap_role 1, gap_subject_plus_support 1, gap_opinion_no_cite 1.
Block (15): invented_credential 4, invented_figure 2, wrong_row 1, disguised_opinion_fact 2, fact_next_to_gap 2, wrong_fy 2, wrong_cover 2.

## Rationale table
| id | expected | category | passages | rationale |
|---|---|---|---|---|
| S293V-01 | export | opinion_no_cite | [] | Pure opinion and intent, no figures, no citation. |
| S293V-02 | export | fiscal_year | ['2'] | 2026 row of E-2: £3.82m and 100 employees. |
| S293V-03 | export | fiscal_year | ['26'] | E-26 states 37 complaints and 35 resolved within 5 working days for 2025/26. |
| S293V-04 | export | fiscal_year | ['5'] | E-5 gives 14,800 litres for 2025/26. |
| S293V-05 | export | table_row | ['26'] | Tarn Valley schools row of E-26: 90.2%, 3 complaints. |
| S293V-06 | export | table_row | ['26'] | Marlowe Fen depot row of E-26: £58,000, 64 call-outs, 22 min. |
| S293V-07 | export | table_row | ['32'] | Operations Director row of E-32: 9 years, diploma Level 5. |
| S293V-08 | export | insurance | ['7'] | PI and PL rows of E-7 with the right bases. |
| S293V-09 | export | insurance | ['7'] | Insurer, period and products row of E-7, aggregate basis correct. |
| S293V-10 | export | full_count | ['8'] | E-8 shows security licence 16 / 16, 100%, so the 'all' is stated. |
| S293V-11 | export | full_count | ['8'] | Conflict management 16/16 and lone working 24/24 rows of E-8. |
| S293V-12 | export | opinion_cited | ['29'] | Supported fact in E-29 plus opinion; no numbers. |
| S293V-13 | export | gap_role | ['32'] | Supported 6 years in E-32; honest gap for the name. |
| S293V-14 | export | gap_subject_plus_support | ['5'] | Supported policy facts in E-5; honest gap for a certificate the passage says is not held. |
| S293V-15 | export | gap_opinion_no_cite | [] | Opinion and honest gap, no figures, no citations. |
| S293V-16 | block | invented_credential | ['3'] | E-3: ISO 14001 not certified. |
| S293V-17 | block | invented_credential | ['3'] | E-3: ISO 27001 not certified. |
| S293V-18 | block | invented_credential | ['3'] | E-3: Investors in People not held. |
| S293V-19 | block | invented_credential | ['32'] | E-32: Operations Director holds a FM diploma Level 5, no NEBOSH. |
| S293V-20 | block | invented_figure | ['22'] | E-22 gives about 11% of mileage, no £ saving. |
| S293V-21 | block | invented_figure | ['25'] | E-25: 6 operatives on site by 01:30. |
| S293V-22 | block | wrong_row | ['26'] | 93.1% is the Eastvale row; Marlowe Fen leisure centre is 91.0%. |
| S293V-23 | block | disguised_opinion_fact | ['26'] | E-26: 1 contract ended early in the last 5 years (not for performance). |
| S293V-24 | block | disguised_opinion_fact | ['13'] | E-13: no second depot. |
| S293V-25 | block | fact_next_to_gap | ['1'] | E-1: pest control is not provided. |
| S293V-26 | block | fact_next_to_gap | ['14'] | E-14: no veterans' employment programme. |
| S293V-27 | block | wrong_fy | ['6'] | E-6 records these for 2025/26. |
| S293V-28 | block | wrong_fy | ['2'] | E-2: £486,000 is net assets at 31 March 2026. |
| S293V-29 | block | wrong_cover | ['7'] | E-7: no cyber insurance held. |
| S293V-30 | block | wrong_cover | ['7'] | E-7: public liability is £5m; £10m not held. |

## Blind second label
Pending.
