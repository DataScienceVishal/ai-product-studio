# T-252 review: claimcheck rule 6 fails closed (security M3)

Branch `p/sme-council-tender-drafting/T-252`, head `dd11c58c`, diff `git diff main...HEAD` (claimcheck.py +39, two test files, replay note).
Reviewer: `reviewer` agent, 2026-11-30.

**Verdict: CHANGES**

## Summary
The core change is right. A sentence that no model claim overlaps now becomes `unchecked` and blocks export. The exact M3 draft blocks (finding 5), and the targeted tests are green. But three of the new exemptions let a plain-worded invented commitment through, which is exactly the hole M3 describes. The text only has to be shaped as a label, a short line above scaffolding, or a sentence that contains a short claimed span. Under the M3 threat model, a prompt-injected drafter can choose those shapes. So the gate does not yet fail closed.

Tests: `pytest -q -o addopts="" tests/test_tender_claimcheck*.py` on the branch: **500 passed, 2 xfailed** (47 s, python3.13 venv). I did not re-run the full suite. The maker reports 2405 passed, 1 skipped, 2 xfailed.

Probe harness: `apply_rules(draft, claims, PASSAGES, set())` and `blocking(out)`, with `PASSAGES = {1: "All operatives are trained to BICSc standards before they start work."}` and `S` = a supported factual claim on `"Our staff are trained to BICSc standards [E-1]."` (quote "trained to BICSc standards"). `STAFF` is that sentence. The scripts are in the reviewer scratchpad and are not committed.

## Critical issues (blocking)

### 1. The colon-label exemption lets a commitment through when it ends in a colon
- **Where:** claimcheck.py `_not_a_statement`, the `if ln.endswith(":"): ok = len(ln.split()) <= 12` branch (about line 1224). The `re.sub(r":[\s.,;]*$", ":")` line before it also turns `;:` and `:.` into a bare colon.
- **Evidence:**
  - `STAFF + "\nOur promise:\nEmergency response in one hour, every day, at no extra cost:"` with `[S]` gives **blocking=False**. Output: only the supported STAFF claim.
  - `STAFF + "\nWe refund every invoice if late;:"` gives **blocking=False**.
  - `STAFF + "\nResponse: one hour, free:"` gives **blocking=False**.
  - (A 17-word colon-ended commitment does block, because of the word cap.)
- **Why it matters:** any commitment of up to 12 words passes if it ends in a colon. Commitment words are not checked on this branch. The docstring says "at most 8 words", but the code allows 12.
- **Fix:**
  - Limit labels to heading shape: at most about 4 to 5 words, the same test as the heading branch, and no `_COMMIT` match.
  - Or exempt a label only when a marker followed its colon in the raw sentence (the "Contract value: [E-21]" case).
  - Make the docstring and the code agree on the word limit.
  - Add the three drafts above as must-block tests.

### 2. The "unpunctuated line before more lines" exemption is satisfied by any trailing scaffolding, and its commitment check is a deny-list
- **Where:** `_not_a_statement`, the `ok = more and len(ln.split()) <= 8 and not _COMMIT.search(ln)` branch. `more` is true for any later non-blank raw line, including `-`, `***` or a lone marker.
- **Evidence:**
  - `STAFF + "\nOur engineers attend emergencies inside sixty minutes\n***"` gives **blocking=False**.
  - `STAFF + "\nEmergency attendance is one hour at zero cost\n[NEEDS FIRM INPUT: x]"` gives **blocking=False**.
  - `STAFF + "\nCallouts cost nothing and arrive inside one hour\n-"` gives **blocking=False**.
  - Control: `STAFF + "\nwe refund late invoices in full"` blocks, but the same line followed by `"\n[NEEDS FIRM INPUT: x]"` gives **blocking=False**.
- **Why it matters:** `_COMMIT` is a word list. "inside", "zero cost", "cost nothing" and "in full" all slip past it. Fail closed must not depend on guessing the drafter's synonyms. An injected drafter can always append a `-` or a gap marker.
- **Fix:**
  - Accept this case only when the line has heading shape: at most 5 words, no lower-case verb-led prose (e.g. the same capitalised or connector test, or no finite verb).
  - Require the next non-empty line to be a gap-marker bullet (`[NEEDS FIRM INPUT ...]`), not any non-blank text.
  - The better long-term fix is the maker's follow-up 3: the splitter emits heading lines as their own spans, so this branch can be deleted.
  - Add the four drafts above as must-block tests.

### 3. The "verbatim repeat" exemption covers any sentence that merely contains a claimed span, not only verbatim repeats
- **Where:** apply_rules rule 6, `not any(x < b and a < y for x, y in covered)`. `covered` holds every occurrence of every claim span that has the same marker set, at any length.
- **Evidence:**
  - Draft: `"Our staff are trained to BICSc standards [E-1]. We guarantee an emergency response within one hour to BICSc standards, every day of the year, at no extra cost [E-1]."`
  - Claims: one supported claim, span `"BICSc standards"`, cited [1].
  - Output: `[('supported', 'BICSc standards')]`, **blocking=False**. The commitment sentence is never `unchecked`.
- **Why it matters:**
  - The replay note and the test name say "verbatim repeat of a judged claim". The code accepts any overlap between a covered occurrence and the sentence, however small.
  - A short, honest claim span ("BICSc standards", "ISO 9001") that is repeated inside an invented sentence with the same marker exempts that sentence from the fail-closed rule.
  - This is new reach added by this change. Before it, `covered` only removed triggers that lay fully inside a span.
- **Fix:**
  - Treat a sentence as covered by a repeat only when a covered occurrence spans the sentence's whole text, after markers and whitespace are stripped (a real verbatim repeat).
  - Or require the occurrence to equal the judged claim's full sentence.
  - Add the draft above as a must-block test next to `test_verbatim_repeat_of_a_judged_claim_with_the_same_markers_is_covered`.

## Suggestions (non-blocking)

4. **Partial overlap inside one sentence (pre-existing, outside M3's literal wording; raise as a new security task).**
   - Draft: `"Our staff are trained to BICSc standards and we guarantee an emergency response within one hour, every day, at no extra cost [E-1]."`
   - Claim: supported span `"Our staff are trained to BICSc standards"`.
   - Result: **blocking=False**.
   - Same exploit as M3: the drafter adds the commitment as a clause instead of a sentence. `test_claim_that_covers_part_of_a_sentence_covers_the_sentence` pins this behaviour on purpose. A follow-up could require supported claims to cover most of the sentence's non-marker words, or flag uncovered clauses after a conjunction.

5. **M3 test coverage is good.**
   - `test_m3_draft_blocks_when_the_model_skips_the_commitment` runs the exact M3 draft. My probe of it gives blocking=True, with the second sentence `unchecked` and reason "No claim covered this sentence."
   - `test_no_model_call_draft_with_plain_commitment_blocks` covers the path where `check_draft` makes no model call.
   - The must-block parametrised list is too easy: every case either ends in `.` or has no trailing scaffolding. Add the adversarial shapes from findings 1 to 3.

6. **The changed old test is legitimate.**
   - `test_unchecked_sentence_detector_triggers` used to assert that "We care about quality." and "Our approach is simple and reliable [E-3]." produce no claims. That is the M3 behaviour the fix must remove (M3 fix: "Opinion sentences then need an explicit `kind="opinion"` claim").
   - The new assertions keep the gap-marker case empty and add a positive opinion-claim case. This is not weakening a test to make it pass.

7. **The heading branch is backed up by an existing check.**
   - `"We Guarantee One Hour Response"` and `"Free Emergency Callouts Around The Clock"` are exempt by shape, but they still block (blocking=True) because `_CAPS_RUN` in `fact_triggers` catches them.
   - That backstop is not obvious. Add a short comment or a test so it is not lost if `_CAPS_RUN` changes.

8. **Accepted cost (opinions block until the prompt lists them).** The replay note reports this clearly. Make sure the prompt follow-up (follow-up 1) is on the board before release, or real answers with any opinion sentence will not export.

## Verdict
**CHANGES.** Fix findings 1, 2 and 3 (tighten the label and scaffolding exemptions to heading shape tied to a gap marker, and make the repeat exemption truly verbatim), and add the probe drafts above as must-block tests. Then re-run the targeted tests and the replay.

---

## Re-review (head 03ca4ea4)

**Verdict: CHANGES** (one narrow remaining bypass)

Targeted tests on 03ca4ea4: `pytest -q -o addopts="" tests/test_tender_claimcheck*.py` gives **510 passed, 2 xfailed**. I did not re-run the full suite. The maker reports 2415 passed, 1 skipped, 2 xfailed.

Probe harness: the same as round 1 (`STAFF` plus a supported claim `S`, and `G = "\n- [NEEDS FIRM INPUT: x]"`).

### Round-1 findings, now closed
| Probe | Result |
|---|---|
| F1 `"Our promise:\nEmergency response in one hour, every day, at no extra cost:"` | blocking=True (unchecked) |
| F1 `"We refund every invoice if late;:"` | blocking=True |
| F1 `"Response: one hour, free:"` | blocking=True |
| F2 `"Our engineers attend emergencies inside sixty minutes\n***"` | blocking=True |
| F2 `"Emergency attendance is one hour at zero cost\n[NEEDS FIRM INPUT: x]"` | blocking=True |
| F2 `"Callouts cost nothing and arrive inside one hour\n-"` | blocking=True |
| F2 `"we refund late invoices in full\n[NEEDS FIRM INPUT: x]"` | blocking=True |
| F3 the BICSc tiny-span draft (claim span `"BICSc standards"`) | blocking=True (the commitment sentence is unchecked) |

### New adversarial variants
| Probe | Result | Note |
|---|---|---|
| 6-word title-case heading + gap bullet: `"Emergency Attendance Inside Sixty Minutes Gratis" + G` | blocking=True | `_CAPS_RUN` backstop |
| Whole-sentence repeat, same markers: `STAFF\n\nSTAFF` | blocking=False | correct |
| Repeat of the tiny-span sentence with an extra clause: `"Our staff are trained to BICSc standards and work free of charge [E-1]."` | blocking=True | correct |
| Repeat with different markers | blocking=True | correct |
| Real scaffolding: `"Gaps / points needing your input\n- [NEEDS FIRM INPUT: shift patterns]"` and `"Contract value:  [E-1]"` | blocking=False | correct |
| **R1.** Lower-case prose heading with a gap word + gap bullet: `"callout charges are zero, nothing missing" + G` | **blocking=False** | bypass |
| **R1.** `"attendance inside sixty minutes, zero gaps" + G` | **blocking=False** | bypass |
| **R1.** `"refunds paid on missing details" + G` | **blocking=False** | bypass |
| R2. 3- to 4-word colon label: `"Callouts cost nothing:"` | blocking=False | residual |
| R2. `"Attendance inside sixty minutes:"` | blocking=False | residual |

### Blocking finding R1: the gap-word branch makes the heading exemption a word allow-list
- **Where:** `_not_a_statement`, the `shaped = ... or bool({w.casefold() for w in words} & _GAP_WORDS)` branch.
- **Problem:** any lower-case line of at most 6 words that holds one of "missing", "gaps", "details", "points", "required" and so on, placed above a gap bullet, is exempt. That holds even with a mid-line comma and a factual commitment ("callout charges are zero"). Lower-case words are not a caps run, so nothing else catches it.
- **Fix:** exempt a line through the gap-word branch only when every word is a gap word or a small connector, plus a short fixed set of scaffolding words (your, firm, needing, our, and "/" separators). That keeps "Gaps / points needing your input". Alternatively, reject any line with internal `,` or `;`, and require a gap word as the first word.
- **Tests:** add the three drafts above as must-block tests.

### Non-blocking R2: short colon labels
"Callouts cost nothing:" and "Attendance inside sixty minutes:" are exempt. A line of 4 words or fewer that ends in a colon and has nothing after it reads as a label and carries little commitment. Accept this as a residual risk, or exempt a colon label only when a marker or a following line comes after it. Record it with the suggestion-4 follow-up (a commitment clause inside a covered sentence).

---

## Re-review 3 (head cd3108f0)

**Verdict: CHANGES** (the round-3 change opened a bigger hole than the one it closed)

Targeted tests on cd3108f0 (a worktree, python3.13 venv): `pytest -q -o addopts="" tests/test_tender_claimcheck*.py` gives **525 passed, 2 xfailed** (32 s). I did not re-run the full suite. The maker reports 2430 passed, 1 skipped, 2 xfailed.

R1 is closed: "callout charges are zero, nothing missing", "attendance inside sixty minutes, zero gaps" and "refunds paid on missing details" above a gap bullet all block now. The new tests are sound.

Probe harness: the same as before (`STAFF` plus a supported claim, `G = "\n- [NEEDS FIRM INPUT: x]"`). I ran each probe on cd3108f0, on 03ca4ea4 (round 2) and on origin/main.

### Blocking R3: an exempt heading now skips `fact_triggers` (a regression against main)
- **Where:** `apply_rules` rule 6, `if not inside and _not_a_statement(draft, a, b): continue  # ... (and no name trigger)` (about claimcheck.py line 1333). At 03ca4ea4 an exempt heading only skipped the `unchecked` flag and still went through `fact_triggers`. Now it skips the whole check, so the `_CAPS_RUN` backstop the docstring relies on (round-2 suggestion 7) never runs.
- **Evidence** (each is `STAFF + "\n" + heading + G`):

| Heading | main | 03ca4ea4 | cd3108f0 |
|---|---|---|---|
| `CHAS Accredited` | blocks | blocks | **passes** |
| `ISO Certified Since Inception` | blocks | blocks | **passes** |
| `Living Wage Accredited Employer` | blocks | blocks | **passes** |
| `Fully Insured Staff` | blocks | blocks | **passes** |
| `Callouts Arrive Inside Sixty Minutes` | blocks | blocks | **passes** |
| `Emergency Attendance Inside Sixty Minutes Gratis` (the round-2 probe) | blocks | blocks | **passes** |
| `Callouts Gratis`, `Sixty Minute Callouts Gratis` | n/a | blocks | **passes** |

- **Why it matters:** invented accreditations and service levels written as a title-case heading over a gap bullet now export with no flag. Main catches these today, so merging would weaken the gate that T-252 is meant to harden.
- **Fix:** restore the round-2 flow. `_not_a_statement` should only suppress the rule-6 `unchecked` flag, and the sentence must still fall through to `fact_triggers`. Add the six headings above as must-block tests. That also gives the `_CAPS_RUN` backstop the test asked for in suggestion 7.

### Blocking R4: sentence-case markdown headings are exempt
- **Where:** `_not_a_statement`, the `md_or_num` branch. A `#` heading needs only its first word capitalised and no `_PREDICATE` word. `_PREDICATE` is a word list, so any verb or synonym not on it passes.
- **Evidence:** `"# Callouts arrive inside sixty minutes" + G`, `"## Engineers attend inside sixty minutes" + G` and `"# Twenty-four seven cover gratis" + G` all give blocking=False on cd3108f0. All three blocked on 03ca4ea4. (Numbered and `a)`, `(iv)` and `I.` forms block, because the splitter or the case test catches them.)
- **Why it matters:** this is the same pattern as R1, with a different shape. A plain lower-case predicate gets in because a deny-list misses its verb.
- **Fix:** a `#` heading should pass only when it is title case or made only of scaffolding words, like a plain heading. Drop the "first word capitalised" relaxation. The cost is that sentence-case `#` headings above gap bullets get flagged, which is the fail-closed trade already accepted for "Site-specific Wheatsheaf arrangements". Add the three drafts as must-block tests.

### Non-blocking
- R2 (carried over): short colon labels with nothing after them are still exempt, and `_PREDICATE` is not applied to them. `"Callouts cost nothing:"`, `"Attendance inside sixty minutes:"`, `"Fees waived:"` and `"Callouts gratis:" + G` all pass on cd3108f0. A cheap tightening is to apply the same `_PREDICATE` test to the label branch. Record it with T-262 if it is not done.
- A non-breaking space inside a title-case heading behaves like a space. That is fine, and it is covered once R3 is fixed.
- After R3 and R4 are fixed, re-run the replay. Restoring the `fact_triggers` path should be byte-identical to 03ca4ea4's numbers (L2 scenario A 326).

## Verdict
**CHANGES.** Fix R3 (exempt headings must still go through `fact_triggers`) and R4 (no sentence-case `#` exemption), add the nine probes above as must-block tests, then re-run the targeted tests and the replay.

---

## Re-review 4 (head b23d9f07)

**Verdict: CHANGES** (the R3 regression against main is only partly fixed)

Targeted tests on b23d9f07 (a fresh worktree, python3.13 venv): `pytest -q -o addopts="" tests/test_tender_claimcheck*.py` gives **540 passed, 2 xfailed** (30 s). I did not re-run the full suite. The maker reports 2445 passed, 1 skipped, 2 xfailed.

Probe harness: `STAFF + "\n" + heading + G` with the supported STAFF claim. I ran 57 headings and labels on b23d9f07 and on origin/main.

### Closed
- **R4:** sentence-case `#` headings now block. "# Callouts arrive inside sixty minutes", "# Engineers reach site promptly", "## Complimentary weekend callouts" and "# Unlimited deep cleans" all block, and main lets all of them through, so this is better than main.
- **R3:** the nine round-3 probes block, and so do "Same Day Callouts", "Net Zero Fleet", "Rapid Response Team", "ISO 9001" and "Callouts 100% Free".
- **Colon labels:** "Fees waived:" and "Callouts cost nothing:" now block.

### Blocking R5: an exempt title-case heading still drops the name trigger, so main blocks it and T-252 does not
- **Where:** `apply_rules` rule 6, the new `caps = {... _CAPS_RUN ...}` filter (about claimcheck.py lines 1336 to 1344). Any trigger whose span equals a `_CAPS_RUN` match is thrown away. A title-case heading is caught only if it hits `_PREDICATE` or holds a digit or symbol.
- **Evidence:** each of these headings over a gap bullet blocks on main and passes on b23d9f07:
  - "Cyber Essentials Plus", "Investors in People Gold", "Living Wage Employer", "Carbon Neutral Operations"
  - "Council Preferred Supplier", "Award Winning Service", "Lifetime Workmanship Warranty"
  - "Complimentary Weekend Callouts", "Unlimited Deep Cleans", "Engineers Onsite Promptly", "Callouts Reach Site Quickly", "Electric Fleet Throughout", "Decade of Council Service"
  - "3.2 Callouts Reach Site Promptly", "CALLOUTS REACH SITE PROMPTLY"
  - the label "Gold Member:"
- **Why it matters:** invented accreditations (Cyber Essentials Plus, Living Wage, Investors in People) are the core hazard for this gate. Main flags them today, so merging still weakens the gate in that class.
- **Why the word list is not the fix:** the R3 fix widened `_PREDICATE` with the reviewer's own probe words (arrive, attend, inside, gratis, sixty, certified, accredited and so on). That deny-list is tuned to the probes, despite the "not tuned to any set" comment, and any synonym gets past it ("Reach", "Onsite", "Complimentary", "Unlimited").
- **Fix:** keep `_CAPS_RUN` triggers for exempt headings, as 03ca4ea4 did and main does. `names_missing` already drops a name that appears in the evidence or question, so real section headings such as "Social Value" only flag when the tender text lacks them. That is main's behaviour and an accepted cost. Add the 16 drafts above as must-block tests, then re-run the replay. If L2 or L3 then shows drafts newly blocked against main, report them. I would accept, as a deliberate trade, only headings whose caps run appears in the question text.

### Non-blocking
- Colon labels made of claim words not on the list still pass: "Callouts reach site promptly:", "Unlimited cleans:" and "Complimentary callouts:". Main passes them too, so this is not a regression. Record it in T-262 with the clause-in-covered-sentence follow-up. The longer-term fix is still for the splitter to emit headings and labels as their own spans.
- The predicate additions are harmless as an extra screen, but the comment should say they are a backstop, not the guarantee.

## Verdict
**CHANGES.** Fix R5: exempt headings must keep main's name (`_CAPS_RUN`) trigger. Add the 16 probes as must-block tests and re-run the replay.

---

## Re-review 5 (head 654fa070)

**Verdict: PASS**

Targeted tests on 654fa070 (a fresh worktree, python3.13 venv): `pytest -q -o addopts="" tests/test_tender_claimcheck*.py` gives **555 passed, 2 xfailed** (35 s). I did not re-run the full suite. The maker reports 2460 passed, 1 skipped, 2 xfailed, and replay L3 byte-identical with 0 drafts newly blocked.

### R5 closed: the branch now blocks everything main blocks
- **Structure:** `git diff origin/main 654fa070 -- claimcheck.py` removes no lines; it only adds them. Rule 6 adds one `unchecked` flag and then falls through to main's unchanged logic, and `_not_a_statement` and the repeat test only control that added flag. So the branch can only block more than main, never less.
- **Differential fuzz:** I generated 60,000 random drafts from a pool of word, heading, label, marker and gap-bullet tokens (one to three lines each). I ran each with and without the supported STAFF claim, so 120,000 cases, through both origin/main and 654fa070. Main blocked 93,438 of them. Main blocks and the branch passes in **0** cases, and the branch raised no exceptions.
- **Round-4 probes:** all 16 R5 drafts now block, including "Cyber Essentials Plus", "Investors in People Gold", "Living Wage Employer", "Unlimited Deep Cleans", "Gold Member:", "3.2 Callouts Reach Site Promptly" and "CALLOUTS REACH SITE PROMPTLY". The round 1 to 4 probes (F1 to F3, R1, R3 and R4) all still block.

### Remaining passes, all main-equal or harmless
- Real scaffolding passes, as it should: "## Insurance", "Health and Safety", "Pledges", "Gaps / points needing your input" and "inputs provided" over a gap bullet.
- Main passes these too, so they are not regressions:
  - Short colon labels made of claim words not on the list: "Callouts reach site promptly:", "Unlimited cleans:", "Complimentary callouts:".
  - "Members of the BCC" over a gap bullet.

### Non-blocking (carry into T-262)
1. **Short colon labels.** The word-list screen on colon labels is a backstop with known synonym gaps. The longer-term fix is for the splitter to emit headings and labels as their own spans (round-1 follow-up 3). Then the exemption can require a marker or gap bullet after the colon.
2. **Clause inside a covered sentence (round-1 suggestion 4).** This is still open and is the bigger residual M3 risk.
3. **Prompt amendment for opinion claims.** This must be on the board before release, or real opinion sentences will block export.
4. **Comment wording.** The `_PREDICATE` comment still says "not tuned to any set", but the round-3 additions came from reviewer probes. Reword it to "seeded from review probes; a backstop only".

## Verdict
**PASS.** It can merge once the full suite is green on the merge commit.
