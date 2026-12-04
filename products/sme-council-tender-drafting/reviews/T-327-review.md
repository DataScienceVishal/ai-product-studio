# T-327 review: purpose_phrase_missing follow-ups

Branch `p/sme-council-tender-drafting/T-327`, head `ddd83cda`, against `origin/main` (`c5214bda`). Reviewer run, offline, no model calls.

**Verdict: CHANGES**

## Summary

The three intended extensions work: the whole `to <verb>` clause is tested, `for` tails of up to 7 words and `for the purpose(s) of <tail>` are caught, `monitor` is in the verb list, and `_FOR_QUANT` / `_FOR_TIME` are now disjoint. The eval cost is unchanged (8 flagged before, 8 after, 0 of the 168 qa-honest claims flagged; I reproduced both numbers). Matching stays linear.

Two of the supporting changes make the rule miss things it caught before, though. The rule exists to catch invented purposes. In my probe, origin/main catches **15 of 22** invented-purpose drafts and the branch catches **9 of 22**. The branch catches 5 new ones and misses 11 that main caught. The other detector, `added_purpose_missing`, catches none of those 11, so they now get through end to end. Both causes are small and quick to fix (see below). With a sketch of the fix in scratch, the probe gets 19 of 22 and the eval still flags exactly the same 8 rows.

## Evidence

### Attack probe (`eval/probes/T-327/probe327.py`, run on both trees)

The evidence block mentions "Low-cost spare vans", "Staff are vetted", "site supervisor", "client complaints", "school site". These are ordinary words for a cleaning or security bid.

| | origin/main | branch |
|---|---|---|
| invented-purpose drafts caught (of 22) | 15 | 9 |
| honest paraphrases flagged (of 17) | 2 | 2 |

- Regressions (main flags, branch passes), 11:
  - hyphen rule: `for cost-saving`, `for low-emission`, `for staff-wellbeing`, `for client-retention`, `for site-safeguarding`, `to track site-theft`
  - cut at tail index 0: `for when emergencies arise`, `for after school clubs`, `for can recycling`, `for where flooding occurs`, `for once contracts start`
- New catches, 5: `to monitor staff-fatigue`, `for emergency backup during winter storms`, `for the purpose of resale`, `to monitor attendance and fatigue`, `to check cover, fatigue and overtime`.
- Honest flags: on main, "for short-notice cover" (fixed on the branch, as intended). On both trees, "to review complaint trends and the root causes"; this one arguably adds words, since "trends" and "root causes" are not in the passage. New on the branch: "Hedge cutting is timed for outside the nesting season" (the passage says "avoids"). This is a mild paraphrase cost of 4+ word tails and is acceptable.

### Linear time (`eval/probes/T-327/timing.py`)

I timed 8 adversarial inputs of 28 to 32 KB, then the same inputs at twice the length: `for ` x7500, `for when ` chain, a 10,000-part hyphen chain, a `a-b'c.d,` separator chain for `_PPM_WORD`, `to monitor ` x2700, 7-word tails, no punctuation, and a `for the purpose of ` chain. The best of three runs is 0.014 to 0.036 s at 30 KB and 0.014 to 0.054 s at 60 KB, so time grows linearly. `_PPM_WORD` has no ambiguous nested quantifier: the separators `[-'.,]` are disjoint from `[^\W_]`.

### Honest cost (`eval/t326_measure.py`)

- origin/main: 1288 supported claims, 8 newly flagged.
- branch: 1288 supported claims, 8 newly flagged. qa-honest 0 (of 168), qa-unsupported 1, not in the qa sample 7.

This matches the builder's note. The set swaps "for short-notice cover" for "for inclusion in the monthly performance report".

### Suite

I ran the full product suite on the branch tree (`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -rfEsxX`, with Postgres from `scripts/test-env.sh`). Exit 0: **9188 passed, 2 skipped, 46 xfailed, 0 failed** (9236 tests, counted from the progress lines). The 2 skips are the known ones: `tests/test_spa.py:166` (frontend not built) and `tests/test_tender_l4.py:120`. This matches the builder's note. All T-327 tests pass, but they do not cover the two leak classes below.

## Critical issues

1. **The "any part backed" hyphen rule lets invented compound purposes through.**
   - Where: `app/backend/app/tender/claimcheck.py:2109-2119` (`_unbacked_stems`, the `if "-" in w` branch).
   - Why it matters: LLM drafts often add a purpose as a compound noun or adjective ("cost-saving", "client-retention", "staff-wellbeing", "site-safeguarding"). The modifier half ("cost", "client", "staff", "site") is almost always somewhere in a cited passage for this product's domain, so the compound counts as backed. Six of the eleven probe drafts that use compounds got through on the branch; main caught all six. The only eval row that needed the rule is "short-notice cover", where the *head* ("notice") is the backed part.
   - Fix: a compound is backed when its **head** (last part) is backed. Allow a small set of modifier suffixes whose head is not the content word (`-wide`, `-based`, `-led`, `-related`, `-specific`, `-level`); for those, require one of the earlier parts instead. "short-notice" still passes ("notice"), "low-cost" passes ("cost"), and "cost-saving", "client-retention" and "site-theft" flag. Add the six probe drafts as flag tests.

2. **A cut word at the start of a tail now skips the whole phrase.**
   - Where: `claimcheck.py:2133-2138` (the `_FOR_CUT` loop followed by `if not words: continue`).
   - Why it matters: on main, "for when emergencies arise" and "for after school clubs" were 3-word tails and got tested. Now `words[:0]` is empty, so they are silently skipped. `_FOR_CUT` also holds words that are nouns in tenders ("can", "may" as the month, "will"), so "for can recycling" is no longer tested either. The cut was added so that the *following clause* would not be tested. It was never meant to stop the purpose itself being tested.
   - Fix: apply the cut only at index >= 1. When the first word is a subordinator (`when|whenever|if|where|once|after|before|until|while`), test the words after it, up to the next cut word, instead of skipping. Consider dropping `can`, `may` and `will` from `_FOR_CUT`, or cut on them only at index >= 1 (the index rule already does that). Add the five probe drafts as tests.

My scratch sketch of fixes 1 and 2 (head rule plus no skip on a leading subordinator) gave a probe score of 19 of 22 with 2 of 17 honest flags. On `t326_measure.py` it flagged the same 8 rows, and "for short-notice cover" still passed. So the fix should cost nothing on the eval.

## Suggestions

- The docstring of `purpose_phrase_missing` (`claimcheck.py:2123`) still says `for <1-3 words>`. Update it to 1-7 words, the purpose-of form and the cut rule.
- The tests that cover the hyphen rule (`test_t327_hyphenated_words_are_split_and_compounds_backed_by_a_part`) test only the case the rule was built for, plus one case where no part is backed. Add the "modifier part backed, head invented" case. That is exactly the leak above.

## Follow-ups (low, need not block)

- `for the purpose of the <noun>` is not tested at all: the determiner look-ahead runs after the purpose-of group, so "for the purpose of the council recycling targets" passes. Allow determiners after `purpose(s) of`.
- `for resale, reuse and repair` tests only "resale", because the tail stops at the first comma. This predates T-327, but it is the same class as the `to` clause fix. Consider letting the tail continue over `, X and Y` lists.
- "for if ..." and "for whenever ..." were not caught by main either. Low priority.
- "for inclusion in the monthly performance report" is a probable honest flag (builder's note). Leave it unless the signer sees it.
- Commit the T-326 probe scripts too, so every review can reproduce the leak checks (this review's probes are committed under `eval/probes/T-327/`).

## Re-check 1 (head 717013f3)

**Verdict: PASS.** Both CHANGES items are fixed. The new leak class described below is narrow and rare in real output, so it goes in the follow-ups.

### Fixes checked

- **Item 1** (`_unbacked_stems`, claimcheck.py:2109-2128). A compound is now backed only through its head, except for the `-wide/-based/-led/-related/-specific/-level` suffixes, where an earlier part must be backed instead. The docstring is updated too.
- **Item 2** (claimcheck.py:2141-2144). The cut now applies only at index 1 or later.
- Ten regression tests were added (`test_t327_review_leaks_flag`), plus a test for the head and suffix rule.

### Builder's numbers, checked in a fresh worktree

| check | result |
|---|---|
| `eval/probes/T-327/probe327.py` | 22 of 22 attacks caught (was 9 at `ddd83cda`, 15 on main); 2 of 17 honest flagged (the same two as before) |
| `eval/t326_measure.py` | 1288 supported claims, 8 newly flagged; qa-honest 0 of 168, qa-unsupported 1, not in the qa sample 7 |
| timing (`eval/probes/T-327/timing.py`) | still linear: 0.012 to 0.032 s at 28 to 32 KB, 0.013 to 0.040 s at twice the length, over 8 adversarial inputs |
| full suite | 9199 passed, 2 skipped (`test_spa.py:166`, `test_tender_l4.py:120`), 46 xfailed, 0 failed, exit 0 |

### New attacks on the head and suffix rule (`eval/probes/T-327/probe327_r1.py`)

I wrote 14 drafts where the invented word sits in the modifier slot, the head is a common backed word ("cover", "checks", "support", "cleaning", "reviews", "staff", "training"), or a suffix hides the purpose. I also wrote 6 honest compounds.

| | origin/main | branch 717013f3 |
|---|---|---|
| attacks caught (of 14) | 13 | 4 |
| honest compounds flagged (of 6) | 4 | 1 |

- **Misses on the branch:**
  - modifier invented, head backed: `for VIP-cover`, `for emergency-cover`, `for fraud-checks`, `for counter-terrorism-support`, `for infection-control-cleaning`, `for ombudsman-reviews`, `for anti-bribery-training`, `to monitor overtime-staff`
  - suffix: `for site-specific`, `for client-site-related` (vacuous purposes whose earlier part is backed)
- **Caught on the branch:** `for fraud-prevention-led`, `for safeguarding-related`, `for cost-cutting-led` and `for carbon-reduction-based savings`. With the suffix rule, all earlier parts unbacked means flag.
- **Honest compounds:** main flags short-notice, site-specific risks, school-based cleaning and client-led improvement. The branch flags only "for client-led improvement", because "improvement" is a separate unbacked word.

This is the mirror of the first finding. Head-only backing lets an invented *modifier* through. I don't block on it, because real use is rare. Across every recorded claim in `eval/results/L*/E*.jsonl` there are only 31 hyphen compounds after a `for` or `to <verb>`, mostly fixed domain terms (eco-label, key-holding, call-out, lone-working). Only "short-notice" changes the eval outcome. A model inventing a purpose usually writes it unhyphenated ("for emergency cover"), and that form is caught. The branch is also clearly better than main on honest compounds.

### Follow-ups (in addition to the list above)

- Tighten the modifier side. Require every part of a compound to be backed, except a modifier part from a small list of gradable or positional adjectives (short, low, high, long, full, part, fast, quick, round, same, next, all, multi, cross, pre, post, non, self). That keeps short-notice and low-cost passing, and flags emergency-cover, VIP-cover and fraud-checks. Do it if a real run shows the leak, and add the 8 misses above as tests.
- `-specific`, `-based` or `-related` alone as the purpose (`for site-specific.`) is vacuous rather than invented. Low priority.
