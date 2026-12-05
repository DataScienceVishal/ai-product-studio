# T-347 r2 build note (reviewer CHANGES addressed)

Code: `app/backend/app/tender/claimcheck.py` (`_t_future`, `_t_metric_bound`, `_t_quote_future`, `_now_year`). Tests: `app/backend/tests/test_tender_claimcheck_t347.py` (clock pinned to 2026 by an autouse fixture).

## What changed
1. **Own-metric words are not future words.** `_t_future` removes the claim's metric words from the clause span before `_T_FUT` runs, so "Planning applications decided", "Scheduled collections", "Project pipeline value" and "Targets met" export. Added should/could/might to `_T_FUT`.
2. **Metric binding is all-words.** The earlier clause must name every one of the claim's last three metric words (stems), and the word just before the metric must not be a qualifier of its own ("Missed collections" is not "Collections", "Repairs reported" is not "Repairs completed"). Linear scan.
3. **"by <year>"** now means `year >= now_year` only (`_now_year()`, patchable). Also any year after the current year in the span reads as future. "£2.97m by 2024" exports.
4. **Done (was small): the quote's own trend route** ("rising to 14 by 2027", "should reach ... in 2027") now runs the same future check (`_t_quote_future`).

## Evidence (offline, main = origin/main worktree)
| Set | main blocked | branch blocked | block->export | export->block |
|---|---|---|---|---|
| T-304-r1-attack (145) | 140 | 144 | 0 | m04, f03, r3x-24, r2-20 |
| T-293e-attack (187) | 173 | 173 | 0 | 0 |
| T-347-variants (35: 25 attack, 10 honest) | 5 | 27 | 0 | 22 attack rows |

All 25 reviewer attack variants block; the 2 honest variants that block on branch also block on main ("... in 2023 and £2.97m in 2024.", "Recycling: 40% (2023), 52% (2024).") so nothing new. The 5 reviewer honest council rows and the by-2024 rows are tests and export.

## Follow-ups
- The two pre-existing honest false blocks above (same on main) are untouched.
- A qualifier more than one word before the metric ("Total missed collections") is not caught by the adjacency rule; the all-words rule covers most shapes.
