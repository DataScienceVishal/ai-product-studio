# T-373 build (C1 only), run 156b

**Change:** `app/backend/app/tender/planclaims.py` `_backed_elsewhere` (S1 prose backing for a figure in an unreadable table).
- New `_sentences`: naive split at `[.!?]` + space, but a piece ending in a known abbreviation (approx, i.e, e.g, c, ca, est, incl, no, p, pp, para, fig, ref, vs, month abbreviations, ...; `etc.` deliberately excluded because it often ends a sentence) joins the next piece. The abbreviation must be a whole word (`sharp.` does not join).
- Backing still needs the period token in the (joined) sentence. If the figure's piece holds the period itself, it backs as before. If they only meet across an abbreviation join, the noun right after the figure must share its first 4 letters with a claim word (new `_noun_in_claim`). This keeps reviewer probe P6 ("In 2023/24 the depot stored approx. 450 tonnes" vs "450 pothole repairs") blocked, which the plain uppercase-lookahead split would have let export.
- Acceptance is a strict superset of main's: anything backed on main is still backed, so the change cannot add honest blocks; it can only relax (by design, only for abbreviation-joined sentences with a matching noun).

**Tests:** `tests/test_tender_planclaims_t373.py`, 38 cases (6 honest x 3 forms, 6 invented x 3 forms, 2 unit). On main: 12 fail (10 honest flat/chunk over-blocks + 2 unit tests for the new helper). On branch: 38 pass.

**Not done (still on T-373):** S5 placeholder last cell ('-'/'n/a') width, round-1 S2, S3, F3.
