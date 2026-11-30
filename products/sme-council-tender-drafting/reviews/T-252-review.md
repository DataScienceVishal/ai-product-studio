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
