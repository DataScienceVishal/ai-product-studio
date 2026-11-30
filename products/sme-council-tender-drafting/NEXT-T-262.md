# NEXT: T-262 part 1 (fix run, 2026-11-30)

State: branch p/sme-council-tender-drafting/T-262. Review CHANGES C1 and C2 addressed in claimcheck.py (`_uncovered_clause`, `_heading_prefix`, `_COMMIT_CLAUSE`, `_HEAD_COMMIT`):
- C1: line-initial headings (segment ended by newline, " - ", ":" and heading-shaped: <=12 words outside brackets, no predicate/commitment word, pronouns/calendar words/will/shall allowed, digits allowed because fact_triggers still checks figures) are dropped; a segment after a heading's own separator continues it; a leading all-capitalised name phrase is exempt (F03). Reason text has whitespace collapsed (review suggestion 3).
- C2: conjunctions no longer end a run; `_COMMIT_CLAUSE` adds include*/unlimited/complimentary/dedicated/same-day/uniquely/unique/only/offer*/cover*/provide*/superlatives. Used only for the clause check (main's `_COMMIT` unchanged so heading exemptions are not tightened).
- Replay metric: `unchecked_non_seeded` in score_seeded_claims false_flags (E4); `unchecked` and `partial_clause_flags` per scenario in E2.
Tests: tests/test_tender_claimcheck_t252.py (+16 cases, 109 total there). Full backend suite on this tree: 2529 passed, 1 skipped, 2 xfailed, 0 failed.
Replay (offline, main vs branch): E4 A/B unchecked on non-seeded 0/0 vs 0/0 (seeded caught 40/40 both). E2 rule6 unchecked A 36 -> 37, B 39 -> 40 (partial-clause flags 1 / 2 remaining: honest-looking "Proposed team model: a mix of licensed ... drafted from our existing models" and "... 4 hours' notice) for short-notice cover" lines, where part of the sentence is genuinely uncovered).
Left: reviewer re-review, merge. Parts 2-3 of T-262 stay open. Suggestions 1, 2, 4 of the review not done.
