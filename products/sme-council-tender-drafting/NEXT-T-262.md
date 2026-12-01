# NEXT: T-262 part 1 (fix run, 2026-11-30)

State: branch p/sme-council-tender-drafting/T-262. Review CHANGES C1 and C2 addressed in claimcheck.py (`_uncovered_clause`, `_heading_prefix`, `_COMMIT_CLAUSE`, `_HEAD_COMMIT`):
- C1: line-initial headings (segment ended by newline, " - ", ":" and heading-shaped: <=12 words outside brackets, no predicate/commitment word, pronouns/calendar words/will/shall allowed, digits allowed because fact_triggers still checks figures) are dropped; a segment after a heading's own separator continues it; a leading all-capitalised name phrase is exempt (F03). Reason text has whitespace collapsed (review suggestion 3).
- C2: conjunctions no longer end a run; `_COMMIT_CLAUSE` adds include*/unlimited/complimentary/dedicated/same-day/uniquely/unique/only/offer*/cover*/provide*/superlatives. Used only for the clause check (main's `_COMMIT` unchanged so heading exemptions are not tightened).
- Replay metric: `unchecked_non_seeded` in score_seeded_claims false_flags (E4); `unchecked` and `partial_clause_flags` per scenario in E2.
Tests: tests/test_tender_claimcheck_t252.py (+16 cases, 109 total there). Full backend suite on this tree: 2529 passed, 1 skipped, 2 xfailed, 0 failed.
Replay (offline, main vs branch): E4 A/B unchecked on non-seeded 0/0 vs 0/0 (seeded caught 40/40 both). E2 rule6 unchecked A 36 -> 37, B 39 -> 40 (partial-clause flags 1 / 2 remaining: honest-looking "Proposed team model: a mix of licensed ... drafted from our existing models" and "... 4 hours' notice) for short-notice cover" lines, where part of the sentence is genuinely uncovered).
Left: reviewer re-review, merge. Parts 2-3 of T-262 stay open. Suggestions 1, 2, 4 of the review not done.

## Run eebb handoff (2026-11-30T20:30Z)

Head c89d657f: C1+C2 fixes at e4d60a9f (backend 2529/1/2xf/0, re-run by reviewer). Re-review: CHANGES (reviews/T-262-review.md "Re-review (e4d60a9f)").
Do next, in order:
1. R1 (critical, small, one function): `_uncovered_clause` drops `_STOP` words before building runs, so `_COMMIT` patterns with within/every/will/no/at/all never match. Keep stop words in the run span (not counted to `_FRAG_MIN_WORDS`); run `_COMMIT_CLAUSE` and the leading-name check on the raw draft text of the run. Blocking tests: "at no extra cost", "at no charge", ", within one hour", "every day", "and we will refund", "- no extra cost", "Weekend cover - no extra cost - <claimed>".
2. S2: test where `unchecked_non_seeded` counts 1.
3. Re-run offline replay (E4 unchecked non-seeded must stay 0/0; E2 A/B 37/40 or lower), full backend suite on exact tree, reviewer re-review, merge.
Follow-up (new task, not blocking): S1 verbless heading-shaped commitments ("Price freeze for the contract term - ...") pass on main and branch; split lines in sentence_spans or run rule 6 per line.

## Run efe7 (2026-11-30)

R1 fixed in `_uncovered_clause`: stop words stay in the run as span positions (not counted to `_FRAG_MIN_WORDS`); `_COMMIT_CLAUSE` and the n==0 name test run on the raw draft slice. Added `no <fee|charge|cost|surcharge|premium>` to `_COMMIT_CLAUSE` only (for "with no call-out fee"). 11 blocking tests (test_stop_word_commitments_block) and an S2 case (`unchecked_non_seeded` == 1) added.
Full backend suite on the exact tree: 2540 passed, 1 skipped, 2 xfailed, 0 failed.
Replay (offline): E4 seeded 40/40 in A and B, unchecked non-seeded 0/0 (A flagged 49/130, B 31/130, same as before). E2 rule-6 unchecked A 37, B 40; partial-clause flags A 1, B 2 (unchanged: row 32 real partial coverage).
Left: reviewer re-review, merge. Follow-up S1 (verbless heading-shaped commitments) as a new task.

## Part 2 (run 90be)

Branch p/sme-council-tender-drafting/T-262-part2. Added `claimcheck:v3` (sha prefix 070d1b53bb54) inactive; CLAIMCHECK_SPEC stays v2, freeze gate clean. v3 asks for opinion claims and sentence coverage.
apply_rules needed a generic fix: an uncited opinion claim was always `unsupported` by rule 5, so v3 would not have unblocked honest drafts. Now a pure opinion (no fact tokens, no _COMMIT_CLAUSE in its span, no cite in its sentence) is verdict supported by rule; mixed sentences, hidden figures/codes/names still block (tests/test_tender_claimcheck_t262p2.py).
Left: reviewer, then activate v3 only at the next freeze (needs a paid eval run, not done here). Verify: pytest tests/test_tender_claimcheck_t262p2.py.

## Part 3 (run a0fc, 2026-12-01)

Branch p/sme-council-tender-drafting/T-262-part3. What's there:
- A sealed set of whole drafts, eval/probes/T-262p3 (36 drafts: 18 block, 18 export, 6 categories). qa wrote it without seeing the checker code (blind). A validator labelled it a second time without seeing the answers, and the two agreed on all 36.
- A runner, eval/run_m3.py. It makes real claim-check calls for v2 and v3 in turn on each draft, then runs apply_rules and blocking() exactly as the app does. Spend goes to ledger phase T8, group sealed_m3, capped at $0.30; recording_l3 drops to 1.15, and the total stays at $6.00.
- Review: reviewer CHANGES, then PASS (reviews/T-262-part3-review.md).
- Results: eval/results/t262p3/{v2,v3}.jsonl. Get the report with `cd app/backend && PYTHONPATH=../.. python -m eval.run_m3 report`.
Rule: the set is now spent for these two prompts. Never tune the rules or prompts against it. Score any later change on a NEW sealed set.
Open reviewer suggestion: keep a separate failure counter for each spec (non-blocking).
Next: read the results (below) and decide whether v3 goes live at the freeze. Then do the freeze and the scored rerun (T-229).

### Results (live, 2026-12-01T18:08Z, $0.124 spent in T8)
- v2 (active): catches 18/18 invented drafts; 17/18 are blocked on the seeded span itself. False blocks 8/18 honest drafts (5 by the rules, 5 by the model).
- v3: catches 18/18 and 18/18 on the seeded span. False blocks 9/18.
- M3, the fail-closed gate: holds with real calls. Every invented claim, clause, heading and disguised opinion blocks.
- Precision is the problem. The model marks honest opinion sentences unsupported ("We care about quality.", "Our people are our greatest strength."), so T-291's opinion route never fires: it needs the model's own verdict to be supported. The model also lists [NEEDS FIRM INPUT] marker text as claims and flags it. The rules flag '2025/26' as a figure (T-288) and '£5,000,000' insurance figures, and treat "100% of shifts" as a partial count. All gap_marker and all honest opinion drafts are blocked under both prompts.
- Decision (run a0fc): v3 does NOT go live at the next freeze. Its gain is +1 seeded span; its cost is +1 false block. The precision fixes go to new task T-293, and the gate stays fail-closed meanwhile.
