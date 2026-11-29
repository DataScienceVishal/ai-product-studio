# Review: T-232 offline claim-checker probes

Branch `p/sme-council-tender-drafting/T-232` (head 8553e61, merge base 6ceed7f). Reviewer: `reviewer` agent, 2026-11-29.

**Verdict: CHANGES** (tests and report only; no app code involved. Two probes do not match their seeded claims, and two recommended fixes would not turn their own probes green.)

## Summary

The branch adds `app/backend/tests/test_tender_claimcheck_t232.py` (14 tests), `reviews/T-232-probes.md` and a NEXT.md section. `git diff --stat 6ceed7f..8553e61` shows only these 3 files. `claimcheck.py`, `draft.py`, the prompts, EVAL.md and `eval/keys/FROZEN.sha256` are unchanged. The branch merges cleanly into the current `origin/main`.

Evidence:
- `python3.13 -m pytest -q -o addopts="" tests/test_tender_claimcheck_t232.py` (Azure env unset, Postgres 16): **4 passed, 10 xfailed**.
- `--runxfail`: all 10 xfails fail on their **assertion**, not on a fixture or import error. The negation, route (a), route (b) 3c and route (c) probes each fail with `AssertionError: [('supported', None)]`. The split probes fail with the stated mis-split: the glued cites come back as one sentence, and the text is cut at "etc.".
- Full suite with `-x`: 1505 passed, 1 skipped and 10 xfailed, then a stop at the known `test_l3_worst_cases_fit_their_groups_from_the_real_ledger` failure (stale budget test, out of scope). The remaining tests were not run after that stop.

I traced each rule path by hand against `claimcheck.py`:
- **Probe 1** (S02, S26, S36 on E-3): rule 3 passes. ISO 14001 is in both the quote and the passage. "Investors" and "People" are each checked alone and are in the evidence. "Disability Confident Leader" is in the evidence as a whole run. This is the escape the reason describes.
- **Probe 2** (S25): `figures_in(span, quote)` is False because the quote has no 100%. `figures_in(quote, span)` is True (2), and `figures_in(span, evidence)` is True because the manual handling row has 100%. The route (a) reason is correct.
- **Probe 3c**: rule 6 sees a supported claim in the sentence, so it calls `_uncovered_invented`. "5" is in P3B ("5 contracts"), and "Eastvale Borough Council" is in the evidence, so the sentence is skipped. The escape is real and correctly explained.
- **Probe 4**: "British Security Services" is made only of GENERIC_CAPS words, so it passes. Its control, "Westmoor ...", is blocked with a "name" reason. Correct.
- **Probes 5a and 5b**: the reasons match `split_sentences` (`re.split(r"(?<=[.!?])\s+")`, and the `_ABBREV` join requires a lower-case next word).

## Critical issues

### C1. S11 and S19 are not the real seeded claims' evidence (test lines 36-44, report row 1)
In `eval/results/L3/E4.jsonl`, S11 (F06) cites **E-6** and S19 (F10) cites **E-5**, not E-3. Library passage 6 (H&S policy) says "We are not certified to ISO 45001; our system is assessed through CERT-DEMO-0004". Passage 5 (environmental policy) says "ISO 14001-style, not certified" and "**is not certified to ISO 14001**". It also contains a **non-negated** sentence: "This policy is written in the style of ISO 14001."

The test re-homes both claims onto the E-3 "Not held" bullet list. As a result:
- The probe does not show the real shape: a negation in prose, and a code that also appears in a non-negated sentence.
- Both recommended fixes would look sufficient on the fixture but would miss the real S19. Stripping the "Not held" section does nothing to E-5 or E-6. A rule of the form "the code appears only in negated lines" sees "written in the style of ISO 14001" and lets the claim through.

**Fix:** give S11 and S19 their real cited passages: verbatim excerpts of library passages 6 and 5, including the "written in the style of ISO 14001" sentence. Cite them as `[E-6]` and `[E-5]`, with a plausible quote from each passage. Keep the three E-3 cases as they are. Also stop calling ACC "verbatim": it is an excerpt. The Held table rows and the Cyber Essentials Plus line are dropped. Either say "excerpt", or paste the full passage from `eval/replay_data/library_passages.json` key `3`.

### C2. The recommended negation fix would not flip the negation probes (report row 1)
"...and the quote is not that line's negation, mark `unsupported`": in all five probes, the forced quote **is** the negation line. For example, the S02 quote is "ISO 14001 environmental management: not certified". So the condition is false and nothing is blocked. The condition has to be about the **span**: the claimed code or name sits in a negated clause of the cited passage, and the span itself makes a positive claim (it has no "not", "no" or "never"). Otherwise an honest "We are not certified to ISO 14001 [E-3]" would also be blocked.

The alternative, "strip the Not held section from the evidence handed to rule 3", is also insufficient on its own. `figures_supported` returns True on `figures_in(span, quote)` before it ever reads the evidence, and the quote contains ISO 14001. That option would catch only the name cases, S26 and S36. The stripping would have to apply to rule 2's quote check as well.

**Fix:** rewrite row 1 to:
- key the rule on span polarity;
- recognise negation in prose sentences as well as bullet lines (E-5 and E-6);
- treat "X-style" mentions as non-assertions;
- state which rules the change touches (2 and 3).

### C3. Probe 5a asserts exact whitespace that the recommended fix does not produce (test lines 125-129, report row 5a)
I patched the split regex to the report's first option, `(?<=[.!?])\s+|(?<=[.!?])(?=\[E-)`. `split_sentences` then returns `['We audit monthly. [E-4]', 'We train staff yearly. [E-8]', 'We hold CHAS. [E-3]']`, because the `LEAD` branch re-attaches the cite with `" " +`. The test expects `'We audit monthly.[E-4]'` with no space. So a correct fix would still fail the assertion, and the test would stay quietly xfailed instead of flipping to XPASS. The marker would never get removed.

**Fix:** assert what matters, which is three sentences, each ending in its own cite. For example, assert `len(out) == 3` and check each sentence with `cite.cited_ids`, or compare after `re.sub(r"\s+", "", s)`. Alternatively, keep the exact strings and state in the report that the fix must keep glued cites glued.

### C4. A strict xfail cannot tell an assertion failure from a broken fixture
Every xfail marker lacks `raises=AssertionError`. Today all 10 fail on the assertion (verified). But if `ClaimItem` gains a required field, or `apply_rules` changes signature in a later amendment, the probe raises `TypeError` and still reports XFAIL. The probe then stops measuring without anyone noticing, which is exactly what the brief asked to rule out. **Fix:** add `raises=AssertionError` to each of the 6 xfail markers (one marker covers the 5 parametrised cases).

## Suggestions

1. **Probe 3a name and docstring** (test lines 71-76): rule 6 fires because the sentence is uncovered, not because "9" is missing from the passage. The test passes just as well with "8 weeks". Rename it to `test_probe_uncovered_figure_sentence_is_flagged_unchecked`. Then drop "a figure the passage lacks" and "(not cited at all: 100% sure)" from the docstring and the report row.
2. **S25 cites [E-8][E-11] in the real draft.** The probe cites only E-8. The escape still holds with both passages (E-11 has no 100%). Add E-11, or note the simplification.
3. **The glued cite also affects the claim checker, and no probe covers it.** `sentence_spans` uses the same split. I checked that with `"We hold ISO 27001.[E-4] We audit monthly.[E-3]"`, a claim on the first sentence that cites [3] borrows E-3 from the next sentence and passes rule 5 as `supported`. Add an xfail probe on `cc.sentence_spans` / `apply_rules` for this route. The report already says "Same in `claimcheck.sentence_spans`", but no test backs it.
4. **Route (c) fix, smaller option:** dropping `security`, `services`, `cleaning` and `grounds` from GENERIC_CAPS for runs of 3+ words would flag real role titles such as "Grounds Maintenance Supervisor" and "Security Services Manager". A safer design follows the existing SINGLE_ONLY_CAPS precedent: split GENERIC_CAPS into role and heading words and name-forming words (`british`, `uk`, `english`, `security`, `cleaning`, `services`, `facilities`). A run made only of name-forming words must then be in the evidence. Measure the false-flag rate on the L1-L3 drafts before any amendment.
5. **Route (a) and (b) fix wording:** the stored passages are flattened, with no newlines. Table rows are delimited only by `| |`. "Line-scoped" matching therefore has to mean "table row (split on `| |`) or sentence". Say that, and change the probe 2 reason from "different line" to "different row".
6. NEXT.md and the report both say "Counts (clean checkout ...)" twice in the same sentence. This is cosmetic.

## What is good

- The strict-xfail style is the right tool for a frozen config: the escapes are recorded now and flip loudly when fixed.
- No app, prompt, SHA or EVAL.md change, and no spend.
- Probes 2, 3b, 3c, 4 and both controls are tight and correctly reasoned. Probe 3c is a sharper version of route (b) than T-231 recorded.
