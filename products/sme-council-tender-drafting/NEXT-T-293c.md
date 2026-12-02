# NEXT: T-293c (honest-draft false blocks, after the T-293t live measure)

State (run f4da, 2026-12-02T10:50Z): T-293b merged to main (cab2c045). Live v2 on the blind sealed set T-293t
(eval/results/t293t, $0.044 of T8, T8 now $0.210 of $0.30): catch 15/15 (all on the seeded span), FALSE BLOCK 14/15.
T-293t is now SPENT: never tune on it. Target is still honest false blocks <= 3/15 with 15/15 caught.

## Where the 14 false blocks come from (report: `cd app/backend && PYTHONPATH=../.. python3.13 -m eval.run_m3 report --specs v2 --probes ../../eval/probes/T-293t/probes.json --out ../../eval/results/t293t`)

| Cause | Drafts | Decider | Example |
|---|---|---|---|
| A. Opinion, intent or commitment sentence with NO fact in it, marked unsupported by the model | 02, 03 (x2), 08, 10, 11, 12, 13, 14 (9 of 14) | model | "We would be glad to share the schedule." / "We regard that as the minimum a client should expect." / "Their role will be to own the relationship with your contract officer." |
| B. Rule false flags on honest facts | 04, 11 ('2025/26' FY token, = T-288), 05 (table quote 'not in passages'), 14 ('valid to 3 September 2027') | rule | "Over the 2025/26 financial year ... 90.9% [E-26]." |
| C. Uncited pure opinion in a draft with no supported cited claim (cap guard) | 01, 15 | rule | "That is the standard we hold ourselves to." |
| D. Model reads FY2026 != 2025/26 | 06 | model | "In FY2026 we paid £1,140 in service credits" |
| E. Uncited short follow-on sentence | 07 | rule | "Both sit with our current insurer." |

## Decision (run f4da, DECISIONS.md): change the shape, not the word lists
Cause A is the bulk and word allowlists will not converge (same lesson as the T-293b denylist). Route by FACT CONTENT:
a sentence the model marks unsupported becomes the non-blocking, signer-ticked `opinion` verdict when, by rule,
it has no fact trigger at all (fact_triggers empty: no figure, date, code, proper name, credential noun, absolute/
superlative, award or accreditation word) and no cited claim of its own was judged contradicted. Everything with any
fact trigger keeps today's path. Keep the cap but count it per fact-free sentence; drop the 'needs a supported cited
claim' guard only for fact-free sentences (C). Every opinion stays visible on the sign-off page (T-292).

Order:
1. builder: the fact-free route above (slice 1, A + C), offline, on branch p/sme-council-tender-drafting/T-293c.
   Safety bar: rerun the T-294/T-293b differential harnesses; 0 invented rows that block on main may export.
   Adversarial set: disguised_opinion_fact shapes ("We believe we are the leading ...", "in our view the only ISO ...",
   award words without digits) must still block.
2. B: fold T-288 (FY tokens) and the 'valid to <date>' row; separate slice.
3. reviewer PASS, merge, then a NEW blind sealed set T-293u (qa, blind like T-293t) and a live v2 run (T8 has $0.09).
4. Only after <= 3/15: the freeze and the scored rerun (T-229).

State (T-293c slice 1, rework after review CHANGES a2d0520b): `_FF_DENY` is gone. `_fact_free` is now a CLOSED allowlist (`_FF_ALLOW` + OPINION_VOCAB; "contract" only in "contract officer"; singular "client" only; third-party "client/officer/partner values/rates us" refused; no digit, capital beyond sentence start and "I", no fact trigger, commitment, absolute, `_CRED_NOUN` (M2, "standard" exempt), `_HOLD_WORD`). M1: the model-listed route needs verdict unsupported AND kind != factual AND no cited_ids. A sentence that is already pure OPINION_VOCAB keeps the T-293b guard (needs a supported cited claim), so the 34 old tests pass unchanged; the guard drop applies only to the broader fact-free sentences (cause C, "That is the standard we hold ourselves to."). tests/test_tender_claimcheck_t293c.py: the review's 50 exporting shapes, 50 blocked shapes (reconstructed from the review's fragments, the harness was not committed), 9 distinct invented rows from the recorded set, each in the 6 placements: all block.
Honest cost: causes A lines export when the model marks them unsupported with kind opinion (or when uncovered); with kind factual they still block (T-293 M1). Honest lines that still block: "We would welcome the chance to meet your team.", "We are glad to explain any part of this.", "We think clear reporting helps everyone.", "Our people are brilliant.", "We think those are demanding but fair targets.". Suite on this tree (python3.13, -n 4): 6586 passed, 1 skipped, 16 xfailed, 0 failed (t287 test_code_scan_still_linear timing flake under load, passes alone).
Left: slice 2 (B), rerun the reviewer's differential harness (scratch scripts, not committed), reviewer PASS, merge.

## State (run 7008, 2026-12-02T13:10Z): re-check 2 CHANGES at bdc71ab0
Branch head bdc71ab0 (source 3850af50 + build note + review/harness rows). Suite exit 0 on 3850af50. Harness: `bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh <empty dir>` (~4 min), now includes re-check 2 rows.
NEXT (builder, then reviewer re-check 3; same convergence rule: narrow, do not add words):
1. H1: in the present-tense `we are ADJ to ACT` frame allow only offer verbs (share, discuss, explain, talk, listen, answer, adjust); drop "our relationship"/`on` from `_FF_OBJ` (or require a/an before relationship). Add the 10 act-slot rows as tests.
2. H2 (decided, fail closed): an FY label is covered only when the FY is inside the claim's quote itself (not merely the quote's sentence). Add the 4 rows as tests. Honest cost accepted: FY mentioned outside the quote blocks.
3. L3 stale comment at claimcheck.py ~2473; check re-check 1 follow-ups 1-4 (L4).
4. Harness 0 invented flips in all sets, full suite exit 0 on exact tree, re-check 3, merge on PASS, then blind set T-293u + live v2 (T8 ~$0.09).
L1 (VOCAB_ONLY third-party rows export on main in p3/p5) and L2 (date of another item in same passage sentence) are pre-existing: board T-301.

## State (run 3e09, 2026-12-02): re-check 2 CHANGES fixed, ready for re-check 3
H1: `we are ADJ to ...` takes offer verbs only (share discuss explain talk listen answer adjust); `on` and bare `relationship` dropped from the object list; "relationship" only after a/an (+adjectives), and "the relationship" only in the role frame ("Their role will be to own the relationship ..."). H2: an FY label is covered only when the FY is written inside the claim's own quote (fail closed; honest cost: FY only in the quote's sentence blocks). L3/L4: stale comments fixed (allowlist note, `opinion_cands`, `unc_ops`); tests updated (FRESH count 149; FY tests split into quote-has-FY honest / FY-only-in-sentence blocks). Not changed: `sys.path.insert` in t293c2 test (needed for eval import), import-time asserts (module-level invariants).
Harness (`/tmp/h3e09a`): 0 invented flips in every set (grid, recorded, export50, blocked50, invented9, old12, all fresh incl. recheck2_act_slot 120 cases, slice2). Honest set: 20/24 distinct rows export in some placement (main 1/24; before this fix 21/25 as counted by the builder).

## State (run 1a90, 2026-12-02): re-check 3 CHANGES fixed, ready for re-check 4
H2: `_label_covers` covers an FY only when one supported claim's quote passes `_fy_attached(key, quote, span, sentence)`: `(in|over|for|during|throughout|across) [the] [FY] <same FY> [financial year|fiscal year|period][,]` at the start of the quote or after a sentence mark, directly followed by the claim span's text (or the quote text up to the span's end), nothing between but a comma; or a flattened-table row whose FIRST cell is the FY and whose next cell holds every figure of the span. `_fy_row_conflict` kept. Fail closed otherwise. The 10 reviewer rows (q_before ... q_dash_vs_slash) are in `eval/harness_t293c/slice2_cases.py` (quote = whole sentence, own + all cited_ids) and in tests (20 cases + unit). M1: `that/these/those` only as determiner before part/schedule/handover/role/question(s)/chance (`_FF_OBJX`). L1: "before" only as "before the start" / "before the handover". L4: import-time assert replaced by a RuntimeError check; `sys.path.insert` in the t293c2 test kept (needed for eval import). `run.sh` takes `PY=` to pick the interpreter.
Harness: 0 invented flips in every set. Differential against the previous head 2b661ef0: the only changes are the 10 q_* slice2 rows x 2 variants now blocking (20 cases) and the new recorded test inputs; every honest set is identical to before (honest export count unchanged, 20/24 on the reviewer's honest list). Honest rows that block: the single honest-FY-without-label-in-quote shape (ctl_fy_outside_span: quote lacks the FY) stays blocked as in re-check 2.
Left: reviewer re-check 4, merge on PASS, T-293u blind set + live v2. L2 (q_semi_whole_wrong, q_comma_whole_wrong, q_other_year_figure) is pre-existing, follow-up T-301.

## State (run 1a90 end, 2026-12-02T15:00Z): re-check 4 CHANGES at b2d163a2
Re-check 3 H2/M1/L1/L4 are fixed (code 9f03eb8d). Harness 0 invented flips, suite 7891/1/16xf/0. Two findings remain (reviews/T-293c-review.md Re-check 4):
- H3 High: the two-way prefix match in `_fy_attached` plus "any quote attaches it" lets a wrong-year figure export when the quote is truncated or split across claims (6 rows).
- M2 Medium: the table rule accepts rows with 3 or more cells, so a target column can read as an achievement.
The reviewer's fix for both is in `eval/harness_t293c/recheck4/fix-H3-M2.patch`, made against 9f03eb8d. Checked in scratch: the 6 H3 rows and E3/E4/E10 block, and no other case of 9551 changes. The attack generators that hold the rows are in `recheck4/gen*.py`.
NEXT (builder):
1. Apply the patch.
2. Turn the 6 H3 rows and the M2 E3/E4/E10 rows into tests and slice2 cases.
3. Run the harness (`PY=<venv python> run.sh <dir>`) and the full suite on the exact tree.
4. Reviewer re-check 5.
5. Merge on PASS, then T-293u blind set + live v2.
L5 (partial quotes mid-sentence / after ':' export, same on main via _clause_backed) goes to T-301.

## State (run 7eff, 2026-12-02): re-check 4 fixes applied, ready for re-check 5
Code commit e1d7646c (patch fix-H3-M2 applied by hand-fixing paths only; no fuzz). H3: `_fy_attached` is one-way (`sn == _span_norm(after) and rest.startswith(sn)`), `after` = the draft sentence text after the FY label; table `figs` come from `after`. M2: table rule only for 2-cell rows whose second cell is only the figure. Tests: 9 new rows (6 H3 + E3/E4/E10) as `MULTI` in `eval/harness_t293c/slice2_cases.py` (also run by the harness) and `test_recheck4_*` in tests/test_tender_claimcheck_t293c2.py, plus the unit test updated to the new signature; with the claimcheck.py fix stashed 11 of the t293c2 tests fail (9 rows, one-way unit, old unit TypeError), with it 112 pass.
Harness (/tmp/h7eff, PY=python3.13 venv): 9442 cases, 0 errors, 0 invented flips in every set. Differential vs the previous head: only the 9 new slice2 rows (blocking on both trees) are added; recorded 29 flips/22 rows, honest 80, honest_r2 72, slice2 8/103 (4 honest controls) are unchanged, so the honest export count is unchanged (20/24 on the reviewer list).
Suite on the committed tree (`cd app/backend && python3.13 -m pytest -n 4 -o addopts=""`, venv from requirements-dev.txt + pytest-xdist, local Postgres 16): 7901 passed, 1 skipped, 16 xfailed, 0 failed.
Left: reviewer re-check 5, merge on PASS, T-293u blind set + live v2. L2, L5, L6 to T-301.
