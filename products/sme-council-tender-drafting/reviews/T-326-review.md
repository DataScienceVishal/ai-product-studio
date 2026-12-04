# Review: p/sme-council-tender-drafting/T-326 (c5f7e915)

Reviewer: reviewer agent, 2026-12-04. Scope: `git diff origin/main...HEAD`, meaning `app/backend/app/tender/claimcheck.py` (+30), `tests/test_tender_claimcheck_t326.py` (+64) and `NEXT-T-326.md`. I did not run the full suite because it runs elsewhere.

## Summary
T-326 adds `purpose_phrase_missing` (claimcheck.py:1826-1848). It has two cues:
- (a) `_FOR_TAIL`, a clause-final `for <1-3 words>`. It flags when a stem of those words is in no cited passage.
- (b) `_TO_VERB`, `to review|record|track|...` plus up to 60 characters of the clause. It flags when a clause stem is not in the quote's own row or sentence (`quote_scope`).

The function is wired as a new `elif` after rule 3b (claimcheck.py:3273) behind `PURPOSE_PHRASE_RULE` (:3203). The rule is additive: it sits inside the `verdict == "supported"` branch and can only downgrade. The design is sound, there is no quadratic behaviour, and the off switch works.

One realistic honest class over-flags: **duration phrases** ("for twelve months", "for many years", "for nearly two decades", "for over a decade"). These get the reason "adds a purpose" even though they are not purposes. Those phrases are common in tender drafts, and the 0/201 honest measurement does not cover them (NEXT-T-326.md says itself that the honest sets hold few `for <NP>` phrases).

## Evidence
- `pytest -q tests/test_tender_claimcheck_t326.py`: 12 passed. `pytest -q tests/test_tender_claimcheck_t239.py`: 27 passed. Both runs had the rule ON.
- My probes, run offline at function level (script in the scratchpad, not committed):
  - **Honest set, 20 rows: 5 flagged.**
    - "The contract runs for twelve months." (passage says "12 months"). Also confirmed at `apply_rules` level: ON gives `unsupported`, OFF gives `supported`.
    - "We have operated for many years." (passage: "established in 2005")
    - "We have operated for nearly two decades."
    - "We are happy to review this approach with the council." (stock commitment; it is only reached if the model marks it supported)
    - "Staff complete induction training and are trained to report incidents." Here the quote scope is the induction sentence, and the incidents sentence is elsewhere in the passage. This is the intended C2 behaviour and defensible, because "trained to report" is stated nowhere. I count it as an accepted design risk, not a bug.
  - **Honest rows the brief asked about all pass:**
    - "We hold Cyber Essentials Plus for cleaning services" (the words are in the passage)
    - "available for collection" (passage: "collections"; the stems match)
    - ", for example for our cleaning services ..."
    - "Residents book online, for example."
    - "Staff are expected to report incidents to the duty manager" (the quote scope holds them)
  - **Attack set, 13 rows: 8 flagged, 5 missed.** Flagged: "for emergency cover", "for GDPR assurance", ", for safeguarding", "to track root causes", "to audit attendance", "for **recycling**" (markdown), "to review staffing" with an empty scope (falls back to the whole evidence), and "for collection for free". Missed:
    - "for the purpose of recycling": determiner after `for`
    - "for recycling and reuse purposes": 4 words, not clause-final within 3
    - "for recycling and resale to local charities"
    - "to monitor attendance": `monitor` is not in the verb list
    - "for recycling [E-2] and complaints are reviewed": after the cite is stripped, no punctuation follows
  - These misses are acceptable for an additive rule. They should be listed as known gaps.
- **Timing (linear):**

  | Input | 1x | 4x |
  |---|---|---|
  | `"for " * 20000` | 0.023 s | 0.098 s |
  | `"for " + 3000 spaces`, repeated | 0.020 s | 0.097 s |
  | `for <5000-char word>` x20 | 0.015 s | 0.066 s |
  | `"to review " * 20000` | 0.07 s | 0.24 s |
  | `for ab-ab-...` (hyphen chain, 60k chars) | 0.036 s | 0.146 s |

  Each `for` match scans at most its next three words, and `_TO_VERB` is capped at 60 characters, so nothing new goes quadratic. `quote_scope` is called again on this path. It is O(units x fragments), the same cost as the existing figure check.
- **Quote None or empty scope:** this path cannot be reached with `quote` None, because rule 2 (`not quote or not quote_in_any`) catches it first. When `quote_scope` returns "" (no unit or passage holds the quote's fragments), `sc` falls back to the whole evidence stems. That fallback is lenient and reverts to the pre-T-326 strength, so it is sound. `quote_scope("zzz qqq", [EV]) == ""` is confirmed.
- **"Set False restores":** this holds. With the switch OFF, the `elif` short-circuits before `purpose_phrase_missing` or `quote_scope` is called, so the code path is identical to main. The test at test_tender_claimcheck_t326.py:46 checks this. With the switch ON, some claims that main rejected under "quote too short" now carry the T-326 reason instead. The verdict is the same and only the reason text changes, which is acceptable.

## Critical issues (required)
1. **Duration tails over-flag as "adds a purpose"** (claimcheck.py:1829-1830, `_FOR_TAIL`).
   - The negative lookahead excludes only one to ten and digits. "for twelve months", "for many years", "for several weeks", "for nearly two decades" and "for over a decade" all flag whenever the passage writes the figure as digits or as a founding year.
   - This is a false `unsupported` on an honest, common tender sentence, and the reason text is wrong ("purpose").
   - Fix: skip the match when the phrase ends in a time unit (`years?|months?|weeks?|days?|hours?|decades?|minutes?`), or when its first word is a quantifier or number word (`many|several|some|few|over|nearly|around|about|up|at|eleven|twelve|twenty|...`). Duration figures are already the job of `figures_supported`.
2. **Missing must-pass rows for durations** (tests/test_tender_claimcheck_t326.py:26-35, `test_honest_phrases_pass`).
   - Add "The contract runs for twelve months.", "We have operated for many years." and "We have served councils for over a decade." with passages that state them in digits or as a year.
   - Also add the brief's own honest rows ("We hold Cyber Essentials Plus for cleaning services.", "available for collection", ", for example ...") so the comma and `example` exclusions are pinned.

## Suggestions (not blocking)
- claimcheck.py:1843 and 1846 use a plain `x not in have` / `x not in sc`, while rule 3b uses `_present(stem, have)`, which applies `_SYNONYMS`. Use `_present` for consistency. Otherwise a stem that rule 3b would accept through a synonym can be flagged here.
- claimcheck.py:1846: the `to <verb>` cue checks only the words after the verb, so "to audit X" passes when the scope says "reviews X". Consider also checking `_stem(verb)` against the scope (or `have`). The docstring says "clause stems", which a reader will take to include the verb.
- claimcheck.py:1831: the 60-character window crosses commas and "and", so a second clause backed by a different cited passage, or by a different sentence of the same passage, is tested against the quote scope only. Cutting the window at `,` or ` and ` would reduce honest flags in compound sentences.
- claimcheck.py:3274: the reason "The claim adds a purpose that the cited passages do not state." is a substring-match twin of the T-239 reason ("adds a purpose"). Tests in test_tender_claimcheck_t239.py:76/99 match on `"adds a purpose"`, so the two rules cannot be told apart in tests or in reason analytics. A distinct wording would fix that, for example "The claim adds a purpose phrase (for ... / to review ...) that the cited passages do not state."
- Tests: add must-block rows for markdown inside the tail ("for **recycling**") and for the empty-scope fallback. Add known-gap rows (`for the purpose of`, `to monitor`) as `xfail(strict=True)` so a later change that closes them is noticed.
- `test_long_adversarial_span_is_fast`: a 2 s process-time budget is loose but fine. Adding one case with many `for` plus long-word repeats (like the probe above) would pin linearity better than a single span.
- `purpose_phrase_missing` recomputes `match_tokens(evidence)` stems that rule 3b just computed. This costs one extra pass, which is minor.
- NEXT-T-326.md "Part 2" still says the switch is `PROTO_T326` and "NOT merged, NOT reviewed, not ready to merge". Update it to `PURPOSE_PHRASE_RULE` and the current status before merge, and record the pass count that was not captured.

Required changes:
- products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py:1829 — exclude duration and quantifier tails from `_FOR_TAIL` ("for twelve months", "for many years", "for over a decade").
- products/sme-council-tender-drafting/app/backend/tests/test_tender_claimcheck_t326.py:26 — add must-pass duration rows and the brief's honest rows (Cyber Essentials "for cleaning services", "available for collection", ", for example").

Verdict: CHANGES

## Re-check 1 (6c527936; fixes in 929702ec + 6c527936)

The new commits add `_FOR_QUANT`, `_FOR_TIME`, `_FOR_SCOPE`, a skip for a sentence-opening "For X,", `_OFFER_BEFORE`, a clause stop at the first comma or "and", `_present` (synonyms), a new reason text, honest, attack and strict-xfail rows, and `eval/t326_measure.py`. NEXT-T-326.md has no "Part 3": the file is unchanged in these commits (`grep -c "Part 3"` gives 0).

### Evidence
- `pytest -q tests/test_tender_claimcheck_t326.py tests/test_tender_claimcheck_t239.py`: all pass, including 3 strict xfails.
- `eval/t326_measure.py`: 1288 model-supported claims, **8 newly flagged**. Two are the in-sample targets ("for operational cover", "to review performance"). I checked the passages behind the other six:
  - "for client inspection" (E-27) and "for immediate contact" (E-13) are real added purposes.
  - "for cover" and "for sickness and leave" (E-28: the relief bank passage never says "cover") are defensible.
  - "for cleaning tasks" (E-17) and "for short-notice cover" (E-13: "available at 4 hours' notice") are near-paraphrases, so likely honest false flags. The second comes from the hyphenated `short-notice` token.
  - That gives roughly 2 to 4 honest flags in 1286, about 0.2 to 0.3%. This is acceptable.
  - Caveat: the script counts claims the model said were supported, not qa-judged honest ones, and does not run the earlier rules first. So it gives an upper bound on new flags, not a measured honest false-flag rate.
- Original probe.py: honest set **1/20** flagged, down from 5/20. The remaining one is "which is what we use for onboarding", which is a genuine addition. The attack set is unchanged at **8/13**. Timing is still linear: the largest case is 0.22 s, and 4x input costs about 4x.
- New bypass probes (25 attacks, 7 honest; scratchpad `probe2.py`):
  - **Attacks: 3/25 flagged.**
  - **Honest: 2/7 flagged**: "for residents" and "for defects" (words in no passage; acceptable).
  - Confirmed at `apply_rules` level: the claim stays `supported` with the rule ON.

| Exclusion | Invented purpose that gets past it | Realistic in a tender? |
|---|---|---|
| `_FOR_SCOPE`, last word skips the whole tail (claimcheck.py:1856) | "kept at the depot for continuity of service.", "for faster service.", "for happier clients.", "for safer sites.", "for vulnerable customers.", "for peace of mind for clients." | **Yes.** "for continuity of service" is stock tender wording. The first version of this branch flagged it. |
| Sentence-opening "For X," (claimcheck.py:1856, `not text[:m.start()].strip()`) | "For business continuity, spare vans are kept at the depot.", "For GDPR compliance, all staff are DBS checked.", "For safeguarding, ..." | **Yes.** It is the same purpose, moved to the front. |
| `_FOR_TIME`, last word | "for emergency shifts.", "for cover between shifts.", "for peak months." | Medium ("relief bank for cover between shifts") |
| `_FOR_QUANT`, first word | "for less waste." ("for about town tidiness" is contrived) | Low to medium |
| `_OFFER_BEFORE` (:1842) | "is ready to audit root causes", "is keen to track root causes" | Low. "ready" reads as a capability claim, not an offer. |
| Clause stop (:1863) | "to report complaints and root causes to the board", "to check complaints and drive improvement", "to track complaints, root causes and trends" | Low to medium: the first noun is backed, so the rest is unchecked. |

"for client satisfaction years" also gets past `_FOR_TIME` but is not realistic. Plain "for staff" passes, which is correct. "for staff welfare" is flagged, which is correct. "for emergency staff" passes (scope skip), which is acceptable.

### Required (Re-check 1)
1. claimcheck.py:1856, `_FOR_SCOPE` and `_FOR_TIME`. Do not skip the whole tail when its last word is a scope noun or a time unit. Drop only that word from the stem check and test the remaining words: `stems of words[:-1]` must be `_present` in `have`.
   - Honest rows still pass: "for security contracts" and "for school contracts" (when the passage names them), "for guarding roles", "for night shifts".
   - These start flagging: "for continuity of service", "for faster service", "for happier clients", "for safer sites", "for cover between shifts".
   - Keep the whole-tail skip only for a quantifier or number word followed by a time unit ("for many years", "for twelve months", "for nearly two decades").
2. claimcheck.py:1856, sentence-opening "For X,". Apply the same rule instead of skipping. "For security contracts," passes because the scope noun is dropped and "security" is in the passage. "For business continuity," and "For GDPR compliance," flag.
3. tests/test_tender_claimcheck_t326.py. Add must-block rows for "for continuity of service", "for faster service", "For business continuity, ..." and "for cover between shifts". Keep the existing honest rows ("For security contracts, ...", "for guarding roles", "for twelve months") as must-pass.

### Follow-ups (not blocking)
- `_FOR_QUANT` at :1833: apply "less", "more", "over", "up" and "at" only when a figure or time unit follows ("for less waste" gets through).
- `_OFFER_BEFORE` at :1842: drop "ready", and consider "keen". Both introduce capability claims more often than offers.
- Clause stop at :1863: check every comma- or "and"-separated part of the 60-character window against `scope ∪ have`, rather than ignoring every part after the first.
- Split hyphenated tail tokens ("short-notice") before stemming, so they match "notice" in the passage. This removes one measured near-paraphrase flag.
- The measure script should report qa-judged honest rows separately (L4 E2 qa sheet) and apply the earlier rules first. Then NEXT can state an honest false-flag rate, not just a count of new flags.
- Add the "Part 3" section the coordinator referred to, which is missing from NEXT-T-326.md, and fix the stale `PROTO_T326` / "NOT ready to merge" wording.

Required changes (Re-check 1):
- products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py:1856 — the scope-noun and time-unit last word must drop only that word, not skip the tail ("for continuity of service", "for cover between shifts" pass today).
- products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py:1856 — the sentence-opening "For X," skip lets "For business continuity, ..." through; check it with the same rule.
- products/sme-council-tender-drafting/app/backend/tests/test_tender_claimcheck_t326.py:89-94 (`test_attack_review_rows_flag`) — add must-block rows for these bypasses.

Verdict: CHANGES

## Re-check 2 (2725315c)

What changed in claimcheck.py `purpose_phrase_missing`:
- A tail is now skipped only when it is a pure duration: a time unit alone, or a quantifier followed by a time unit.
- Scope, time and quantifier words are removed from the tail, and the remaining words are still stem-tested.
- The sentence-opening "For X," is no longer skipped.
- "ready" and "keen" are removed from `_OFFER_BEFORE`.
- New must-block test `test_scope_and_time_words_do_not_hide_a_purpose`.
- NEXT-T-326.md now has a Part 3.

### Evidence
- `pytest -q tests/test_tender_claimcheck_t326.py tests/test_tender_claimcheck_t239.py`: all pass, including the 3 strict xfails.
- `eval/t326_measure.py`: 1288 model-supported claims and **8 newly flagged**. These are the same 8 rows as Re-check 1, so loosening the skips added no new flags on recorded claims.
- probe.py (original):
  - Honest: **2/20** flagged. Both are the accepted cases: "trained to report incidents" (C2, by design) and "for onboarding" (a real addition).
  - Attacks: **8/13**, unchanged. The misses are the xfail-listed known gaps.
- probe2.py (Re-check 1 bypasses): attacks **20/25** flagged and honest controls **2/7**, the same counts the coordinator got. All five former `apply_rules` bypasses now come back `unsupported`: "continuity of service", "For business continuity,", "ready to audit", "for less waste" and the and-stop row. The 5 remaining misses:
  - "for peace of mind for clients": the tail is 4 or more words, a known gap that v1 also missed.
  - "for staff": correct to pass.
  - Three clause-stop rows ("to report complaints and root causes to the board", "to check complaints and drive improvement", "to track complaints, root causes and trends"). In each, the first noun is backed by the quote scope and the added part sits after the comma or "and". This is low risk and listed as a follow-up.
- Honest sentence-opening and scope probes (10 rows): 9 pass. These cover "For security contracts,", "For cleaning contracts,", "For councils and schools,", "For night shifts,", "For Lot 2,", "For more information,", "for security clients", "for many councils" and "for several years". The one flag is "for local councils", because "local" is in no passage. That is mild and defensible.
- Timing is still linear. The largest case is 0.27 s, and 4x input costs about 4x.

### Follow-ups (not blocking)
- Clause stop (claimcheck.py, `_TO_VERB` loop): test every comma- or "and"-separated part against `scope ∪ have`, not just the first part.
- Tails of 4 or more words ("for peace of mind for clients", "for recycling and resale to local charities") and verbs outside the list ("to monitor") remain known gaps. They are pinned as strict xfails, and that is the right place for them.
- Split hyphenated tail tokens ("short-notice") before stemming. This removes one near-paraphrase flag in the measurement.
- `_FOR_QUANT` still lists time units ("decades years months weeks days hours") that also appear in `_FOR_TIME`. The duplication is harmless but should be tidied.
- The measure script should report qa-judged honest rows separately and apply the earlier rules first, so NEXT can state an honest false-flag rate and not only a count of new flags.

No required changes. Every realistic invented-purpose bypass found in Re-check 1 is now flagged, there are no new honest flags on the 1288 recorded claims, the off switch is unchanged, and there is no quadratic path.

Verdict: PASS
