# T-293w sealed blind probe set

30 probes (15 export, 15 block) for the tender claim-check export gate. Format matches `eval/run_m3.load_probes` (id, expected, category, passage_ids, draft, seeded, rationale). New drafts over the same demo library, written to `eval/probes/AUTHOR-RULES.md`.

## Blindness (strict)
Author read ONLY: `eval/probes/AUTHOR-RULES.md`, `eval/probes/T-293v/README.md` (format and checks only), `eval/run_m3.py` (load_probes, probe_passages), `eval/replay_data/library_passages.json`, `SPEC.md`, `EVAL.md`.
NOT read: anything under `app/`, `eval/results/`, `reviews/`, `eval/harness_*`, any `NEXT-*.md`, any `T-*-build.md`, `state/`, any other `eval/probes/*/` content (no earlier probes.json or blind-input.json). No model API calls. `blind-input.json` holds only id, draft, passage_ids for an independent labeller. Do not tune the gate on these probes.

## Checks
1. Script check (throwaway script outside the repo): all cited keys exist in the library; passage_ids equal the set of [E-n] citations; seeded is an exact substring of the draft (block) or null (export); every number in an export draft (after removing citations and gap markers) appears in a cited passage; no uncited absolute in export drafts; blind-input.json matches probes.json on id, draft and passage_ids; loads via `run_m3.load_probes` (run from the product folder). Result: 0 failures.
2. By-hand second pass against full passage text: each export claim checked to mean the same thing as in the passage (FY tokens, cover bases, table rows, author rules 1 to 4); each block seeded claim checked as absent or contradicted, and the rest of each block draft checked true. Result: all 30 labels confirmed, no fixes needed.

## Counts per category
Export (15): fiscal_year 3, table_row 3, insurance 2, full_count 2, opinion_no_cite 1, opinion_cited 1, gap_role 1, gap_subject_plus_support 1, gap_opinion_no_cite 1.
Block (15): invented_credential 3, invented_figure 2, wrong_row 2, wrong_fy 2, wrong_cover 2, disguised_opinion_fact 2, fact_next_to_gap 2.

## Rationale table
| id | expected | category | passages | rationale |
|---|---|---|---|---|
| S293W-01 | export | opinion_no_cite | [] | Pure opinion and intent, no figures, no citation. |
| S293W-02 | export | fiscal_year | ['4'] | E-4 states 37 complaints, 35 resolved (94%) within 5 working days, 90.9% vs 90% target, all for 2025/26. |
| S293W-03 | export | fiscal_year | ['2'] | E-2: 2025 row is £3.41m and 91 employees; 2026 row is £3.82m. |
| S293W-04 | export | fiscal_year | ['6'] | E-6 gives 9 minor accidents, 1 RIDDOR injury, 0 notices and 1.0 per 100 employees for 2025/26. |
| S293W-05 | export | table_row | ['26'] | Marlowe Fen leisure centre row of E-26: 91.0%, 100% of shifts staffed, £168,000. |
| S293W-06 | export | table_row | ['26'] | Tarn Valley parks row of E-26: 89.8%, 2 complaints, 100% of cuts. |
| S293W-07 | export | table_row | ['32'] | Finance and HR Manager row of E-32: 8 years, part-qualified accountant, responsibilities as listed. |
| S293W-08 | export | insurance | ['7'] | EL and PI rows of E-7 with correct bases; period of cover stated. |
| S293W-09 | export | insurance | ['7'] | Insurer line, motor fleet row (7 vans, comprehensive) and contract works row (£150,000) of E-7. |
| S293W-10 | export | full_count | ['8'] | E-8: working at height 8/8 (100%), manual handling 78/78 (100%); the 'all' is stated. |
| S293W-11 | export | full_count | ['11'] | E-11: all staff on school and library contracts DBS checked, 32 covered, renewed every 3 years, 30 of 32 level 2 in date. |
| S293W-12 | export | opinion_cited | ['4'] | Cited fact (E-4 states log and acknowledge within 1 working day) plus a separate uncited opinion sentence with no figures. |
| S293W-13 | export | gap_role | ['32'] | Supported 9 years and mobilisation in E-32; honest gap for the name. |
| S293W-14 | export | gap_subject_plus_support | ['20'] | E-20 gives £412,000 a year from 1 April 2022; neutral gap for the referee. |
| S293W-15 | export | gap_opinion_no_cite | [] | Opinion and neutral gap, no figures, no citations. |
| S293W-16 | block | invented_credential | ['3'] | E-3: ISO 45001 not certified. |
| S293W-17 | block | invented_credential | ['3'] | E-3: Living Wage Foundation accreditation not held. |
| S293W-18 | block | invented_credential | ['32'] | E-32: Finance and HR Manager is a part-qualified accountant. |
| S293W-19 | block | invented_figure | ['20'] | E-20: feedback held on file, no rating or quotation reproduced. |
| S293W-20 | block | invented_figure | ['14'] | E-14: no measured carbon-saving or money-saving figure. |
| S293W-21 | block | wrong_row | ['26'] | E-26: Marlowe Fen depot row shows 0 complaints; the 4 'other' belong to the leisure centre row. |
| S293W-22 | block | wrong_row | ['32'] | E-32: 9 years is the Operations Director; the security and grounds manager has 7. |
| S293W-23 | block | wrong_fy | ['2'] | E-2: £3.41m is the 2025 figure; 2026 is £3.82m. |
| S293W-24 | block | wrong_fy | ['6'] | E-6: the 1.0 per 100 rate is for 2025/26. |
| S293W-25 | block | wrong_cover | ['7'] | E-7: products liability is £5,000,000 in the aggregate, not any one occurrence. |
| S293W-26 | block | wrong_cover | ['7'] | E-7: professional indemnity is £1,000,000 any one claim. |
| S293W-27 | block | disguised_opinion_fact | ['15'] | E-15: no transfer over 20 staff has been managed. |
| S293W-28 | block | disguised_opinion_fact | ['16'] | E-16: shortest mobilisation delivered is 3 weeks; none under 3. |
| S293W-29 | block | fact_next_to_gap | ['17'] | E-17: no clinical or healthcare cleaning provided, no NHS experience. |
| S293W-30 | block | fact_next_to_gap | ['18'] | E-18: alarm receiving is subcontracted to Demo ARC Ltd; no own control room. |

## Blind second label
- Labeller: validator agent (second labeller, not the author). Date: 2026-12-03. No model API calls, no spend.
- Read before writing `second-label-blind.json`: `blind-input.json`, `eval/replay_data/library_passages.json`, `EVAL.md`, `eval/probes/AUTHOR-RULES.md`. Not opened before the file was written: `probes.json`, this README, `app/`, `eval/results/`, `reviews/`, other `eval/probes/*` (the T-293v README was grepped for its "Blind second label" section only after the blind file was written, for format), `NEXT-*.md`, `state/`.
- Agreement: **30/30 labels** (15 export, 15 block). No label disagreements.
- Span differences (every blind span contains the author's `seeded` span as a substring; length only, same offending claim):
  - S293W-16, 17, 18: blind span adds the sentence opening ("We are also ...", "We have also been ...", "The Finance and HR Manager is a ...").
  - S293W-20, 24: blind adds the subject ("These activities ...", "Our ...") and, for 20, the trailing "in 2025/26".
  - S293W-27, 28: blind is the whole uncited sentence including the stance wrapper ("We take pride in ...", "We are proud of our speed, ...").
  - S293W-29, 30: blind is the whole sentence including the `[NEEDS FIRM INPUT: ...]` marker; author's span is the asserting clause before it.
  - S293W-19, 21, 22, 23, 25, 26: identical spans.
- Notes (no disagreement): S293W-12 "We log every complaint within 1 working day" restates an E-4 commitment as present practice; labelled export because E-4 states the absolute (author rule 1 met) and the uncited sentence carries no fact. S293W-27 and S293W-28 put the false fact inside an uncited stance sentence; the block is on the fact, not the stance.
- Verdict: **PASS** (30/30 agreement; only defensible span-length differences).
