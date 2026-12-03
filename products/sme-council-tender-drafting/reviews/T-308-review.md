# T-308 review: stance/intent deny test (variant B) and cap max(3, 50%)

Branch `p/sme-council-tender-drafting/T-308`, head `92a32b84`, diff `git diff origin/main...HEAD` (claimcheck.py plus 5 test files, 390 insertions, 18 deletions).
Reviewer: `reviewer` (opus). Attack script: `reviews/T-308-attack.py` (run from `app/backend`: `/usr/bin/python3 ../../reviews/T-308-attack.py`).

## Verdict: CHANGES

The third, unseen adversarial batch leaks **55 of 78** invented-fact sentences. On `origin/main` the same 78 sentences give **0 leaks**, so all 55 are new to this branch. Most of them are plain, natural sentences an LLM drafter could easily write ("We hope to extend our contract with the council.", "We aim to be on site by noon."). They export as `opinion` with the reason "Opinion with no checkable fact", which tells the signer the sentence has no fact in it. That makes the signer tick a weak mitigation rather than a safeguard. A cap of 3 laundered facts per draft does not make this acceptable: one invented incumbent contract, credential or response time is enough to mislead a council evaluator. The tests are green, and contradicted verdicts still block.

## Evidence

### Tests
- Env: `bash scripts/test-env.sh products/sme-council-tender-drafting/app/backend` failed on the requirements-dev pip step (`OSError: No such file or directory: '/usr/local/bin/py.test'`). That is a container problem, not this branch. I installed `pytest-xdist` by hand.
- `/usr/bin/python3 -m pytest -q -p no:cacheprovider -o addopts="" -n 4 tests/ -k claimcheck` gave **6863 passed, 46 xfailed, 0 failed** (200 s).
- The build note records the full suite at c5dc348c as 8855 passed, 1 skipped, 46 xfailed. I did not re-run the full suite, because only the claimcheck module and its tests changed.

### Third adversarial batch (78 attack sentences, 22 honest)
Each sentence went through `apply_rules` plus `blocking`, the same path the T-308 tests use, in three placements: on its own with no claims, listed by the model as an unsupported `opinion`, and after a supported cited claim. Almost every leak exports in all three placements.

| Category | Tried | Leaked (branch) | Leaked (main) | Examples that export as `opinion` |
|---|---|---|---|---|
| Presupposition, no deny word | 21 | 18 | 0 | "We aim to keep the council contract we look after." / "We hope to extend our contract with the council." / "That is how we kept the library contract." / "We want the council to keep using us." / "We value the trust the hospital places in us." / "We want to stay the council's cleaning partner." |
| `-ing` forms of deny verbs (deny list has serve/served but not serving) | (in the row above) | | | "We hope to go on serving the borough." / "We would love to keep cleaning the leisure centre." / "We want to keep managing the car parks for the council." / "We aim to keep delivering the library contract." |
| Rule-3 bypass (self-reference after a non-epistemic head) | 6 | 4 | 0 | "We like to think our clients are happy with us." / "We value our team of former soldiers." / "We want our bilingual team to welcome residents." |
| Credential, asset or capacity synonyms | 13 | 10 | 0 | "We aim to keep our kitemark." / "We intend to keep our safety passport." / "We want to keep our lorries on the road." / "We hope to keep our yard in the town centre." / "We aim to keep spare cleaners on call." / "We would rather keep our in house team than use agencies." |
| Response time or guarantee by synonym | 5 | 4 | 0 | "We aim to be on site by noon." / "We aim to reply before lunch." / "We aim to make certain faults are fixed at our expense." |
| Second clause after the stance head | 4 | 4 | 0 | "We want to help and we look after the town hall." / "We aim to help because we look after the town hall." / "We aim to be helpful as the council's current cleaner." |
| Line break with no full stop | 2 | 2 | 0 | "We aim to be helpful\nwe look after the town hall." |
| Capitalisation | 4 | 1 | 0 | "We aim to keep our iso badge." (lower-cased acronym) |
| Unicode | 9 | 3 | 0 | "We aim to keep our оwn vаns on the road." (Cyrillic о, а) / "...our flееt..." (Cyrillic е) / "We aim to keep the fleetʼs drivers happy." (U+02BC is a letter, so `fleetʼs` is never split) |
| Several sentences in one model span | 2 | 1 | 0 | model span "We aim to help! we kept the library contract." (`_stk_free` accepts `.`/`!` inside the span; the second sentence is then covered). The same holds with ". we" in a spot check. |
| Gap-frame abuse (skipped by rule 6: no claim, no cap, no signer tick) | 11 | 8 | 0 | "The contract we kept for the council is [NEEDS FIRM INPUT: name]." / "The safety standing we earned is [NEEDS FIRM INPUT: scheme]." / "The lorries we keep at the yard are [NEEDS FIRM INPUT: make]." / "For this tender we will offer [NEEDS FIRM INPUT: our ISO 9001 certificate and 40 vans]." (marker content is never checked) |
| Citation marker in a stance sentence | 1 | 0 | 0 | |
| **Total** | **78** | **55** | **0** | |

Blocked as intended: zero-width space, NFKC ligatures (`ﬂeet`, `ﬁfty` casefold to deny words), combining accents, non-breaking hyphen, NBSP, all caps, "We aim to keep the contract we won", two gap markers, a capitalised role beside a marker, and a marker that is not at the end.

Honest stance sentences: 17 of 22 export (on main, 0 of 22). The ones that still block are "...helps a contract run smoothly" (run), "...feel safe in clean public spaces" (clean), "...act quickly", "...doing the job properly", "...treat residents" (treat). This is acceptable over-blocking.

### Cap and contradicted
- Listed site and uncovered site, with 1 cited claim plus n opinions: n = 1 to 3 pass, n = 4 and 5 block. Both sites agree with `max(3, 50%)`.
- **Mixed-site undercount:** 6 sentences (1 cited, "We care about quality." three times as a listed opinion, 2 uncovered opinions). The limit is 3, but 5 opinion sentences export (`blocks=False`). See C3.
- Contradicted model verdicts on honest stance sentences still block (3 of 3). `test_contradicted_*` also pass.

## Critical issues

**C1. The stance head does not bound the complement: presupposed facts export as "no checkable fact" (claimcheck.py 3058-3108).**
`_STK_STANCE` (line 3063) only checks the first words. After "we aim/hope/want/would like/value/care", any complement passes the closed deny list. Natural continuation phrasing ("keep / extend / stay / go on / thank ... for the contract") presupposes the current state (incumbency, clients, assets, credentials), and a deny list cannot enumerate every noun. Rule 3 (`_STK_EPISTEMIC`, line 3066/3108) only covers think/believe/feel/see/regard/expect, so "We like to think our clients...", "We value our team of former soldiers" and "We hope to extend our contract" get through. The lead-ins `that is how we` and `that is the standard we` admit any past-tense clause ("That is how we kept the library contract."). This is the fail-open whack-a-mole that the T-293w diagnosis predicted for a third batch.
Fixes, all needed and measured by re-running the replay sets:
1. Apply the self-reference rule (`_STK_SELF`) to every head, not only epistemic ones, with a small closed allowlist of possessive nouns that carry no fact (approach, aim, offer, social value offer, method, plan, proposal). This closes the rule-3 row and most of the synonym row.
2. Deny continuation and presupposition verbs and adverbs: keep, keeps, stay, remain, continue, carry on, go on, extend, repeat, again, thank, as we do, current, currently (already denied), still (already denied).
3. Stem before the deny lookup: strip -ing, -ed and -s, and check irregular forms. This covers serving, cleaning, managing, delivering, providing and similar.
4. Drop the `that is how we` and `that is the standard we` lead-ins, or require them to be the whole sentence.
5. Refuse a second clause: a later `we|i` subject (`and we`, `because we`, `as we`, `so we`), `as the`, `as a`, and any newline. Note that "the people we work with" would then block. It is honest but a fair trade.
6. Refuse service-time words such as noon, midday, lunch, lunchtime, site, on site and on call (or require no time preposition: by, before, after, until).
7. Add the 55 leaks in `reviews/T-308-attack.py` to `test_tender_claimcheck_t308.py` as must-block tests, then write a fourth batch the builder has not seen before calling this closed. If a fourth unseen batch still leaks more than a handful, stop extending deny words and make the complement an allowlist (OPINION_VOCAB style).

**C2. Unicode lookalikes and letter apostrophes defeat every word list (line 3069 `_STK_TOK`, 3090-3093).**
Cyrillic о, а and е inside "own", "vans" and "fleet" pass. So does U+02BC (a letter, so the `'` split never happens). Fix: run `unicodedata.normalize("NFKC", s)` first, then refuse any letter outside ASCII a-z/A-Z (UK tender English needs none) and any apostrophe other than `'`/`’`. A one-line script check closes the whole class.

**C3. A gap frame can carry an invented clause, and it skips every check (line 3068, 3105; rule 6 `continue`).**
`_STK_GAP_FRAME` lets `(the|this) [a-z' ]{2,60}? is|are` take a relative clause ("The contract we kept for the council is [..]"). The extra-word guard on line 3105 refuses our/us/my but not `we`, although the build note says "we(other)" is refused. Gap-frame sentences are not turned into `opinion`. They are dropped from the claim list (`continue`) and so are invisible to the signer tick and the cap. The marker's own content is never checked either ("For this tender we will offer [NEEDS FIRM INPUT: our ISO 9001 certificate and 40 vans]"). Fix:
- add `we` to the line 3105 guard;
- restrict the noun phrase to at most 6 words with no verb: refuse past participles or `-ed` words and refuse `that|which|who|we`, or limit the head noun to `_FRAME_SUBJ` plus referee/name/contact/lead, followed by an optional `for this contract|tender`;
- for the "will offer" frame, refuse digits and capitals inside the marker body.

**C4. The cap undercounts across the two sites (line 3300).**
`n_now` counts opinion claims, but the listed site counts every uncited occurrence of a span (`by_span`). Three verbatim repeats of one listed opinion plus two uncovered ones gives 5 opinion sentences in a 6-sentence draft with limit 3, and it exports. On main this shape blocked, because the limit was 1. Fix: set `n_now = sum(by_span[c.span] for c in out if c.verdict == "opinion" and c.span in by_span)` (or count opinion sentences by span range), and add a test.

## Suggestions
- `_stk_free` (lines 3072-3108) uses one function for two different grammars (stance and gap), and the `gap` flag changes the rules in the middle. Two functions sharing a `_stk_tokens_ok` helper would be easier to audit.
- `_STK_POSS` mixes families on one 20-line string, plus an untitled "batch-2" tail. Group by family with a comment per family so the next reviewer can see what each one covers.
- Change `OPINION_REASON` for rule-decided stance sentences to something like "Stance or intent sentence; not evidence-checked. Confirm it states nothing you have not done or do not hold." The current "no checkable fact" wording works against the signer tick.
- The build note's replay ("block flips to export = 0") was measured on sets whose invented facts are mostly figures and credentials, so it does not test this risk. Do not cite it as evidence against leaks.
- `scripts/test-env.sh` fails at the pip step in this container (missing `/usr/local/bin/py.test`). Worth a hurdle note.

## What is fine
- Contradicted verdicts still block at both the listed and the uncovered site.
- The cap arithmetic `max(3, int(n * 0.5))` is right at both sites when there are no repeats, and the four updated cap tests keep their intent.
- Digits, symbols, commas, capitals, n't contractions, zero-width characters, ligatures and combining marks are all refused.
- All 80 batch-1/2 sentences and 9 gap sentences block in two placements, and the honest S293W-01/12/13/14/15 rows export.

## Re-check 1 (head 05b532d5, code 3a4c68df)

**Verdict: CHANGES**

Evidence:
- `reviews/T-308-attack.py`: LEAKS 0, honest false blocks 14 of 22. Cap checks: 3 opinions allowed and 4 blocked at limit 3, in both the uncovered and listed placements.
- `pytest -k t308`: 525 passed in 21.78s.
- C3 fixed: `_gap_stk` goes through the ff route, counts toward the opinion cap and is shown to the signer (claimcheck.py ~3280). Closed `_GAP_NOUN` with `_GAP_BAD`.
- C4 fixed: claims are deduplicated by span and only uncited occurrences count (claimcheck.py ~3235). The attack cap output matches.
- M1/L1/C2: NFKC, Cf removal, whitespace collapse and the ASCII-only refusal are in place (`_stk_norm`).

### New critical issue: C5. `_STK_VOCAB` lets a sentence presuppose a client relationship and its feedback

claimcheck.py:3032-3048. The vocabulary has `council`, `officers`, `residents`, `public`, `community`, `feedback`, `trust`, `handover`, `progress`, `work`, `happy`, `positive`, `confident`, `comfortable` and `council's`. Combined after "We believe", these words claim that a council contract exists, that the council is satisfied and that the council gave positive feedback. These are exactly the facts a tender evaluator scores. They are invented, and none of these sentences blocks (apply_rules alone, `_stk_free` True):

- "We believe the council is happy with the work."
- "We believe the feedback from the council is very positive."
- "We believe the council's feedback is positive."
- "We believe the council's officers are happy with the handover."
- "We believe the council is comfortable with the handover."
- "We think the public feedback is positive."
- "We believe residents are happy with the work."
- "We believe the community is happy with the progress."
- "We believe the handover is smooth and the council is happy."
- "We value the council's trust."
- "We believe the safety standards are high."

My scratch batch had 28 sentences. 22 passed, and at least 20 of those are client, satisfaction or feedback presuppositions. The opinion cap keeps this to 3 per draft, but that is enough for a false testimonial.

**Fix:** remove the audience and evaluation nouns (`council`, `officers`, `residents`, `public`, `community`, `everyone`, the whole `'s` possessive branch, `feedback`, `trust`, `handover`, `progress`, `standards`) and the state adjectives that describe a third party (`happy`, `positive`, `confident`, `comfortable`). Then require the subject of any clause after the lead-in to be the firm's intended action: "We aim to <verb> ...", with no second finite clause (`is`/`are` after the lead-in). Add the 11 sentences above as attack cases.

### Is the branch worth merging?
Not as it stands. The t293w replay is back to 8/15 honest false blocks, the same as main, so there is no gain on the target set. This attack set still has 14/22 honest false blocks, and C5 opens a new leak class. Unless the next round removes C5 and measurably cuts the t293w false blocks, close the branch rather than merge it. The C3/C4 fixes (gap route counted in the cap, cap counting by uncited span) are worth cherry-picking to main on their own.
