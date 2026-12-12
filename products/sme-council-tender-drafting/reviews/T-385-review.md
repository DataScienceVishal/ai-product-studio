# T-385 review: first-time-user timing evidence (reviewer)

Branch `p/sme-council-tender-drafting/T-385`, head `60ae25fa`, against `origin/main`. Reviewed 2026-12-12.

**Verdict: CHANGES** (documentation only; one headline number is inconsistent with the branch's own model. No code defects block this.)

## Summary
- Scope is clean. `git diff --stat origin/main...HEAD` shows 15 files, all new: two e2e scripts under `app/tests/e2e/`, `reviews/T-385-results.md`, `reviews/T-385-stopwatch-kit.md`, and `reviews/T-385-evidence/*`. No product or app source changed. `app/scripts/e2e.sh` and the default scenario list (`e2e.sh:84`) are untouched, so `tender_first_user_timing` runs only with `E2E_ONLY` (opt-in). DOD.md and SPEC.md are not edited.
- The estimate recomputes exactly from the committed evidence. I ran `tender_first_user_estimate.cjs` on the evidence JSONs:
  - demo32 with clean1 and with clean2 gives 21.1 / **32.6** / 50.4 min (hands-on 16.9 / 27.3 / 42.4; model wait 4.2 / 5.3 / 7.9), the same as the three `estimate-*.json` files and the results table.
  - demo8 with clean2 (and with clean1) gives 18.7 / **29.2** / 45.2 min.
  - The scripts' own estimates in clean1.json and clean2.json are 6.5 and **6.6** min central.
  - Hand-checked central rows. Step 7: 9 x 260 words x 0.8 / 220 wpm = 510.5 s. Step 8: 21 clicks and 553 chars give 218.4 s act, 527 words give 115 s read, 9 x 25 s judging gives 225 s. Step 5 model wait: 9 x 31.2 / 2 + 1.5 = 141.9 s. "Library already loaded" is 32.6 - 294.5/60 = 27.7 min. All correct.
- PARTIAL is held throughout. No PASS is claimed for any human time. "Human stopwatch: pending, not taken" and "none measured on a person" are stated plainly, and every assumption is labelled low, central or high.
- Scripts are sound. `node --check` passes on both. They contain no secrets or keys, and the evidence JSONs contain no local paths or secrets. `e2e.sh:59` forces `AI_PROVIDER=fake`, so there are no live-model calls. The live timings are constants copied from A9-check.md.
- I did not run the harness. This sandbox has no `node_modules`, Playwright browsers or venv, so setup would take more than 10 minutes. I relied on the committed run outputs and the recompute.

## Findings verified against code
| ID | Claim | Check | Result |
|---|---|---|---|
| F-2 | 10 uploads an hour per firm | `app/backend/app/config.py:51` `uploads_per_hour: int = Field(default=10, ge=1)  # per tenant`; enforced at `routes/tender.py:202` in `_ingest`, which handles both tender and evidence uploads | **Confirmed** (but see C-2 on the off-by-one wording) |
| F-1 | Uploader refuses the `.md` demo library | `app/frontend/src/pages/tender.tsx:625` `accept=".pdf,.docx,.txt"`; `demo-data/evidence` has 32 numbered `.md` files plus 1 other `.md` | **Confirmed** |
| F-3 | One file per upload | same input at `tender.tsx:625` has no `multiple`, and there is no `multiple` anywhere in the file | **Confirmed** |
| F-4 | Email verification needed before AI drafting | `tender.tsx:34-37` `aiHeld` plus "Verify your email to use AI drafting."; e2e sets `REQUIRE_EMAIL_VERIFICATION=false` (`e2e.sh:60`) | **Confirmed** |
| F-6 | Garbled sign-off copy | `app/backend/app/tender/gate.py:185` `f"pack_not_ready: the pack is in state '{pack.status}', not one export is allowed from"` | **Confirmed** (the clause is missing its subject; it should read something like "not a state export is allowed from") |
| F-5, F-7, F-8 | Scripted-AI UI observations | backed by `T-385-evidence/demo8.txt` (14 block reasons) and the dumps; correctly marked "to confirm live" | Plausible, evidence present |
| F-9 | Review burden is larger than model wait | follows from the estimate: hands-on 27.3 of 32.6 min central | Consistent |
| FAQ basis for 1 flagged sentence per answer | `app/frontend/src/pages/welcome.tsx:19` "expect to fix or attest about one sentence per answer" (T-325: recorded mean 1.3) | **Confirmed**. If anything, 1 per answer is slightly low. |

## Critical issues (must fix before merge)
**C-1. The small-job headline (6.6 min central, "within 10") does not follow the branch's own model.** `reviews/T-385-results.md` line 3, the "Small job" paragraph, and the proposed DoD wording under "Verdict by gate row" are affected.
- The 6.6 figure comes from `tender_first_user_timing.cjs`'s built-in estimate on the clean fixture. That fixture has one-sentence answers (step 7 reads 226 words for both answers) and nothing flagged (`attested=0`).
- The full-job figures come from `tender_first_user_estimate.cjs`, which assumes realistic answers (170 + 90 words) and 1 flagged sentence per answer.
- Running the estimator itself with `NQ=2` on clean1 gives **6.3 / 9.6 / 14.9 min** (high case over 10). With `FLAGGED_PER_ANSWER=0` it gives 5.3 / 8.0 / 11.9.
- So a realistic 2-question job sits on the 10-minute line in the central case, not comfortably under it.
- This matters because the DoD row text and F-9 ("10 minutes looks achievable only for small packs") rest on this number.
- Fix: state that 6.6 uses fixture-sized one-line answers with no flags. Add the like-for-like figure (about 9.6 central, 14.9 high, using `tender_first_user_estimate.cjs` with NQ=2). Change the proposed DoD wording to something like "small 2-question job estimated about 7 to 10 min central depending on answer length and flags". Optionally make NQ an env/argv parameter of the estimator so the figure can be reproduced.

**C-2. F-2's count of uploads before the 429 is inconsistent.** Results F-2 says the user is "refused with HTTP 429 from the 10th upload" and cites "429 on the 9th evidence upload". The tender counts as one upload, so 9th evidence = 10th upload. With `uploads_per_hour=10` the limiter should allow 10 uploads and refuse the 11th (the 10th evidence file). The source log ("run 1") was not kept, so this cannot be checked.
- Fix: reconcile the wording. Either say "the 11th upload (10th evidence file)" per the config, or keep the observation and note the discrepancy. The kit's 8-file advice is safe either way (9 uploads), so the kit can stay.

## Suggestions (non-blocking)
- S-1 (strengthens F-2): you could not capture the 429 message, but the code shows it. `ratelimit.py:243` returns "Too many attempts. Please wait a moment and try again." For an hourly limit, "wait a moment" is misleading: a newcomer may have to wait up to an hour. Worth adding to F-2.
- S-2: `demo32.txt` and `demo8.txt` print the timing script's own demo-mode estimates (70.0 and 62.1 min central). Those are based on 15 junk answers and about 13k words. Add one line to the results saying those in-script demo estimates are not used and why, so a reader of the evidence folder is not misled.
- S-3: The two scripts use different judging assumptions (`attestS` [0,25,40] in the timing script vs `judgeS` [10,25,60] in the estimator). Align them, or say in the timing script header that its estimate is indicative only and the estimator is authoritative.
- S-4: Model wait assumes questions are drafted and checked one after another (9 x 31.2 s). If the worker drafts in parallel (`AI_WORKER_THREADS=2` in e2e), wait is overstated. This does not change the verdict, since hands-on time alone is 23.9 to 27.3 min central, but it should be listed with the other assumptions.
- S-5: The results table says demo32 was "BLOCKED then step 8 timeout", but the evidence has `status=FAIL`. Use FAIL to match.
- S-6: Script robustness, harness only and minor. If `E2E_TIMING_MODE=clean` runs without `E2E_FIXTURES`, `path.join(undefined)` throws. If `chromium.launch()` fails, the temp stage dir leaks. The estimator crashes with an unclear error if a step is missing from either input. The `e2e.sh` route always sets fixtures, so this is fine in practice.
- S-7: Step 3 reads the 454-word junk checklist (15 items) rather than the real 12-item checklist. The overstatement is about 1 minute and is already disclosed.

## Gate
- PARTIAL stays correct for the DoD row, and nothing here claims a human PASS.
- Merge after C-1 and C-2 are fixed. Both are text-only edits to `reviews/T-385-results.md`, plus an optional NQ parameter in the estimator.

## Re-check 1 (head 018a1186)
Scope: commit 018a1186 changes only `reviews/T-385-results.md` (5 lines changed). No code, kit or evidence files are touched.

- **C-1 fixed.** The headline paragraph and the small-job paragraph now label 6.6 as the clean-fixture figure (one-sentence answers, nothing flagged). Both add the like-for-like figures 6.3 / 9.6 / 14.9, and 5.3 / 8.0 / 11.9 with no flagged sentences; these match my rerun. The proposed DoD wording now reads "small 2-question job about 8 to 10 min central with realistic answers (borderline)", which is accurate.
- **C-2 fixed.** F-2 now states that the config allows 10 uploads, so the 11th is refused. It says the logged 9th-evidence refusal is unconfirmed because the log was not kept, and it adds the on-screen 429 text with a source reference (S-1 applied).
- **S-5 applied.** The demo32 row now says FAIL.
- Non-blocking leftovers, both in text that was already there:
  - F-2 still has a sentence saying the 429 text "was not captured by my script". It now sits next to the text quoted from the code. Reword it to "not captured live" if you touch the file again.
  - "8-file library (the most a default-limit firm can upload)" should be 9 by the config.
  - "Recommended next: ... once with a 10-file library" would hit the limit on the 11th upload (the tender plus 10 files), unless the limit is raised first.
- DoD row still PARTIAL; no human PASS claimed.

**Re-check 1 verdict: PASS.** Mergeable once main's other gates are green.
