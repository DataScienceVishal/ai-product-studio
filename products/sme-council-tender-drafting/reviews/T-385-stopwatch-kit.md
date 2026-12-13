# T-385 stopwatch kit: first-time user, core job (one page)

Purpose: close DoD row "New user completes the core job ... under 10 minutes" and SPEC A9 with a person's time. One sitting, about 45 minutes including setup. Results go in `reviews/T-385-stopwatch-result.md` (copy the table below).

## Bar (recommendation)
**Use 10 minutes from sign-up to downloaded Word file.** The DoD (10 min) is stricter than SPEC A9 (15 min, "upload to reviewed draft"); passing 10 also passes 15. Reconcile SPEC A9 to 10 by a decision in `state/DECISIONS.md`; SPEC.md is not edited here. Also record the A9 reading (upload to reviewed draft, hands-on time) so both can be reported.

## Before the tester arrives (do not time this)
1. Live model on, within the approved cap (this needs a live run; the machine estimate never used one). Fresh company account is not made for them: they create it.
2. Hand them: the app address; the file `demo-data/packs/S04-cleaning-halls-and-toilets.docx`; the evidence folder `demo-data/evidence/` as it is (the uploader accepts `.md` and many files at once since T-442: select them all in one go, or drag them onto the Evidence page). Use **8 files** to stay inside the 10-uploads-an-hour limit (e.g. 01, 04, 05, 06, 08, 11, 14, 17), or ask the builder to raise the limit first. Do a second run with all 32 only after the limit is lifted.
3. Pre-decide: email verification. If the account needs a verification email, use a mailbox the tester can open and **stop the clock while they fetch the link**, and write that pause down.
4. Screen recording on, stopwatch visible to you not to them, a note sheet.

## What not to tell them
No walkthrough, no hints about buttons, order or where things are. Say only: "You are a small cleaning firm. Use this tool to get a Word document of draft answers for this council tender, using these documents about your firm. Think aloud." Answer questions with "what would you try?". If stuck 60 seconds, note it, give the smallest nudge, note the nudge.

## Start and stop
- **Start**: tester has the app address, the files and the sentence above, and presses go on first look at the screen.
- **Stop**: the Word file is downloaded and they say they are done. Also write the time they first saw "Sign off this pack" accepted and the time the drafts finished (A9 reading).
- Pause the clock only for: verification email wait, an app outage, your own interruptions. Never pause for model wait (it is part of the job); write model wait down separately.

## Table to fill (one row per step)
| Step | Start (mm:ss) | End | Clicks stuck / confusing? | Nudges given | Notes (words they hesitated on) | Machine estimate central (s) |
|---|---|---|---|---|---|---|
| 1 Sign up | | | | | | 41 |
| 2 Create pack, upload tender | | | | | | 43 |
| 3 Find requirements, confirm checklist | | | | | | 139 |
| 4 Upload evidence (8 or 32 files) | | | | | | 8 files about 90 / 32 files 295 |
| 5 Draft the answers (model wait: ___ s) | | | | | | 174 |
| 6 Check the claims (model wait: ___ s) | | | | | | 149 |
| 7 Review the answers (9) | | | | | | 556 |
| 8 Flagged sentences, coverage, sign-off | | | | | | 558 |
| 9 Export Word file | | | | | | 3 |
| **Total** | | | | | | 1,950 (32.6 min) |

Also record: number of flagged sentences they faced, how many they attested vs edited, anything they misread, and whether they would send the file.

## Pass rule
- **PASS** (DoD): total clock time under 10:00 with no more than 2 nudges and a downloaded, readable Word file.
- **PARTIAL**: 10:00 to 15:00 (meets A9 only): record as such; the DoD row stays PARTIAL.
- **FAIL**: over 15:00, or the tester cannot finish. File the stuck steps as bugs on the board.
- Do not mark PASS on one run if the model wait was unusually short; note the live model wait. Prefer two testers; report the slower.
- Expect the full demo job to miss 10 minutes (machine estimate, `T-385-results.md`); if so, the useful output is which steps cost the time, and a re-run on a smaller pack (2 to 3 questions, a few files) that shows what job size fits in 10 minutes.
