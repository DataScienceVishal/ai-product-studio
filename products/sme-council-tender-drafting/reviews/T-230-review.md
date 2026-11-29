# T-230 review: claim-checker rule-side false-flag fixes

Branch `p/sme-council-tender-drafting/T-230-checker`, diff `6efef1c..HEAD` (commits 0259258, 2bc368f). Reviewer: reviewer agent, 2026-11-29.

**Verdict: CHANGES**

## Summary

The work is careful, and the report is honest about what it can and cannot show. Rule 2 normalisation, the multi-id citation fix, the stored `model_verdict`/`model_quote`, the 1,700-character passage cap and the freeze-test change are all sound. The arithmetic behind APP_PASSAGES=6 is correct.

Two loosenings let false claims through that the old rules blocked. I reproduced both with direct `apply_rules` probes, running the old code (`git show 6efef1c:.../claimcheck.py`) and the new code on the same inputs. Both come from the T-229 fix list as written, so this is not the builder going off-spec. But the brief for this task says a loosening that admits false claims is a blocker, and both of these defeat the reason the rules exist (DESIGN 4.4: "a number drift (the numeric match)" and "a missed claim is never flagged"). The replay's 40/40 does not cover either case. The report says so for the first; the second only appears as a "known residual".

Tests on HEAD, run by me: fresh Postgres 16 cluster (port 55433, role studio), python3.13 venv with requirements.txt + requirements-dev.txt, all `AZURE_OPENAI_*` env vars unset, `python -m pytest -q -o addopts=""` in `app/backend`: **1588 passed, 1 skipped, 0 failed** (345 s). This matches the builder's figure.

## Critical issues (must fix before merge)

### C1. Rule 3 against the union of cited passages lets a drifted figure or year through (app/tender/claimcheck.py:329)

`figures_in(span, evidence)` now passes any figure that appears anywhere in the cited passages. The library passages are dense with figures: across the 32 passages in `eval/replay_data/library_passages.json` the median is 19 distinct figures per passage (max 33), and 29 of 32 hold two or more distinct years. So a drafter that picks the wrong number or year from the same passage, which is the realistic drift, now passes the rule even when the model's own quote shows the right figure.

Probe (both cases blocked by the old rules, supported by the new):
- passage `Client satisfaction was 94.6% in 2023, up from 93.1% in 2022.`, claim `Client satisfaction was 93.1% in 2023 [E-1]`, model verdict supported, quote `Client satisfaction was 94.6% in 2023`. Old: unsupported (figure). New: **supported**.
- passage `We have held ISO 9001 since 2021. Our 2019 accounts were audited.`, claim `...since 2019`, quote `...since 2021`. Old: unsupported. New: **supported**.

DESIGN says nothing the model says can raise a verdict above what the rules allow. Here the backstop is only the model verdict, and the model said `supported`.

**Fix (rule side, cheap, keeps the rescues):** check each span figure against the quote first. Fall back to the cited passages only when the quote holds no conflicting figure, meaning every figure in the quote is also in the span. That keeps the joined-bullets case the diagnosis targeted (quote `payment in 30 days`, claim `30 days and 95% local suppliers`: the quote's figures are a subset of the span's, so 95 is looked up in the passage). It blocks the drift case, where the quote holds 94.6 and the span does not. A tighter alternative is to look a fallback figure up only in the passage sentence or bullet that holds the quote, or the adjacent one. Add both probes above as regression tests in `tests/test_tender_claimcheck_t230.py`.

### C2. Rule 6 now skips any sentence holding a supported claim, however small (app/tender/claimcheck.py:346)

`if any(c.verdict == "supported" for c in inside): continue` stops the detector from firing for facts no claim covers. This is exactly the scenario the original `test_a_tiny_span_does_not_cover_the_facts_of_a_long_sentence` guarded. The builder rewrote that test (tests/test_tender_claimcheck.py:173) with `quote="x"`, so it now passes only because the tiny claim fails rule 2. With a valid quote it fails open.

Probe: draft `We are proud of our work and we hold ISO 9001 across 40 sites [E-1].`, passage `We take pride in our work.`, one model claim `We are proud of our work` (supported, quote `We take pride in our work`). Old: supported + **unchecked** (blocks). New: supported only, **passes export**. ISO 9001 and 40 sites are in no passage. The same happens with `We hold ISO 9001 [E-1] and employ 500 staff.` when the model only claims the first half.

The diagnosis' intent was "week numbers, years". **Fix:** in a sentence that holds a supported claim, skip only the uncovered triggers whose facts are in that sentence's cited passages. That means figures and codes via `fact_tokens`, and capitalised runs via `names_missing` against those passages. Still emit `unchecked` when any uncovered figure, code or name is in no cited passage. That keeps the week-number and year rescue (they are in the passage) and restores the safety net for invented facts. Restore the original test with a valid quote, so it asserts `unchecked`.

### C3. Name rule accepts a name assembled from passage words (app/tender/claimcheck.py:210-224)

Each word of a multi-word name is matched independently against every token of the cited passages, and lower-case words count. So:
- `Sarah Jones` passes when the passage names `Sarah Patel` and `Tom Jones`.
- `Green Park Council` passes when the passage says `green spaces and park areas`.
- `Regional Services Group Ltd` passes when the passage has none of it, because every word is in `GENERIC_CAPS`.

The old rules blocked all three. This is the spec's wording ("ignore words that appear in any passage"), but an invented client or person built from passage vocabulary is a seeded-claim class (client: 10 of 40).

**Fix:** a multi-word run passes when the whole run is in the evidence case-insensitively, or when every word *not* in the whole-run match is in `GENERIC_CAPS`. Allow word-by-word matching only for single-word names. Then `Contracts Manager` and `Quality, Health and Safety Manager` still pass, but `Sarah Jones` does not. Also drop `council`, `city`, `borough`, `trust`, `group`, `ltd`, `limited`, `plc` from `GENERIC_CAPS`, or require at least one non-generic word in a run to be in the evidence, so a client name made only of generic words is not waved through.

## Suggestions (non-blocking)

1. **tests/test_tender_claimcheck.py:443:** operator precedence. `assert v == "unsupported" and "figure" in r or "name" in r` parses as `(A and B) or C`. Parenthesise the `or`.
2. **tests/test_tender_draft.py:291:** the docstring still says "Only the pair condition and the cap of 8 can bind here; 21.5k never does". At 1,700 characters the 21.5k bound binds at k=8 (21,612). Update it.
3. **Cross-passage ellipsis (`quote_in_any`, claimcheck.py:182):** this accepts a quote spliced from two passages. One probe (`Supervisors are trained … All officers are DBS checked` supporting `Supervisors are DBS checked`) is now supported, where the old rules blocked it. The quote rule was never a semantic check, so this is acceptable. Note it in DESIGN as a known limit, and have the T-229 E4 rerun count rule-2 passes that came through an ellipsis.
4. **Provenance of `GENERIC_CAPS`:** state where the list came from (demo fixtures and library vocabulary, or E2 rows). E2 includes the drafting held-out packs S01, S05 and S09. If any entry was read off E2 flags, then a later E2-based number is partly in-sample. EVAL.md row 31 allows tuning on demo packs and the dev trap set only.
5. **Fixture invalidation:** 15 of 15 claimcheck fixtures and the 16 draft fixtures miss at the new passage size. Re-recording costs about $0.48. That is small, but it is spend and should be on the board explicitly, not only in NEXT.md.

## Answers to the lead's specific questions

1. **Can seeded false claims slip through?** Yes, the three classes above. Rule 2 itself is acceptable:
   - fragments under 3 words are dropped only when there are 2 or more fragments, and a quote made only of short fragments fails (probe `We … staff … region` is blocked);
   - mid-word substring matching only affects rule 2, and figures are judged separately (probe `40` against `140` is blocked);
   - the figure and name check uses only the passages cited *in the claim's own sentence* (`cited = c.cited_ids ∩ in_sentence`), so a figure from passage A does not support a claim citing only B (probe blocked, test at t230:98).
2. **APP_PASSAGES 6:** the arithmetic is honest. I recomputed it with the test's own helpers:

   | k | 1,000 chars: draft / pair | 1,700 chars: draft / pair |
   |---|---|---|
   | 5 | 12,991 / 23,663 | 16,491 / 27,163 |
   | 6 | 13,998 / 24,670 | 18,198 / 28,870 |
   | 7 | 15,005 / 25,677 | 19,905 / 30,577 |
   | 8 | 16,012 / 26,684 | 21,612 / 32,284 |

   The 1,700 figures match the DESIGN amendment, and k=6 is the largest that fits. 6 is acceptable as a provisional value, compared only on demo and dev packs as planned. Note that at 1,000 characters k=9 also fit, and the old test's `range(5, 9)` capped it at 8. A better option for T-229: keep k=8 and budget a *total* passage-character cap, for example 6 × 1,700 = 10,200 characters shared across 8 passages. Most library passages are well under 1,700, so the worst case is the same while the drafter keeps depth 8. That is still within the a-priori rule and needs no billing change.
3. **Freeze test:** sound. `in ([], _T230_STALE_ROW)` is exact list equality, so any other drift or a second row fails. The parametrised `APP_PASSAGES` mismatch case mutates the filled text (which carries the code's 6) and the test's `changed != text` guard stops a no-op mutation from passing silently.
4. **Replay honesty and extra fields:** the limits are stated clearly: model verdicts were made on 1,000 characters, quotes are lost, the A/B bracket is explained, and below 0.15 is not claimed. No held-out data was used to *tune* the replay, beyond suggestion 4. The seeded worst case (scenario B) cannot exercise C1 or C2, because a drift-to-a-same-passage figure and a model omission are absent from the 40 seeds. The report says so for C1 and calls C2 a residual. The new dataclass fields have defaults. The app inserts `Claim` field by field (claimcheck.py:435), and the harness uses `asdict`. The full suite, including the export, gate and scorer tests, is green.
5. **Tests:** 1588 passed, 1 skipped, 0 failed (setup above).

## To reach PASS

Fix C1 to C3, add the five probes above as regression tests (drift figure, drift year, tiny-span supported claim with uncovered ISO and figure, `Sarah Jones` swap, generic-only client), restore the original tiny-span test with a valid quote, and re-run the replay to show the rescue counts after the tightening.

---

# Round 2 (fix commit 939a35e)

**Verdict: PASS**, with residual risks recorded below. They must be watched in the T-229 E4 rerun.

Tests on HEAD 939a35e, run by me: fresh Postgres 16 cluster (port 55434), the same python3.13 venv, all `AZURE_OPENAI_*` env vars unset, `python -m pytest -q -o addopts=""`: **1592 passed, 1 skipped, 0 failed** (356 s). That is 4 new tests, and it matches the builder's figure.

## The round 1 issues, checked against my probes

I re-ran every round 1 probe against the new `apply_rules`.

- **C1, fixed (claimcheck.py:130 `figures_supported`).** The figure check now looks at the quote first. It falls back to the cited passages only when the quote holds no figure or code that the span lacks. Results:
  - The drift-figure probe (93.1% claimed, quote shows 94.6%) is blocked again.
  - The drift-year probe (2019 claimed, quote shows 2021) is blocked again.
  - An ISO 14001 claim with an ISO 9001 quote is blocked.
  - The joined-bullets case still passes, as the diagnosis wanted.
  - Tests: `test_c1_*` in tests/test_tender_claimcheck_t230.py.
- **C2, fixed (claimcheck.py:378-387, `_uncovered_invented`).** A sentence that holds a supported claim still gets `unchecked` when an uncovered figure, code or name is in none of the sentence's cited passages. Results:
  - The tiny-span probe (`...hold ISO 9001 across 40 sites`) is blocked again.
  - The half-claimed probe (`We hold ISO 9001 [E-1] and employ 500 staff.`) is blocked again.
  - An uncovered `Leeds City Council` is blocked.
  - An uncovered `Regional Services Group Ltd` is blocked.
  - The original `test_a_tiny_span_does_not_cover_the_facts_of_a_long_sentence` is restored with a valid quote and asserts `unchecked`.
  - The `if ids and inside` skip now applies only when nothing in the sentence is supported. That is stricter than round 1.
- **C3, fixed (claimcheck.py:224-246).** A multi-word name must appear whole in the evidence, or be made only of `GENERIC_CAPS` words. Council, city, borough, trust, group, ltd, limited and plc are now in `SINGLE_ONLY_CAPS`, so they pass only as single words. Results:
  - `Sarah Jones` is blocked.
  - `Green Park Council` is blocked.
  - `Regional Services Group Ltd` is blocked.
  - Role titles still pass.
- **Nits, fixed.** The precedence bug (test_tender_claimcheck.py:444) and the stale docstring (test_tender_draft.py:291) are fixed. `GENERIC_CAPS` provenance is now stated: general tender vocabulary plus acronyms read off the R1 demo fixtures, nothing from E2 or the held-out packs. The cross-passage ellipsis is recorded as a known limit in the replay report.
- **Replay update.** It is honest. The rate bounds went slightly up, to 0.377 (A) and 0.231 (B), and seeded catches stay 40/40. The report says outright that the C1 conflict test cannot run on lost-quote rows, so the E2/E4 figure numbers are optimistic.

## New loosenings checked (residual, not blocking)

All three come from the trade-off the diagnosis accepted: a figure may be backed by the cited passages rather than only by the quote. None of them is a regression against round 1. Each now needs the model to make a specific mistake, and the old rules would have blocked all three.

1. **A quote with no figure in it skips the conflict test.** Probe: span `Client satisfaction was 93.1% in 2023`, quote `Client satisfaction was`, and the passage holds 93.1 for 2022. The result is supported.
   - Optional tightening: when some span figures are not in the quote, use the fallback only if the quote holds at least one of the span's figures. The joined-bullets case still passes under this, because its quote holds 30.
   - Measure the false-flag cost on the demo fixtures before adopting it.
2. **Rule 6 cannot see drift for uncovered figures.** An uncovered figure that appears anywhere in the sentence's cited passages is accepted, even when it is attached to the wrong year or fact. There is no quote to test it against. This is inherent to the "week numbers and years" rescue.
3. **A name made only of `GENERIC_CAPS` words passes.** Example: `British Security Services`. Consider moving `uk`, `british` and `english` to `SINGLE_ONLY_CAPS`.

**Condition for the T-229 E4 rerun:** store `model_verdict` and `model_quote`, and report how many supported claims passed through the passage fallback (residual 1) or the rule 6 skip (residual 2). If any seeded claim escapes through either route, tighten the rule as in residual 1.
