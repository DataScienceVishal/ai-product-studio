# T-385 first-time-user timing: results (qa)

Verdict: **DoD row "New user completes the core job with own data in under 10 minutes" stays PARTIAL.** Machine walkthrough: the full demo job (S04 pack, 9 questions, demo evidence library) is estimated **over 10 minutes and over 15 minutes in all three scenarios** (low 18.7 to 21.1, central 29.2 to 32.6, high 45.2 to 50.4 minutes). A 2-question job with 2 evidence files is estimated 4.5 / 6.6 / 10.0 minutes on the clean fixture (one-sentence answers, nothing flagged); with the same realistic-answer assumptions as the full job (170 + 90 words, 1 flagged sentence per answer) it is 6.3 / 9.6 / 14.9 minutes, so the central case sits on the 10-minute line (reviews/T-385-review.md C-1). **Human stopwatch: pending, not taken.** Nothing here is a measurement of a person. Kit: `T-385-stopwatch-kit.md`.

## What was run
- `app/tests/e2e/tender_first_user_timing.cjs` (new): drives the job as a newcomer through visible links, buttons and labels only. Scripted AI (ScriptedFakeAI), no live model. Run through `E2E_ONLY=tender_first_user_timing bash app/scripts/e2e.sh`.
- `app/tests/e2e/tender_first_user_estimate.cjs` (new): combines two run outputs into the estimate.
- Setup this run: local Postgres 16, Python venv, `npm ci`; Chromium via Playwright. Product code untouched.
- Two modes, because the scripted AI cannot carry the demo pack to export (known, TESTPLAN C10): `demo` (S04 docx + `demo-data/evidence`, copied to .txt) measures steps 1 to 4 and then runs on to the block; `clean` (e2e fixture tender, 2 questions, 2 evidence files) measures the whole path to a real download. The estimate takes steps 1 to 4 from `demo` and steps 5 to 9 from `clean`, scaled to 9 questions.
- Raw outputs: `reviews/T-385-evidence/` (clean1, clean2, demo32, demo8: `.json` and `.txt`; `estimate-*.json`).

## Machine runs (scripted AI wall time, seconds)
| Run | Result | Total | Notes |
|---|---|---|---|
| clean1 | PASS, export `Halls-and-toilets-cleaning-draft.docx` downloaded | 9.0 s | steps 0.4 / 0.4 / 3.5 / 0.3 / 1.1 / 2.8 / 0.3 / 0.2 / 0.1 |
| clean2 | PASS, export downloaded | 9.1 s | same shape |
| demo32 (32 files, `UPLOADS_PER_HOUR=1000`) | FAIL (step 8 timeout) | 43.6 s | 32 uploads 3.8 s; step 8 timed out looking for a control (artefact of the blocked pack, not investigated) |
| demo8 (8 files, default server limits) | BLOCKED at sign-off | 9.9 s | sign-off listed 14 reasons: 2 questions with no draft, 12 answers with no claim check |

Machine time is about 0 against the user's time: the scripted AI answers in under 4 s per step. Steps 1 to 4 counts (identical in demo32 and demo8 except evidence): sign up 2 clicks, 80 characters, 85 words on screen; create pack 2 clicks, 1 file pick, 49 characters, 124 words; checklist 3 clicks, 454 words of checklist (junk 15-item extraction from the scripted AI; the real recorded S04 has 12 items, 9 questions); evidence 1 click and 1 file pick per file (so 32 files = 33 clicks, 32 picks).

## Estimate for the demo job (9 questions, 32-file library)
Model wait: recorded live time from `A9-check.md`: extract 30.79 s; draft plus claim check 31.2 s per question mean (5 rows), so 9 questions about 281 s plus 31 s = 5.2 min before factors.

| Scenario | Total elapsed (min) | Hands-on, model wait excluded | Model wait | vs 10 min (DoD) | vs 15 min (SPEC A9) |
|---|---|---|---|---|---|
| low | 21.1 | 16.9 | 4.2 | over | over |
| central | 32.6 | 27.3 | 5.3 | over | over |
| high | 50.4 | 42.4 | 7.9 | over | over |

With the 8-file library (the most a default-limit firm can upload, see F-2): 18.7 / 29.2 / 45.2 minutes. With the library already loaded (evidence upload excluded, since a real firm does it once): central about 27.7 minutes.

Small job (2 questions, 2 evidence files, nothing flagged; from the script's own estimate on clean1/clean2, which has one-sentence answers): low 4.5, central 6.5 to 6.6, high 9.9 to 10.0 minutes. Like-for-like with the full-job estimator (realistic answers, 1 flagged sentence per answer, estimator rerun on clean1 with 2 questions by the reviewer): low 6.3, central 9.6, high 14.9 minutes; with no flagged sentences 5.3 / 8.0 / 11.9. So even a small job is only borderline against 10 minutes once answers are realistic.

Central per-step (seconds, demo32 + clean1):
| Step | clicks | picks | chars | words read ui/content | read | act | model wait | judge | total |
|---|---|---|---|---|---|---|---|---|---|
| 1 Sign up | 2 | 0 | 80 | 85/0 | 11.6 | 29 | 0 | 0 | 40.6 |
| 2 Create pack, upload tender | 2 | 1 | 49 | 124/0 | 16.9 | 25.7 | 0 | 0 | 42.6 |
| 3 Find requirements, confirm checklist | 3 | 0 | 0 | 0/454 | 99.1 | 7.5 | 32.3 | 0 | 138.8 |
| 4 Upload evidence (32) | 33 | 32 | 0 | 147/0 | 20 | 274.5 | 0 | 0 | 294.5 |
| 5 Draft the answers | 3 | 0 | 0 | 69/69 | 24.5 | 7.5 | 141.9 | 0 | 173.9 |
| 6 Check the claims | 1 | 0 | 0 | 0/22 | 4.8 | 2.5 | 141.9 | 0 | 149.2 |
| 7 Review 9 answers | 18 | 0 | 0 | 0/2340 | 510.5 | 45 | 0 | 0 | 555.5 |
| 8 Flagged claims, coverage, sign-off | 21 | 0 | 553 | 0/527 | 115 | 218.4 | 0 | 225 | 558.4 |
| 9 Export | 1 | 0 | 0 | 0/0 | 0 | 2.5 | 0 | 0 | 2.5 |

## Assumptions (low / central / high), all mine, none measured on a person
- Reading speed 240 / 220 / 200 wpm. Share of instruction text actually read 30% / 50% / 100%; share of answer and claim text read 50% / 80% / 100%.
- 2 / 2.5 / 3 s per click or decision; 4 / 6 / 10 s per file pick through the system dialog; typing 50 / 40 / 30 wpm.
- Live model: recorded times above, times 0.8 / 1.0 / 1.5, plus 1.5 / 1.5 / 3 s for the 3 s page poll. Draft and check are timed together in A9 (30.5 s a question), so I split them half and half. Waiting is counted as elapsed time (DoD says completes the job); the hands-on column excludes it for readers who take A9's "user time" literally.
- 9 questions; each answer about 170 words (recorded mean 168) plus about 90 words of claims table; 1 flagged sentence per answer to attest or fix (the product's own FAQ says "expect to fix or attest about one sentence per answer"); judging it 10 / 25 / 60 s, plus Attest click, a 60-character note and confirm click.
- Not modelled: email verification round trip (F-4), errors, retries, a first-time user's hesitation, a slow live model, rate-limit waits. The estimate is therefore if anything low.
- The largest swing items are reading answers (about 8.5 min central), handling flagged sentences (about 9 min central) and evidence uploads (4.9 min central). Change those and the verdict can move; a stopwatch will settle it.

## Findings (newcomer snags and defects; none fixed, product code unchanged)
| ID | Severity | Finding | Repro / evidence |
|---|---|---|---|
| F-2 | **High** (blocks first-day use) | Default server limit is 10 uploads an hour per firm (`uploads_per_hour`, `app/backend/app/config.py:51`); the tender document counts as one. A newcomer with the 32-file demo library is refused with HTTP 429 once the hourly count passes 10 (by the config, the 11th upload; the run log below recorded the refusal on the 9th evidence upload, and the log file was not kept, so the exact count is unconfirmed; any earlier tender or retried uploads in that hour also count). On-screen text for a 429 is "Too many attempts. Please wait a moment and try again." (`ratelimit.py:243`), misleading for an hourly limit. The 429 text shown on screen was not captured by my script (wait timed out). | Run 1 log: `POST /api/evidence/documents 429` on the 9th evidence upload. demo8 (8 files) passes; demo32 needs `UPLOADS_PER_HOUR=1000`. The "Try with sample data" button skips this limit. |
| F-3 | Medium | Evidence is one file per upload (single-file picker, then Upload), no multi-select. 32 files is 64 actions, about 4.9 min central. | `tender.tsx:625`; step 4 counts. |
| F-1 | Medium | Evidence uploader accepts PDF, Word and text only; the shipped demo library is 32 `.md` files, so a tester cannot upload it as shipped. The script copies them to `.txt`. The stopwatch kit needs the same prep. | `tender.tsx:625` `accept=".pdf,.docx,.txt"`; `demo-data/evidence/*.md`. |
| F-4 | Medium (untimed) | In a real (not e2e) trial account the user must verify their email before AI drafting ("Verify your email to use AI drafting."); an email round trip is outside every number above. After sign-up there is also an extra "Open your tender packs" click. | `tender.tsx:35-37`; home screen text in `T-385-evidence`; e2e sets `REQUIRE_EMAIL_VERIFICATION=false`. |
| F-5 | Medium | After a partial drafting failure the pack page says "The last step (Drafting answers) did not finish. You can run it again.", and clicking "Check the claims" returned 202 but no claim check ran (0 claim-check calls in the API log), leaving sign-off blocked with 14 reasons and no clear "run Draft again" cue. Cause in this run is the scripted heuristic AI (2 questions got no draft); not shown with the live model. Also in run 1, clicking "Check the claims" while drafting was still running gave the same silent no-op. Both are scripted-AI observations, to confirm live. | demo8 log and dumps (`T-385-evidence/demo8.txt`); first run (not kept) |
| F-6 | Low | Sign-off block copy is garbled: "the pack is in state 'drafting', not one export is allowed from". | demo8 BLOCKED text |
| F-7 | Low | "Draft the answers", "Check the claims" and "Coverage and sign-off" are all offered at once under "Next step", so the order is not obvious to a newcomer (the Check button is clickable before drafting finishes). | `05-pack_page_after_drafting` dump |
| F-8 | Info | The scripted AI in heuristic mode extracts 15 junk items from S04 (real: 12 items, 9 questions), and its drafts cannot pass sign-off, so no machine run can reach export on the demo pack (matches TESTPLAN C10). Only the sample-data button, with recorded results, shows the full job quickly. | demo runs |
| F-9 | Info | The estimate says the **review burden** (reading about 2,300 words of answers and claims, fixing about 9 flagged sentences) is bigger than the model wait. The 10-minute bar looks achievable only for small packs or if the library is already loaded and few sentences are flagged. | table above |

## Verdict by gate row
- DoD row stays **PARTIAL**: "machine walkthrough: small 2-question job about 8 to 10 min central with realistic answers (borderline); full demo job estimated 29 to 33 min central (over 10 and over 15); human stopwatch pending."
- Machine pass for the clean-fixture path: both runs PASS (export downloaded). The demo-pack runs did not reach export (BLOCKED / FAIL as above): not a PASS.
- A9 (15 min) and DoD (10 min): both estimated missed on the full demo job; neither can be marked PASS or FAIL until a person times it.
- Recommended next: run the kit with the sample pack and a small library, then once with a 10-file library; consider multi-file upload and a higher first-day upload limit (F-2, F-3) before the stopwatch, since they are cheap and large.

## Reproduce
```
cd products/sme-council-tender-drafting/app
PYTHON=<venv python with backend/requirements.txt> E2E_TIMING_MODE=clean E2E_TIMING_OUT=/tmp/clean.json E2E_ONLY=tender_first_user_timing bash scripts/e2e.sh
PYTHON=... E2E_TIMING_MODE=demo UPLOADS_PER_HOUR=1000 E2E_TIMING_OUT=/tmp/demo.json E2E_ONLY=tender_first_user_timing bash scripts/e2e.sh
node tests/e2e/tender_first_user_estimate.cjs /tmp/demo.json /tmp/clean.json
```
Needs Postgres with role `studio`, `npm ci` in `app/frontend`, and `E2E_ONLY` set (the script is not in the default e2e list).
