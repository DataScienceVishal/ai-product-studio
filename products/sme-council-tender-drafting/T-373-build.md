# T-373 build (C1 only), run 156b

**Change:** `app/backend/app/tender/planclaims.py` `_backed_elsewhere` (S1 prose backing for a figure in an unreadable table).
- New `_sentences`: naive split at `[.!?]` + space, but a piece ending in a known abbreviation (approx, i.e, e.g, c, ca, est, incl, no, p, pp, para, fig, ref, vs, month abbreviations, ...; `etc.` deliberately excluded because it often ends a sentence) joins the next piece. The abbreviation must be a whole word (`sharp.` does not join).
- Backing still needs the period token in the (joined) sentence. If the figure's piece holds the period itself, it backs as before. If they only meet across an abbreviation join, the noun right after the figure must share its first 4 letters with a claim word (new `_noun_in_claim`). This keeps reviewer probe P6 ("In 2023/24 the depot stored approx. 450 tonnes" vs "450 pothole repairs") blocked, which the plain uppercase-lookahead split would have let export.
- Acceptance is a strict superset of main's: anything backed on main is still backed, so the change cannot add honest blocks; it can only relax (by design, only for abbreviation-joined sentences with a matching noun).

**Tests:** `tests/test_tender_planclaims_t373.py`, 38 cases (6 honest x 3 forms, 6 invented x 3 forms, 2 unit). On main: 12 fail (10 honest flat/chunk over-blocks + 2 unit tests for the new helper). On branch: 38 pass.

**Not done (still on T-373):** S5 placeholder last cell ('-'/'n/a') width, round-1 S2, S3, F3.

## Round 2 (reviewer CHANGES C1-C4, reviews/T-373-review.md)
- C1: `_occurrences` uses `_sentences` too. The plan/actual kind is read over the joined sentence with the abbreviation dot masked (not a clause stop), so "we plan to hold approx. 342" is a plan. The period binding for `rel` stays per naive piece (main behaviour), so joining never makes an unrelated figure count as a period-bound occurrence (an earlier attempt that bound per joined sentence made B1-B3 raw export).
- C2: single letters c/p/v and ie/eg match lower case only; month names dropped; "No."/"Nos." join only before a digit.
- C3: a figure directly after No./Nos./p./pp./para./fig./ref./sec./vol./ch. never backs in `_backed_elsewhere`.
- C4: figures are read once over the joined sentence (one 200-figure cap per sentence, as main) and mapped back to pieces by offset.
- Tests: 8 new INV twins (R2-1..R2-8 = reviewer I-classes C1-C4, own wording) + 2 honest + split-rule unit test, 3 forms each. t361/t361_r2/t367/t373: 301 passed.

## Round 3 (re-check 1 R-1)
- `_NO_END` is case-sensitive ("No."/"Nos." only); lower-case "no." ends a sentence. New INV twin R2-9 (reviewer J1 class); split-rule test flipped.
- Correction to the round-1 claim: acceptance is no longer a strict superset of main's. With more than 200 figures in one joined sentence before the backing figure, the per-sentence cap (C4) hides it and the claim blocks (fail-closed, reviewer K4).
- Known residual (not this task): main's plan/actual reading misses "The 2023/24 target was 342" (reviewer J14), same on main.
