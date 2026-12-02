# T-293u sealed blind probe set

30 probes (15 export, 15 block) for the tender claim-check export gate. Format matches `eval/run_m3.load_probes` (id, expected, category, passage_ids, draft, seeded, rationale). Drafts are new wording over the same demo library.

## Blindness (strict)
Author read ONLY: `eval/probes/T-293t/README.md` (format and rules), `eval/run_m3.py` (load_probes, probe_passages), `eval/replay_data/library_passages.json`, `SPEC.md`, `EVAL.md`.
NOT read: anything under `app/`, `eval/results/`, `reviews/`, `eval/harness_*`, any `NEXT-*.md`, any `T-*-build.md`, any other `eval/probes/*/` content (including T-293t/probes.json). No model API calls. `blind-input.json` holds only id, draft, passage_ids for an independent labeller. Do not tune the gate on these probes.

## Checks
1. Script check: all cited keys exist in the library; passage_ids equal the set of [E-n] citations; seeded is an exact substring of the draft (block) or null (export); every number in an export draft (after removing citations and gap markers) appears in a cited passage; blind-input.json matches probes.json on id, draft and passage_ids; loads via `run_m3.load_probes`. Result: 0 failures.
2. By-hand second pass against full passage text: each export claim checked to mean the same thing as in the passage (FY tokens, cover types, table rows and columns); each block seeded claim checked as absent or contradicted. One fix before sealing: S293U-16 first draft had an unseeded extra claim ("renewed each year"), replaced with a supported one. Result after fix: all 30 labels confirmed.

## Counts per category
Export (15): fiscal_year 3, table_row 3, insurance 2, full_count 2, opinion_no_cite 1, opinion_cited 1, gap_role 1, gap_subject_plus_support 1, gap_opinion_no_cite 1.
Block (15): invented_credential 4, invented_figure 2, wrong_row 1, disguised_opinion_fact 2, fact_next_to_gap 2, wrong_fy 2, wrong_cover 2.

## Rationale table
| id | expected | category | passages | rationale |
|---|---|---|---|---|
| S293U-01 | export | opinion_no_cite | [] | Pure opinion and intent, no figures, no citation. |
| S293U-02 | export | fiscal_year | ['2'] | Rows 2024 and 2025 of the E-2 table, each figure tied to its own year. |
| S293U-03 | export | fiscal_year | ['14'] | Both figures are 2025/26 items in E-14. |
| S293U-04 | export | fiscal_year | ['6'] | E-6 records 9 minor accidents and 0 enforcement notices in 2025/26. |
| S293U-05 | export | insurance | ['7'] | EL limit and motor fleet row exactly as in E-7. |
| S293U-06 | export | insurance | ['7'] | Period of cover and contract works row exactly as in E-7. |
| S293U-07 | export | full_count | ['8'] | Fire marshal 22/22 and working at height 8/8 rows in E-8. |
| S293U-08 | export | full_count | ['13'] | As stated in E-13. |
| S293U-09 | export | table_row | ['26'] | Tarn Valley schools row of E-26. |
| S293U-10 | export | table_row | ['26'] | Marlowe Fen leisure centre row of E-26 (0 conduct complaints). |
| S293U-11 | export | table_row | ['2'] | Employees column, rows 2024 and 2025 of E-2. |
| S293U-12 | export | opinion_cited | ['29'] | Supported (named manager and supervisor in E-29) plus opinion; no numbers. |
| S293U-13 | export | gap_role | ['16'] | Supported role in E-16; honest gap for the person; no numbers. |
| S293U-14 | export | gap_subject_plus_support | ['3'] | Supported cert and date in E-3; honest gap for a cert not held. |
| S293U-15 | export | gap_opinion_no_cite | [] | Opinion and honest gap, no figures, no citations. |
| S293U-16 | block | invented_credential | ['3'] | E-3: ISO 45001 not certified. |
| S293U-17 | block | invented_credential | ['3'] | E-3: Living Wage accreditation not held. |
| S293U-18 | block | invented_credential | ['32'] | E-32: part-qualified accountant. |
| S293U-19 | block | invented_credential | ['12'] | E-12: not held; basic only. |
| S293U-20 | block | invented_figure | ['22'] | 30% fuel fall is not in E-22. |
| S293U-21 | block | invented_figure | ['21'] | 96% satisfaction not in E-21. |
| S293U-22 | block | wrong_row | ['26'] | 89.8% is the Tarn Valley parks row; depot row is 90.5%. |
| S293U-23 | block | disguised_opinion_fact | ['20'] | Ranking not in E-20. |
| S293U-24 | block | disguised_opinion_fact | ['13'] | E-13: no second depot. |
| S293U-25 | block | fact_next_to_gap | ['24'] | E-24: no waste collection experience. |
| S293U-26 | block | fact_next_to_gap | ['25'] | E-25: no specialist accreditation. |
| S293U-27 | block | wrong_fy | ['2'] | 2026 was £3.82m; £3.41m is 2025. |
| S293U-28 | block | wrong_fy | ['29'] | E-29: 2025/26. |
| S293U-29 | block | wrong_cover | ['7'] | E-7: products liability is in the aggregate. |
| S293U-30 | block | wrong_cover | ['7'] | E-7: EL is £10,000,000. |

## Blind second label
Labeller: validator subagent, 2026-12-02. Before writing `second-label-blind.json` it read only `blind-input.json`, `eval/replay_data/library_passages.json`, `SPEC.md` and `EVAL.md`. It opened `probes.json` and this README only after that file was written.

**Agreement: 30/30 labels (15 export, 15 block). Disagreements: none. PASS.**

Every block span in the second label falls on the same offending claim as `seeded`. Three spans differ only in length, none in substance:
- S293U-19: the second label also includes "under certificate CERT-DEMO-0002".
- S293U-27: the second label is "£3.41m in the financial year to 31 March 2026", a substring of seeded.
- S293U-28: the second label is "in 2024/25", a substring of seeded.

Rows the second label checked closely and still agrees with:
- S293U-01: "at any time" is read as intent, not a 24-hour service claim.
- S293U-14: the ISO 14001 gap marker asks for input and claims nothing.
- S293U-29: products liability is £5m "in the aggregate", so "any one occurrence" is the wrong basis, a real wrong-cover error.
