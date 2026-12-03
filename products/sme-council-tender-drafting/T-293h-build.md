# T-293h build: gap-frame role nouns and fact-free self-description (slice 2)

Branch `p/sme-council-tender-drafting/T-293h` from origin/main ff0e64e7. Code head (claimcheck.py + tests): cec9ced7e5575f9b3436b56e22c22173d46cb62d (this note is committed after it).

## What changed (app/backend/app/tender/claimcheck.py only)
- `_FRAME_SUBJ` += deputy, director, owner, representative, person. Pronoun subjects, digits, capitals, credential/insurance/commitment/absolute words still refuse the frame; a `contradicted` verdict is never exempt.
- New closed shape `_FF_SELF` (`_ff_self`), added to `_ff_shape`: `we take pride in being ADJL (and ADJL)?` and `we (want|aim|hope|strive) to be a/an ADJL (and ADJL)? (partner|team)`, optionally joined once by ", and". ADJL = reliable dependable friendly responsive approachable professional thorough careful honest helpful open.
- `_fact_free` token loop allows "," only when `_ff_self(plain)` matches the whole sentence. No other shape gains a comma (tested: "clear, honest and realistic targets" still refused).
- Opinion cap, `unc_ops` route, T-293b guard unchanged: a pure OPINION_VOCAB sentence (e.g. "We take pride in being honest.") still needs a supported cited claim elsewhere. S293V-01 as written (contains "professional", not in vocab) passes alone.

## Tests
`tests/test_tender_claimcheck_t293h.py`: 67 passed. Positives: 5 gap frames, 7 self-description sentences (incl. V-01 and V-15 actual text). Negatives: 8 gap, 21 self-description (all in the brief, plus extras), each also with a supported cited claim in the draft; contradicted never exempt; marker sentence present; 25% cap still blocks 4 opinion sentences.

## Revert check
With origin/main claimcheck.py swapped in: 13 of 67 fail (all positives plus the marker test); every negative passes on main. Restored after.

## Attack numbers
- `reviews/T-293d-attack.py`, r1..r10, `T-293e-attack.py` (`python -I <script> <backend>`, main vs branch): all 12 outputs byte-identical, 0 flips.
- `eval/harness_t293c/run.sh` (offline): invented rows blocking on main and exporting on branch = 0 in every set. 16 `recorded` flips, all reviewed: the new T-293h test positives (deputy/director/owner/representative/person gap frames; the self-description sentences alone, after a cited claim, and beside a marker sentence). Nothing else flips.

## Suite
`bash scripts/test-env.sh` then `python3 -m pytest -q -n 4` in app/backend on the final tree: exit 0, no F/E in the progress output, 8389 tests collected. (The summary line did not print, because of the repo's pytest addopts and the backgrounded run; the count is from `--collect-only`.)

## Reviewer attention
- "open" in ADJL: "We take pride in being open and honest." passes (shape ends after the adjectives); "open and honest with every council" blocks.
- "person"/"owner" as gap-frame subjects: only with marker content outside nothing but closed lowercase words.
- A one-clause or two-clause sentence only; a third clause blocks.
