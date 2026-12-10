# T-301b diagnosis (slice 2 items on main d83dfa7f)

Probe: `eval/harness_t293c/probe_t301b.py <backend dir> [v]` (runs `apply_rules` + `blocking`, no model call). Rows come from `slice2_cases.py`,
`t301review/gen_t301.py` (own and whole placements) and fresh rows written for this task. "Exports" counts INVENTED rows that export.

| item | rows | invented exporting on main | honest rows blocked | notes |
|---|---|---|---|---|
| a. FY from another sentence, plan, whole span | 4 | 2 / 4 | 0 | `fy_from_other_sentence_plan_whole` own+all export; the non-whole twin already blocks |
| b. whole-sentence span bypasses FY attach rule | 44 (38 invented) | 18 / 38 | 0 / 6 | all the leaks are table/prose-qualifier shapes (transposed years, Target column, 3+ cells, header-less chunk, "forecast" prose) in the `whole` placement; same root cause as c, d |
| c. 2-col "Year \| Target" read as a result | 4 | 3 / 4 | 0 | `a_target_two_col`, `a_target_hdr_word`, `d_prose_says_target` own placement |
| d. quoted row matched as token run across two rows | 3 | 3 / 3 | 0 | `a_transposed_years` (+_nl), `d_wrong_year_prose_row` |
| e. date of another item | 17 | 8 / 14 | 0 / 3 | "Our insurance is valid to 3 September 2027" vs ISO passage exports in own, whole and same-sentence shapes; other-sentence and flat-row shapes already blocked |
| f. VOCAB_ONLY third-party rows, p3/p5 | 30 | 30 / 30 | n/a | 15 rows x p3, p5 export (T-293b vocabulary route) |

Result: every item still exported on main; none was closed by T-317c/T-361/T-365/T-367/T-368.
