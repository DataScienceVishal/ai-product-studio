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
