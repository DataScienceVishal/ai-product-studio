# T-325 review: demo gate close-out (EVAL amendment, DEMO-SCRIPT, SALES-SHEET, gate-coverage)

Reviewer, 2026-12-04. Branch `p/sme-council-tender-drafting/T-325`, `git diff main...HEAD`: 4 files, docs only. Offline: no model call, no spend, no test run needed (no code changed).

**Verdict: CHANGES** (four small text fixes, C1 to C4; the core finding is sound and independently reproduced).

## Summary

The headline is right and I reproduced it from the raw data. The docs are honest: the 8-of-11 escape is stated in all three places, 40/40 is framed as planted wrong facts, "not zero risk" appears, synthetic packs and the fictional firm are stated, no price, nothing contacts anyone. All UI names in the demo script exist in `app/frontend/src/pages/tender.tsx`. The G3 "not met" statement is accurate. Four fixes are needed: one count is wrong by one, two lines in the walk-through still overclaim, one comparison in EVAL is wrong for T-323, and one referenced question does not exist yet.

## Independent re-verification (script on eval/results/L4/E2.jsonl and E2.review_sheet.qa.csv)

- 45 drafts, 470 claims: 410 `supported`, 59 `unsupported` (47 rule, 12 model), 1 `unchecked`, 0 contradicted, 0 opinion. Matches gate-coverage.
- Drafts with at least one non-supported claim: **34 of 45**. Matches.
- Unsupported per flagged draft: 20 with 1, 8 with 2, 4 with 3, 1 with 4, 1 with 7 (sum 59). Matches.
- The `unchecked` claim is in `S09-grounds-brackenholt-town:1.2` (that draft also has 1 unsupported). Matches.
- qa sheet rows with `supported_yes_no = no` in rows 1-100: 5, 13, 48, 49, 71, 84, 86, 96, 97, 98 (10), plus row 26 (checker's reading). Recorded verdict of the covering claim: **unsupported for 71, 84, 98; supported for 5, 13, 26, 48, 49, 86, 96, 97**. So 3 flagged, 8 silent, 0 hard block. Matches.
- Rows 26 (`S01:4.1`, 9/9 supported) and 96 (`S09:3.2`, 7/7 supported) sit in drafts with zero flags. Matches.
- Flagged rows in the 100-row sample: 7, 12, 31, 47, 62, 80 (qa yes) plus 71, 84, 98 = 9; 6 of 9 fine. Matches.

Other numbers checked against sources: A6c 10 / 11 (row 26), 0 contradicted (EVAL Results (L4), T-229-L4-checker.md lines 17-18, 31); A8 0.600 (18/30), 12 misses none invented (checker line 10); A6a 40/40, 10/10 per type number/client/date/accreditation (E4.score.json), false-flag 0.115 = 15/130; completeness S05:Q2, S05:Q4, S01:2.1 (EVAL line 105); v4 and v5 DO NOT FREEZE (T-323-T9-check.md, T-324-live-check.md); `DRAFT_SPEC = DRAFT_SPEC_V2` (draft.py:289); v2 spread 0.333 and gap +0.042 in T-324 (live-check section 5); T-315 set seeded invented facts (T-315-review.md line 22); 102 staff, three fictional councils (SPEC.md:78); S04/S08/S12 demo packs (SOURCES.md:23-38).

## Critical issues (must fix before merge)

**C1. Flag count is 60, not 59.** 59 `unsupported` + 1 `unchecked` = 60 non-passing claims. The 59 figure is the attestation count, which gate-coverage uses correctly.
- `EVAL.md:133`, item (3): "(59 flagged of 470: 58 `unsupported`-attestable plus 1 `unchecked` hard block, S09:1.2)". Fix: "(60 flagged of 470: 59 `unsupported`, all attestable, plus 1 `unchecked` hard block in S09:1.2, whose draft also holds one of the 59)".
- `gtm/DEMO-SCRIPT.md:54` and `gtm/SALES-SHEET.md:34`: "59 flags in all". Fix: "60 flags in all: 59 need an attestation and 1 must be edited".

**C2. Two walk-through lines still overclaim, against the Known-limits text in the same files.**
- `gtm/DEMO-SCRIPT.md:19` (beat 2:10): "Each answer is written only from retrieved passages ... Where the firm has no evidence, it leaves a visible marker, NEEDS FIRM INPUT, rather than making something up." A6c (10 of 100 added content) and A8 (marker 18 of 30) say otherwise. Spoken before the disclosure, this reads as a guarantee. Fix: "Each answer is told to use only the retrieved passages ... Where the firm has no evidence, it is told to leave a visible marker, NEEDS FIRM INPUT. It does not always manage either; I will come back to that."
- `gtm/SALES-SHEET.md:12` (step 4): "It drafts each answer only from that evidence ... Where you have no evidence, it leaves a visible NEEDS FIRM INPUT marker." Fix: "It drafts each answer from that evidence, with a citation to the source, and is told to leave a visible NEEDS FIRM INPUT marker where you have no evidence (it sometimes adds unsupported wording or misses the marker; see Known limits)."

**C3. `EVAL.md:133` item (1) gets the noise argument wrong for T-323.** "v2's own two repeats differ by 0.33 on the trap marker rate, more than any gap between prompts at this sample size." The 0.33 spread is from T-324 only. In T-323 the v2 repeats were 0.833 and 0.917 (spread 0.083), and v4 was 0.50 and 0.75, a gap of up to 0.42 (T-323-T9-check.md section 3), so v4 lost clearly and not on noise. Fix: "v4 lost clearly on the trap marker rate (0.50 and 0.75 against v2's 0.92); v5's pooled gain over v2 (+0.04) was well inside v2's own repeat spread of 0.33 on the T-324 set (reviews/T-324-live-check.md section 5)."

**C4. Q-23 does not exist.** `EVAL.md:133` item (4) and `gtm/DEMO-SCRIPT.md:5` point to `state/QUESTIONS.md` Q-23, but neither main (2174f3f9) nor the branch has it (the last entry is Q-22, withdrawn). Queue Q-23 on main (one decision, 2 to 4 options, recommendation, default) before or together with the merge, or remove the reference.

## Suggestions (not blocking)

- S1. `EVAL.md:133` item (5): "reviews/T-324-live-check.md item 3". The atomic-terms advice is in **section 4** (section 3 is the freeze rule). Change to "section 4".
- S2. `DEMO-SCRIPT.md` spoken disclosure and both Known-limits blocks: "the signer should expect to fix or attest one or two sentences per answer". On recorded data the mean is 1.3 a draft, but 11 of 45 drafts have none and one has 7. "about one sentence per answer on average, sometimes several" is more accurate.
- S3. Gate-coverage row 71: worth adding one line to the Known limits that a flagged sentence is not the same as a detected added claim (row 71 was caught by a figure rule). The gate-coverage file already says this; the gtm files only say "flagged 3".
- S4. T-315's 15/15 invented facts split into 10 hard-blocked and 5 attestable only (T-315-review.md S1). The demo's "Anything it marks unsupported cannot be exported until a named person attests it" is accurate. A careless attestation can still release an invented fact, which the spoken disclosure could say in one clause.

## Checks that passed

1. Numbers: all match their sources except C1 (and C3's comparison).
2. No overclaim apart from C2: the docs say three times that the check does NOT stop added content ("does **not** reliably catch", "let 8 of the 11 ... through as supported"). 40/40 is called "planted false claims / planted wrong facts" every time. "This is not zero risk" / "So it is not zero risk". Synthetic packs and the fictional firm are stated in the opening beat and in both Known-limits blocks. No price (the "What does it cost?" answer is "Not set"; the CleanTender price is deliberately not repeated). No outreach or contact step.
3. UI names: "Your packs", "Tender documents", "Find the requirements", "Questions", "Confirm the checklist", "Evidence library", "In your library", "Source passages", "Check the claims", "Claims", "Coverage", "Sentences the check could not support", "Attest this sentence", "What is answered", "Sign-off", "Sign off this pack", "Export Word document" all occur in `app/frontend/src/pages/tender.tsx`; `AttestationsCard` is at line 753 as cited; the example note "Payroll export Nov 2026" and the warning text match `ATTEST_NOTE_HELP` / `ATTEST_WARNING` (lines 741, 749).
4. G3: `playbooks/pipeline.md:10` requires "core flow works end to end on Azure" plus qa and reviewer PASS. `state/BUDGET.md:22` says that for the tender app "nothing created" (T-184, planned). `reviews/A9-check.md` says PENDING (no stopwatch). `reviews/T-192-e2e-qa.md` says PASS locally with ScriptedFakeAI. T-295 is `[todo]` on the board. The statement is accurate.

## Re-check 1: PASS

Reviewer, 2026-12-04, on commit 2f0d454d (branch) and cf864383 (main, state only). Read only, no model call.

- C1 fixed: EVAL.md:133 (3) now reads "60 flagged of 470: 59 `unsupported`, all attestable, plus 1 `unchecked` hard block in S09:1.2". DEMO-SCRIPT.md:54 and SALES-SHEET.md:34 now read "60 flags: 59 need attestation, 1 must be edited". This matches my recount (410/59/1).
- C2 fixed: DEMO-SCRIPT beat 2:10 now says "The drafter is told to write ... is told to leave a visible marker ... It does not always manage ...". SALES-SHEET step 4 now says "It is told to ... It does not always do so (see Known limits)".
- C3 fixed: EVAL item (1) now treats the two sets separately. On T-323, v4 lost clearly (0.50 and 0.75 against 0.83 and 0.92). On T-324, v2's spread of 0.33 is larger than the v2-v5 gap. It cites T-323-T9-check.md and T-324-live-check.md section 5. Both match the sources.
- C4 fixed: Q-23 is on main (cf864383). It has one decision, three options, A recommended, and a 12-hour reversible default. It also states that showing the demo to anyone stays Vishal's call and that nothing is published or sent. Its figures (10 of 100, 3 of 11, 40 of 40, not on Azure) match the sources.
- S1 applied ("section 4"). S2 applied ("about one sentence per answer on average, sometimes several"; the mean is 1.3 per draft).
- No new overclaim, price or contact step was introduced. Note: the fix commit also committed this review file. That does no harm, but this Re-check section is still uncommitted.
