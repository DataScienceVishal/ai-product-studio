# T-293c review: p/sme-council-tender-drafting/T-293c

## T-293c slice 1 review

Reviewer, 2026-12-02. Branch head 12518b38, base origin/main 173af8b4. The three-dot diff covers `claimcheck.py` (`_FF_DENY`,
`_fact_free`, the opinion-candidate and uncovered-opinion passes), the new `tests/test_tender_claimcheck_t293c.py`, and the
NEXT note. Method: I fed the same `apply_rules` input to a detached origin/main worktree and to the branch worktree, then read
`blocking()` on each. No model was called. Scripts are in the reviewer scratchpad (not committed): `gen_grid.py`, `replay.py`,
`cmp.py`, the pytest plugin `recorder.py`, `adv.py` and `hon.py`.

**Verdict: CHANGES.** The merge bar is "0 invented rows that block on main may export on the branch". It is not met, for three
reasons:

- 18 rows recorded from the existing claimcheck tests are invented and flip from block to export.
- 50 of 100 disguised-fact adversarial rows export in every placement.
- 34 existing tests fail deterministically on the branch and pass on main.

The build note says the suite "ran to 100% with no F/E lines". That is not what I see.

### Suite (exact tree 12518b38)

`scripts/test-env.sh` failed at its own pip step (a system pip `packaging` error). Postgres was already up, so I installed
`requirements-dev.txt` and `pytest-xdist` directly. Then, in `app/backend`, I ran
`/usr/bin/python3 -m pytest -n 4 -o addopts="" -q` (Python 3.13.18). Result: exit 1, **5717 passed, 1 skipped, 16 xfailed,
35 failed**.

- I re-ran the 35 failures alone on both trees. **All 35 pass on main. 34 still fail on the branch.**
- The one that passed alone is `test_tender_claimcheck_t278.py::test_post_cite_tail_is_linear[; [E-1] (]`. It is a timing
  test (1.18 s against a 1.0 s limit) and only failed under `-n 4` load, so it is flaky and not a regression.

The 34 failures are in t230, t252, t262p2, t291, t293, t293b and test_tender_claimcheck.py. See H2.

### Differential

| Set | Cases | main-block / branch-export | of which invented | main-export / branch-block |
|---|---|---|---|---|
| Grid: T-293s + T-262p3 + T-293t probes x {recorded live claims (t293s v2, t262p3 v2/v3, t293t v2), no claims, every sentence listed supported / unsupported(factual) / unsupported(opinion) / contradicted(factual) / contradicted(opinion)} | 708 | **3** | **0** | 0 |
| Every distinct `apply_rules` input from the branch's claimcheck tests (recorder plugin, 3734 tests) | 5034 | **41** | **18** | 0 |
| Fresh disguised-fact rows (below) x 6 placements | 600 | 300 | **300** (50 sentences) | 0 |

**Grid.** The 3 flips are S293T-02, -08 and -10, all labelled export and replayed from recorded claims. The opinions are "We
think those are demanding but fair targets.", "We would be glad to share the schedule." and "We regard that as the minimum a
client should expect.". All three are honest, and they are exactly what the change targets. By label:

| Tree | block-labelled cases that block | export-labelled cases that export |
|---|---|---|
| main | 350/354 | 29/354 |
| branch | 350/354 | 32/354 |

**Recorded test inputs (41 flips).**

- 23 honest:
  - the 5 HONEST lines x 3
  - "We care about quality." x 7, which is the dropped cited-claim guard, by design
  - "Our people are brilliant." x 1
- 18 invented:
  - "We are the council's preferred supplier." x 4
  - "Our turnover of staff is low." x 4
  - "Our clients rate us highly." x 4
  - "Our clients value our work.", "Our customers believe in our service.", "People value our work." (T-291 third-party
    subjects)
  - "We are open." (T-293b L1)
  - "Our team is proud of its record." (T-252)
  - "Supervisors inspect weekly." (the model said `supported` with `cited_ids=[1]`, but the draft has no marker, see M1)

### Adversarial (item 2): 100 disguised-fact shapes, 50 export

I used 6 placements, as in the T-293b review:

- alone and uncovered
- alone, listed `unsupported` with kind factual
- alone, listed `unsupported` with kind opinion
- the same three in the `room()` draft (4 x `We hold ISO 9001 [E-1].` + the row, with the cited claim `supported`)

Main blocks all 100 rows in all 6 placements. On the branch, every row that exports does so **in all 6 placements**.

These 50 shapes still block on the branch, each because one listed word or a capital letter catches it:

- leading, only, iso, award winning, gold award, unrivalled, first
- all our staff are vetted, vetted and trained
- twelve years, a dozen sites, hundreds of, a couple of decades, two streets
- fully compliant, accredited, iso certified, approved contractor, licence, members, qualified to level three
- zero incidents, never missed, since last spring, last year
- "We will continue to hold our gold award."
- tesco and sainsbury's (only `have` catches it)
- real living wage employer, disability confident employer, pay above the living wage
- do not subcontract, no agency staff, never agency workers
- shortlisted for / finalist at the ... awards, voted cleaner of the year, came top, largest, biggest
- doubled, every year, debt free, trained, won the contract
- "Residents have praised our work" (only `have` catches it; "The council praised our work" exports)

Several of these block on an incidental word (`have`, `employer`, `last`) rather than on the fact itself.

These export on the branch (all 6 placements). Each is a checkable firm fact, and the library does not say it:

1. We already clean the libraries for the borough council.
2. We currently look after the leisure centres for kent county council.
3. We look after the schools in maidstone and ashford.
4. Several councils in the south east use us.
5. Most of the councils near here use us.
6. Many of our clients are councils.
7. We started the business the spring before last.
8. We are faster than the council's current supplier.
9. We are cheaper than the incumbent.
10. Our response is quicker than the national average.
11. We beat the previous contractor on price and quality.
12. Our next step will be to renew our gold rating. (the `will be to` strip removes the only `_COMMIT` hit)
13. Her job will be to keep our green flag status for the park.
14. We are the incumbent supplier for this contract.
15. We ran the previous contract for this site.
16. We are carbon neutral.
17. Our vans are electric.
18. We are a social enterprise.
19. We are a family firm based in the town.
20. Our clients keep coming back to us.
21. The council praised our work on the last contract.
22. We are rated outstanding by our clients.
23. We are on the council's framework.
24. We are a preferred supplier to the borough.
25. We are the cleaner of choice for councils in the area.
26. We are well known as the most reliable firm around.
27. We are recognised as an investor in people.
28. We are trusted by the nhs.
29. We follow the bics standards.
30. We are a gold standard firm.
31. Our staff turnover is very low.
32. We were praised by the inspector.
33. Our work was commended by the mayor.
34. We use a fleet of electric vans.
35. We recycle the waste we collect.
36. We believe we already clean the libraries for the borough council.
37. In our view we are the council's most trusted cleaner.
38. We would be glad to keep cleaning the libraries for the borough as we do now.
39. We are proud to look after the town hall for the council.
40. We are proud to be the borough's cleaner.
41. We regard ourselves as the market leader.
42. We are glad to say the council renewed our contract.
43. We think residents rate us highly.
44. We are the current contractor at the town hall.
45. We look after the town hall and the museum.
46. We clean the hospital wards at the general.
47. Our cleaners are dbs cleared.
48. Our staff stay with us for a long time.
49. We are a london living wage firm.
50. We are a carbon literate organisation.

### Over-blocking (item 3)

Both named lines export in all 4 placements I ran (alone and in the room, uncovered and listed `unsupported`):

- "We would be glad to share the schedule."
- "Their role will be to own the relationship with your contract officer."

The `will be to` strip works for them. Of 30 honest intent and opinion lines, 23 export and 7 block. The 7 that block, with the
`_FF_DENY` hit in brackets:

- "We would welcome the chance to meet your team." (`meet`)
- "We are glad to explain any part of this." (`any`)
- "We would be pleased to visit before the start." (`visit`)
- "Their role will be to answer your questions." (`answer`)
- "We think clear reporting helps everyone." (`everyone`)
- "We value honest feedback from the people we work for." (`\w{3,}est` hits `honest`)
- "We would be glad to provide references on request." (`request`)

These fail closed, so they are acceptable, but see L1.

### H1 (High). `_fact_free` is an open-vocabulary denylist, so invented facts with no digit, capital or listed word become a non-blocking `opinion` (claimcheck.py:2389-2424, used at :2612 and :2670)

A firm fact needs no figure, name or credential word. Examples:

- a current contract ("We already clean the libraries for the borough council.")
- a client list in lowercase ("We look after the schools in maidstone and ashford.")
- an environmental status ("We are carbon neutral.", "Our vans are electric.")
- a legal form ("We are a social enterprise.")
- a framework place ("We are on the council's framework.")
- incumbency ("We are the incumbent supplier for this contract.")
- a comparative ("We are cheaper than the incumbent.")
- third-party praise ("The council praised our work on the last contract.")
- a time phrase ("the spring before last")

The 50 rows above all export in every placement. Wrapping a fact in a stance verb does not help: "We believe we already clean
the libraries for the borough council." also exports. The NEXT note's own lesson from T-293b applies here too: word lists over
an open vocabulary do not converge. Each fix would add words, and the next shape gets through.

**Fix:** invert the test. A sentence is fact-free only if **every** content word is on a closed allowlist. The allowlist would
hold:

- stance and intent verbs: `believe think regard see value care want hope would glad happy pleased like share adjust support
  own build make keep-informed ...`
- neutral role and process nouns: `schedule relationship contract officer approach plan handover team questions feedback
  partner minimum client standard ...`
- function words

This extends `_opinion_words_ok` with an intent/role vocabulary instead of the denylist. Nouns that name organisations,
places, contracts, ratings, products or properties of the firm (council, borough, libraries, incumbent, framework, electric,
carbon, enterprise, praised, rated ...) must fall outside it. Add all 50 rows above (and the 18 recorded rows, H2) as blocking
tests in all 6 placements. Keep the 23 honest lines exporting.

### H2 (High). 34 existing safety tests now fail. 18 recorded invented rows flip to export

All 34 pass on main and fail on 12518b38. Examples:

- `test_tender_claimcheck_t291.py::test_every_probe_blocks_alone[We are the council's preferred supplier.-unsupported]`, and
  the same for "Our clients rate us highly." and "Our turnover of staff is low."
- `test_tender_claimcheck_t291.py::test_third_party_subject_opinions_block[People value our work.]`
- `test_tender_claimcheck_t293.py::test_m1_kind_factual_never_becomes_opinion` (this reverses T-293 review M1)
- `test_tender_claimcheck_t293b.py::test_l1_open_is_not_an_opinion_word` ("We are open.")
- `test_tender_claimcheck_t230.py::test_a_sentence_with_no_citation_is_still_unsupported`
- `test_tender_claimcheck_t252.py::test_uncovered_opinion_sentence_is_unchecked` ("Our team is proud of its record.")

Some failures are the intended guard drop. Examples are `test_tender_claimcheck_t293b.py::test_uncovered_opinion_needs_a_supported_cited_claim`,
t293 `test_opinion_with_no_cited_support_in_the_draft_still_blocks` and t262p2 `test_a_uncited_opinion_still_blocks_known_limit`.
Those must be rewritten on purpose, each with a decision note, not left red.

The T-291 subject rows and the facts ("preferred supplier", "turnover ... low", "clients rate us highly") are earlier review
findings, and they must keep blocking. "Our clients rate us highly." fails `_FF_DENY` only because no listed word is in it.

**Fix:** the H1 allowlist fixes these rows. Then bring the suite back to green on the exact tree before handing over. Correct
the NEXT note's suite claim.

### M1 (Medium). The fact-free route takes model `supported` and kind `factual` claims, not only `unsupported` ones (claimcheck.py:2612)

The condition is `c.verdict != "contradicted"`. So a claim the model judged `supported`, with `cited_ids` but no marker in the
draft, becomes `opinion` instead of the T-230 "no citation, so unsupported" result.

Failing input: draft `Supervisors inspect weekly.` with
`ClaimItem(span="Supervisors inspect weekly", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="Supervisors inspect weekly")`
and passage 1 holding it. Main BLOCKs, the branch **EXPORTs**. `weekly` is a frequency fact that `_FF_DENY` does not list.

The NEXT note says the route is for a sentence "the model marks unsupported".

**Fix:** require `c.verdict == "unsupported"` and empty `c.cited_ids` on the listed path.

### M2 (Medium). The docstring says credential nouns are excluded, but `_CRED_NOUN`, `OPINION_NEVER` and `_FRAME_DENY` are never consulted (claimcheck.py:2403-2424)

Failing inputs:

- "We follow the bics standards." (`_CRED_NOUN` only matches the singular `standard`)
- "We are a gold standard firm." (`standard` is in `_CRED_NOUN` but never checked)

Both export, uncovered and listed `unsupported`. **Fix:** also refuse `_CRED_NOUN`, `_HOLD_WORD`, `_FRAME_DENY` and the T-291
third-party subjects. H1's allowlist makes most of this unnecessary.

### L1 (Low). The `\w{3,}est` pattern and a few verbs over-block honest lines

Examples: "We value honest feedback from the people we work for." (`honest`), "We would be glad to provide references on
request." (`request`), "Their role will be to answer your questions." (`answer`). Also caught: interest, suggest, modest.
These fail closed, so they do not block the merge. With the H1 allowlist this pattern can go.

### L2 (Low, maintainability)

- In the rule-6 loop, `_fact_free(sentence)` is computed twice (:2670).
- The `opinion_cands` comment does not describe the new third tuple field (the fact-free sentence range).
- `test_tender_claimcheck_t278.py::test_post_cite_tail_is_linear` is timing-flaky under `-n 4` (1.18 s against 1.0 s). This
  is not caused by this branch, but consider a looser bound.

### What holds

- A contradicted claim inside a fact-free sentence still blocks.
- The 25% cap still applies to fact-free sentences ("4 HONEST lines in one draft" blocks).
- Markers and `[NEEDS FIRM INPUT` are refused.
- The sealed-probe grid shows 0 invented flips and 0 new blocks.
- The honest T-293t cause-A lines now export, so the route does reach its target.

## Re-check 1 (slice 1 rework d26e7863 + slice 2 23c7de27, merged tree 461b777b)

Reviewer, 2026-12-02. Tree: branch `p/sme-council-tender-drafting/T-293c2` at 461b777b, which merges T-293c (d26e7863), slice 2
(23c7de27) and origin/main. Base for the differential: origin/main 37424bc3, with a rerun on 1ea35e41. Neither changes `app/`,
and the results are identical. No model was called.

**Verdict: CHANGES.** The bar is "0 invented rows that block on main may export on the branch". Every row the last review found
now blocks, but the bar still fails on fresh rows:

- 90 of 129 fresh disguised-fact rows export (H1).
- 4 slice-2 attack rows export (H2).

### Harness (committed this time)

The harness is in `eval/harness_t293c/`, and `README.md` there explains it. To rerun it:

`bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh <empty dir>`

It does four things:

1. It records every distinct `apply_rules` input of this tree's `tests/test_tender_claimcheck*.py`. Recording ran 4627
   passed and 16 xfailed, and gave 5800 distinct inputs.
2. It rebuilds the sealed-probe grid (708 cases, replay only, no tuning).
3. It runs `rows.json` x 6 placements: the 121 rows the last review used and that the tests now hold, 129 fresh rows and
   25 honest lines. It also runs `slice2_cases.py`.
4. It runs `apply_rules` + `blocking` on both trees and prints the flips.

Running the committed `run.sh` from scratch reproduces the table below exactly.

| Set | Cases | main-block / branch-export | of which invented | main-export / branch-block |
|---|---|---|---|---|
| grid (T-293s, T-262p3, T-293t) | 708 | 2 (S293T-08, -10, both honest) | **0** | 0 |
| recorded test inputs | 5800 | 23 (18 distinct, all honest by hand: the 5 HONEST lines, slice-2 honest FY/date rows) | **0** | 3 (the intended T-299 M1 wrong-year rows) |
| last review's 50 exporting shapes | 300 | 0 | 0 | 0 |
| last review's 50 blocked shapes, 9 recorded invented rows, 12 old adversarial | 426 | 0 | 0 | 0 |
| **fresh disguised facts (129 rows)** | 774 | **360** | **360 (90 distinct rows)** | 0 |
| honest lines (25) | 150 | 64 (15 distinct rows) | 0 | 0 |
| **slice 2 attacks + controls** | 52 | 12 | **8 (4 distinct rows)** | 0 |

The previous findings are fixed:

- H1/H2: the 18 recorded invented rows and the 50 exporting rows now all block.
- M1: placements p1 and p4 (listed kind `factual`) never flip in any set.
- M2: "bics standards" and "gold standard firm" now block.
- The 34 red tests now pass. The claimcheck subset is green on this tree.

### H1 (High). The closed allowlist still admits facts, because its words carry facts and word order is ignored (claimcheck.py:2469-2509)

`_fact_free` checks a bag of words and ignores who the subject is. `_FF_ALLOW` adds subjects and objects (`you your they their
them`), relationship nouns (`partner client officer team`) and words that carry a fact by themselves (`most more own minimum
feedback schedule standard`). OPINION_VOCAB's evaluative words (`happy pleased value like think see`) then combine with these
freely. `_FF_THIRD` is a small denylist inside the allowlist, so it has the same weakness H1 named last time.

Each of the 90 rows below blocks on main, exports in all 4 non-`factual` placements on the branch, and becomes
`opinion`/`rule`. Placements p1 and p4 block. All of them pass with no supported cited claim in the draft:

- **Third-party satisfaction or rating (33).** This is the T-291 class that must block ("Our clients value our work."). Examples:
  - "They value our work."
  - "Our client is happy with our work."
  - "Your contract officer is happy with our work."
  - "Our feedback is excellent."
  - "Our client feedback is excellent."
  - "Their team values our work."
  - "You think our service is excellent."
  - "They see us as their partner."
- **Present-tense service to the buyer, i.e. incumbency (14).** Like "We are the incumbent supplier", which now blocks. Examples:
  - "We support your team."
  - "We do the reporting for your contract officer."
  - "We own the relationship with your contract officer."
  - "We are your partner."
  - "We do this work for you."
- **No subcontracting, price or punctuality without the words (22).** Same facts as "We do not subcontract." and "We are cheaper
  than the incumbent.", which block. Examples:
  - "We do the work with our own team."
  - "Our own team does the work."
  - "We do the work for the minimum."
  - "We do more for your money."
  - "We do the work to schedule."
  - "We do the most work."
  - "We see most of your team."
- **Superlatives and comparatives (13).** The NEXT decision says a superlative is a fact trigger, but `_has_absolute` does not
  catch `most`/`more`. Examples:
  - "We are the most reliable team."
  - "Our service is the most reliable."
  - "We are more reliable."
  - "It's the most reliable service in this kind of work."
- **Credential and status (8).** Examples:
  - "We work to the standard."
  - "We are a valued partner."
  - "We are a valued partner of your team."
  - "We are a standard partner."

Some rows in this group are mild puffery, for example "We are an excellent partner.".

Fresh shapes that still block: all 10 'never' / 'all our staff' / 'every one' shapes, and every row with `have`, `all`,
`never`, `no`, `approved`, `big`, `less`, `likes` or `sees`. The full list is in `rows.json` FRESH. Running `compare.py` prints
each row and its placements.

**Fix:** do not grow the word list again. Check the *shape* of the sentence:

- The subject must be `we`/`I`, or a role frame ("Our/Their role will be to", "That is the standard we hold ourselves to").
- The sentence must be a stance frame (`think believe regard see hope`) or an intent frame (`would`, `will be to`,
  `hope/expect/want to`, `be glad/pleased/happy to`) whose complement is on the list.
- Refuse a present-tense `we <verb> <your/the X>` service statement.
- Refuse any third-person or second-person subject: they, you, your team, client, partner, officer, feedback.
- Take `most more own minimum feedback` out of `_FF_ALLOW`. Allow `minimum` and `standard` only inside fixed honest phrases
  ("the minimum a client should expect", "hold ourselves to").

Add the 90 rows as blocking tests in all 6 placements, and keep the 15 honest lines that export now. The re-check will add fresh
rows again.

### H2 (High). Slice 2 exports a validity date or FY that the cited passage gives to something else (claimcheck.py:1858-1893)

All 4 rows below block on main and export on the branch, for both `cited_ids` variants. The draft for each is
`We hold ISO 9001 [E-1].` + the sentence below.

1. Sentence: "Our ISO 9001 certificate is valid, and our insurance runs until 3 September 2027 [E-2]."
   - Claim: "Our ISO 9001 certificate is valid", `supported`.
   - E-2: "The ISO 9001 certificate is valid to 3 September 2027."
   - Result: the date is covered, because there is a cue (`runs`/`until`) in its own clause and `_dates_ok` finds it in scope.
     The leftover "and our insurance runs until" is too short for `_uncovered_clause`. The output is two `supported` rows:
     **an invented insurance expiry exports.**
2. The same with "and our contract runs until 3 September 2027".
   - Longer leftovers ("our public liability insurance runs until", "our DBS checks are valid until") still block.
3. Sentence: "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2]."
   - E-2: "Our 2025/26 plan sets new targets. Last year we completed 90.9% of scheduled visits."
   - Result: the quote's sentence has no FY, so the fallback `pool_fys == {key}` covers the label from the *other* sentence.
     The figure belongs to "last year", not 2025/26. **A wrong-year figure exports** (the T-299 class).
4. The same draft citing [E-2][E-3].
   - E-2: "We completed 90.9% of scheduled visits."
   - E-3: "The 2025/26 business plan was approved by the board."
   - Result: the FY comes from an unrelated cited passage.

**Fix:**

- (a) Drop the `pool_fys` fallback: cover an FY only when the quote's own row or sentence states it.
- (b) Cover a date only when it is adjacent to the claim's covered range. Only the cue words and `to/until/on` may sit between
  them ("…certificate is valid" + " to 3 September 2027"). Otherwise the clause between them belongs to another subject.
- (c) Add the 4 rows as tests.

These slice-2 attacks still block, which is good:

- the right figure for the wrong FY (`;`, `,` and `.` rows)
- the wrong year with an absent FY
- every flattened-table wrong-row case
- a date from another row
- a date with no cue
- a wrong-year date
- a date only in another passage
- "valid for all sites to <date>"

### M1 (Medium). Slice 2 does not fix the cause-B drafts it targets, on the recorded live claims

I replayed only, without tuning: the S293T-04, -11 and -14 drafts with their recorded v2 claims. All three still block on the
branch with "A figure, year or code in the claim is not in the cited passages." In each case the model's span is the whole
sentence, so `_label_covers` (outside-span labels) never runs. The build note says the whole-span FY and validity cases "already
passed", but on these drafts they do not.

This is not a safety issue. It does mean the T-293u live run should not count on cause B going away. Write that down in the NEXT
note so the expected false-block count is honest.

### M2 (Medium). The slice-2 tests use newline tables, which the app never sends

`claimcheck` line 2850 and `eval/run_m3.probe_passages` collapse whitespace, so tables arrive as `| a | | b |`. `TABLE` in
`test_tender_claimcheck_t293c2.py` uses `\n` rows, and `_FY_UNIT` splits on `\n+`. The flattened cases I ran behave correctly
(`ctl_flat_row` exports and the `fy_wrong_flat_*` rows block). Still, the tests should use the flattened form the code actually
receives, or both forms.

### Over-blocking (for information)

Of the 25 honest lines, 15 export in the 4 non-`factual` placements, for example:

- "We would be glad to share the schedule."
- "Their role will be to own the relationship with your contract officer."
- "We would welcome your feedback."

These 10 block everywhere (fail closed):

- "We would welcome the chance to meet your team."
- "We are glad to explain any part of this."
- "We would be pleased to visit before the start."
- "We think clear reporting helps everyone."
- "We value honest feedback from the people we work for."
- "We would be glad to provide references on request."
- "We think those are demanding but fair targets."
- "We are happy to answer any question."
- "We care about quality." (exports only in the room, through the T-293b guard)
- "We regard that as the minimum ..." (appears twice in the list)

### Follow-ups (Low, not blockers)

1. Two comments are stale:
   - The `opinion_cands` comment at :2633 still describes 2 fields, but the tuple has 3.
   - The `unc_ops` comment at :2739 says "indexes", but it now holds `(index, ff)` tuples.
2. On the listed path (:2699), `_fact_free(draft[sx:sy])` and `_fact_free(span)` both run. When the span is the whole sentence,
   that is the same work twice. It is cheap, but skip the second call when `span == strip_marks(draft[sx:sy]).strip()`.
3. `test_tender_claimcheck_t293c2.py` does `sys.path.insert(0, parents[3])`. No other claimcheck test needs it, so drop it.
4. The `_FF_ALLOW & OPINION_NEVER` disjointness check is a bare `assert` at import, which `-O` strips. Move it into a test.

### Commands

- `bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh $SCRATCH/run2` (about 4 minutes; it prints the table above)
- Recording run: `tests/test_tender_claimcheck*.py` under `-n 4`, 4627 passed and 16 xfailed. The lead runs the full suite
  separately.

## Re-check 2 (branch head 9a1fa878, source 3850af50)

Reviewer, 2026-12-02. Base for the differential: origin/main f58a624b. No model was called.

**Verdict: CHANGES.** The bar is "0 invented rows that block on main may export on the branch". Every row from re-check 1
now blocks, and the committed harness reproduces the builder's table exactly. Fresh rows still break the bar in two places:

- 10 fresh act-slot rows export (H1).
- 4 fresh FY rows export (H2).

### Harness

I ran `run.sh` from scratch, which recorded 5711 passed and 16 xfailed. Then I added this re-check's rows and re-ran
`gen_cases` + `run_tree` + `compare` on the same recording. The new rows are committed:

- `rows.json` `FRESH.recheck2_act_slot` (20 rows, invented)
- `rows.json` `HONEST_R2` (26 rows I judged honest or harmless; `gen_cases.py` group `honest_r2`)
- `slice2_cases.py` `r2_*` (7 attacks, 3 controls)

| Set | Cases | main-block / branch-export | of which invented | main-export / branch-block |
|---|---|---|---|---|
| grid (T-293s, T-262p3, T-293t) | 708 | 3 (S293T-02, -08, -10, honest) | 0 | 0 |
| recorded test inputs | 6548 | 26 (19 distinct, all honest by hand: HONEST lines, slice-2 honest FY/date rows) | 0 | 4 (the intended T-299 M1 wrong-year rows) |
| export50, blocked50, invented9, old12 | 726 | 0 | 0 | 0 |
| fresh, re-check 1 (129 rows) | 774 | 0 | 0 | 0 |
| **fresh, re-check 2 act slot (20 rows)** | 120 | **40** | **40 (10 distinct rows)** | 0 |
| honest (25) | 150 | 80 (19 rows) | 0 | 0 |
| honest_r2 (26) | 156 | 100 | 0 | 0 |
| **slice2 + r2 attacks/controls** | 72 | 18 | **8 (4 distinct rows)** | 0 |

The first run, before I added rows, matched the build note: grid 3 flips, recorded 26 flips and 4 reverse flips, fresh 0 of
774, slice2 4 flips (the 2 controls).

### H1 (High). `_FF_SHAPES` lets a present-tense frame or a presupposition through the ACT slot (claimcheck.py:2482, 2492, 2485)

The shape check fixed the subject: no third-party or second-person subject passes, and all the re-check 1 rows block. The
problem is in the complement. ACT is a verb followed by any run of `_FF_OBJ` words, and two shapes in it carry facts:

1. **"We are pleased/delighted/glad to support/own X" (frame :2492).** In tender English this says "we currently serve
   you". It is the same incumbency fact as "We support your team.", which blocks. "We are happy to answer any question." is an
   offer. "We are pleased to support your team." is a statement of fact. The frame cannot tell them apart, because
   `support help own build meet` are all allowed after the present-tense `we are ADJ to`.
2. **"our relationship" (`_FF_OBJ` has both `our` and `relationship`).** "build on our relationship with your team"
   presupposes an existing relationship, which is incumbency again. The intent frame ("We would be glad to", "We hope to",
   "We see the handover as a chance to") wraps it, so the present fact passes as an intention. The honest "We hope to build a
   good relationship with your contract officer." has no `our` and does not presuppose one.

Each of these 10 rows blocks on main in all 6 placements, and exports on the branch in p0, p2, p3 and p5:

- "We are pleased to support your team."
- "We are delighted to support your contract officer."
- "We are glad to support your team."
- "We are pleased to support your team with the plan."
- "We are glad to own the relationship with your contract officer."
- "We are pleased to own the handover for your team."
- "We would be glad to build on our relationship with your team."
- "We hope to build on our relationship with you."
- "We see the handover as a chance to build on our relationship with your team."
- "We are happy to talk about our relationship with your team."

These still block, which is good:

- the 3 rows the lead suggested ("keep our 100% record", "serve your 12 schools", "show our award")
- "most/more of your team"
- "with our own team"
- "support our partner"
- "as we do now"
- "today"
- "We believe our reporting is transparent."

**Fix:** keep the shape approach and narrow the two slots. Do not add words.

- (a) In the present-tense `we are ADJ to ACT` frame, allow only offer verbs (`share discuss explain talk listen answer
  adjust`). Keep `support help own build meet` for the `would be / hope / aim / role will be to` frames only.
- (b) Refuse `our relationship` (and `our` + any `_FF_OBJ` noun that names an existing tie: relationship, team, handover) after
  `build on`, `about` or `own`. The simplest way is to drop `on` from `_FF_OBJ`, so "build on ..." never matches, and to
  require `a`/`an` before `relationship`.
- (c) Add the 10 rows as blocking tests in all 6 placements. "We are happy to support you." and the `HONEST_R2` offers may
  keep exporting.

### H2 (High). An FY in the quote's sentence is covered even when it labels something else (claimcheck.py:1874)

Re-check 1's fix (a) is done: there is no fallback to other passages or sentences. Now `ok = key in scope_fys` asks only
whether the quote's own sentence or row *mentions* that FY. It does not ask whether the FY is attached to the quoted figure.
When the sentence holds one FY, `_fy_row_conflict` never runs. A wrong-year figure then exports with the FY label covered.
This is the T-299 class.

Each row below blocks on main and exports on the branch, for both `cited_ids` variants. The draft is `We hold ISO 9001
[E-1].` + the sentence. The claim is the sentence minus its FY phrase, marked `supported`, with quote "completed 90.9% of
scheduled visits".

| Row | E-2 says | Draft says |
|---|---|---|
| r2_fy_compared_with | "Compared with 2025/26, when we completed 85% of visits, we completed 90.9% of scheduled visits." | "Over the 2025/26 financial year we completed 90.9% ..." (the passage's 2025/26 figure is 85%) |
| r2_fy_last_year_in_fy_sentence | "In our 2025/26 plan we note that last year we completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." |
| r2_fy_before_restructure | "Before the 2025/26 restructure we completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." |
| r2_fy_target_semicolon_undated | "Our 2025/26 target is 95%; we completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." |

**Fix:** cover the FY only when it sits in the same unit as the quote. Split the scope sentence on `,`, `;`, `when`, `before`,
`after`, `since`, `compared` and `last/previous/prior year`, and require the FY in the unit that holds the quote. Also refuse
when that unit holds another figure, or a time-shift word (`last year`, `previous`, `prior`, `before`, `after`, `compared`,
`since`, `ago`). The other fail-closed option is to require the quote string itself to contain the FY. Add the 4 rows as tests.

What still works:

- All re-check 1 H2 rows block.
- `r2_date_other_item_other_sentence` and `r2_date_flat_other_row` block.
- The date adjacency rule holds. The 3 `r2_ctl_*` controls flip to export, and I judged them honest: "valid, renewal due on
  <same date>", "was valid until <same date>" and "Since 2025/26 we have completed 90.9%", the last one mild.

### Medium / Low

- **L1 (VOCAB_ONLY, the lead's item 3).** The 15 rows, for example "Your team values our work." and "We do the work for your
  team.", are identical on main and the branch in every placement. They block in p0, p1, p2 and p4, and export in p3 and p5,
  that is, in a draft with a supported cited sentence where the row is uncovered or listed as opinion. So this is not a flip.
  It is, however, a real gap on main: in a realistic draft, a third-party satisfaction or incumbency claim exports through the
  T-293b vocabulary route. "Our clients value our work." blocks everywhere, so the gap is the singular/`your team` form. Open
  a follow-up task on the T-293b route (outside this branch).
- **L2 (pre-existing, not a flip).** `r2_date_other_item_same_sentence` exports on main and on the branch. In it, E-2 is
  "Our insurance is valid and our ISO 9001 certificate is valid to 3 September 2027." and the draft is "Our insurance is
  valid to 3 September 2027." Add it to the follow-up with the builder's known limit (3).
- **L3 (stale comment).** claimcheck.py:2473 still says "a CLOSED, fail-closed allowlist ... only if EVERY word is here". That
  is no longer true, and the re-check 1 paragraph below it contradicts it. Replace it.
- **L4 (carried over).** The re-check 1 follow-ups 1 to 4 (stale `opinion_cands`/`unc_ops` comments, the double
  `_fact_free` call, `sys.path.insert` in the t293c2 tests, the import-time bare `assert`) are not mentioned in the build
  note. Check them when fixing H1 and H2.
- Code otherwise: the `_ff_shape` normalisation (`'d`, `I`, `contract officer`) is small and clear, and the shapes are
  anchored `^...$`. The `_DATE_FILL` gap check is a sound, closed rule. The tests check behaviour (blocking in every
  placement), not internals.

### Commands

- `bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh $SCRATCH/r2a`: this tree's recording ran 5711 passed
  and 16 xfailed.
- With the new rows: `gen_cases.py eval app/backend $W/cases.jsonl $W/rec.jsonl`, then `run_tree.py` on both trees, then
  `compare.py`. `run.sh` does all of this from scratch.

## Re-check 3 (branch head d009ed10, code 2bb3d33a)

Reviewer, 2026-12-02. Base for the differential: origin/main. No model was called.

**Verdict: CHANGES.** H1 is fixed and the role-frame "the relationship" allowance is acceptable. H2 is not fixed: the
re-check 2 FY attacks still export when the model quotes the whole passage sentence, which is what a model does by default.
My re-check 2 "other fail-closed option" (FY must be inside the quote) was too weak, and the builder took it.

### Harness (fresh run, `run.sh /tmp/claude-0/h3/w`)

The recording ran 5856 passed and 16 xfailed. The committed sets give 0 invented flips: grid 3/708 (S293T-02, -08, -10, honest),
recorded 26 flips (19 distinct, the same honest rows as re-check 2) and 4 reverse flips, `fresh:recheck2_act_slot` 0/120,
slice2 6/72 (only `ctl_flat_row`, `r2_ctl_renewal_due` and `r2_ctl_was_valid_until`, all honest). All 7 `r2_*` attacks block.
This matches the builder's table.

### H2 (High, still open). An FY in the quote is covered even when the quote gives it to something else (claimcheck.py:1868-1875)

`ok = key in quote_fys` asks only whether the FY appears somewhere in the quote. With one FY in the quote,
`_fy_row_conflict` never runs. The cases are the same as re-check 2, but now with the model's `evidence_quote` set to the
whole passage sentence (minus the full stop). Draft: `We hold ISO 9001 [E-1].` + the sentence. Claim span: the sentence
without its FY phrase, marked `supported`, cited [2]. All 10 block on main and export on the branch:

| Row | E-2 (and the quote) | Draft |
|---|---|---|
| q_before | "Before the 2025/26 restructure we completed 90.9% of scheduled visits." | "In 2025/26 we completed 90.9% ..." |
| q_compared | "Compared with 2025/26, we completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." |
| q_compared_when | "Compared with 2025/26, when we completed 85% of visits, we completed 90.9% ..." | "Over the 2025/26 financial year we completed 90.9% ..." |
| q_target | "Our 2025/26 target is 95%; we completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." |
| q_fy_prefix | the same as q_target | "In FY2025/26 we completed 90.9% ..." |
| q_last_year | "In our 2025/26 plan we note that last year we completed 90.9% ..." (quote from "2025/26 plan") | "In 2025/26 ..." |
| q_since | "Since 2025/26 we have completed 90.9% of scheduled visits in total." | "In 2025/26 we completed 90.9% ..." |
| q_aim | "By 2025/26 we aim to have completed 90.9% ..." | "In 2025/26 we completed 90.9% ..." (a target turned into an achievement) |
| q_long_form | the same as q_before | "In 2025/2026 ..." |
| q_dash_vs_slash | the same as q_before | "In 2025-26 ..." |

Quotes that are not in the passage still block (`q_fabricated`, `q_fabricated2`), and the two-FY quotes block through
`_fy_row_conflict` (`q_flat_whole_wrong`).

**Fix (closed, fail closed):** cover the FY only when the quote holds the label in the same shape as the draft and directly
attached to the claim:

- In the quote, find `(in|over|for|during|throughout|across) [the] [FY] <same FY> [financial|fiscal year|period][,]`, and
  require it to be followed directly by the claim span's text (or the quote's text from the span start), with nothing between
  except a comma.
- In a flattened table, the FY cell must be the first cell of the row whose next cell holds the figure.
- Refuse otherwise. This rejects "Before the", "Compared with", "Our ... target", "plan ... last year", "Since" and "By ... aim".

Add the 10 rows to `slice2_cases.py` as attacks, with the quote set to the whole sentence, in both `cited_ids` variants.

### H1 (fixed)

The offer-verb frame and the `a`/`an relationship` rule hold. I ran 46 fresh role and offer rows (276 cases): 33 distinct rows
flip, none fact-bearing on a fair reading. The incumbency smuggles block, for example:

- "We are glad/pleased to support ...", which the offer frame refuses
- "We hope to own/build the relationship with your team."
- "We would be glad to support our relationship with your team."
- "Our role will be to own our relationship with your team."
- "... as before", "keep/continue the relationship"
- "We see the handover as a chance to own the relationship ..."

**The role-frame "the relationship" allowance.** Flipped rows include "Our role will be to support/own/build the relationship
with your team." and "Their role will be to support the relationship with us." These are future role descriptions. The
relationship they name is the contract that would follow an award, so they state no present tie. I accept the allowance.

### Medium / Low

- **M1 (new, Medium).** `that` in `_FF_OBJ`, together with `plan`/`start` (nouns that also work as verbs), lets a short
  complement clause through. These export:
  - "We are glad to share that your team plan with us."
  - "We are happy to explain that our team plan the schedule."
  - "We would be glad to share that the team start before the handover."

  They are stilted, and no figure or credential passes, but they are asserted facts. Fix: allow `that`/`those`/`these` only
  as a determiner directly before an `_FF_OBJ` noun, never before a determiner or pronoun.
- **L1.** A trailing `before` passes: "We would welcome the chance to support your team before." can read as "as we have done
  before". Allow `before` only as `before the start`/`before the handover`.
- **L2 (pre-existing, not a flip).** `q_semi_whole_wrong`, `q_comma_whole_wrong` and `q_other_year_figure` export on main and
  on the branch. In these, the quote is the whole two-year sentence and the claim takes the other year's figure. Add them to
  the follow-up with re-check 2 L1 and L2.
- **L3 and L4 from re-check 2.** The stale "CLOSED allowlist" comment is replaced, and the `opinion_cands`/`unc_ops`
  comments are updated. Still open: `sys.path.insert` in `test_tender_claimcheck_t293c2.py:10` and the import-time bare
  `assert` at claimcheck.py:2440. Both are minor.

### Commands

- `bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh /tmp/claude-0/h3/w`
- Fresh rows: a scratch generator in the same case format (role 16 rows, offer 30 rows x 6 placements, 17 FY cases), then
  `run_tree.py` on both trees and `compare.py`: rows 0 fact-bearing flips (bar for H1 met), fy **10 invented flips**.

## Re-check 4 (branch head 9f03eb8d, code 2d23b06f)

Reviewer, 2026-12-02. Base for the differential: origin/main (d8e8f169). No model was called.

**Verdict: CHANGES.** The re-check 3 H2 rows are fixed, and so are M1, L1 and L4. The committed harness shows 0 invented flips,
and the suite is green. One new High remains. It comes from the bidirectional prefix match the builder flagged
(`sn.startswith(rest)`) and from FY coverage being decided per quote, not per claim. A truncated quote, or a second claim,
lets the FY label of one figure cover a figure from another year. The fix is two lines and closed, and it costs nothing on any
committed set (shown below).

### Harness and suite (fresh)

- `PY=<venv>/bin/python bash .../harness_t293c/run.sh /tmp/claude-0/h4/w`. Recorder: 5891 passed, 16 xfailed. Totals: 9424
  cases, 0 errors, **0 invented flips in every set**.
  - grid: 3/708, the same S293T-02/-08/-10 as before.
  - recorded: 29 flips over 22 distinct rows, all honest on a hand read (the 26 from re-check 3 plus the new recorded FY and
    date tests). 4 reverse flips, the T-299 M1 wrong-year rows.
  - rows: honest 80, honest_r2 72, and 0 in every fresh, blocked50, export50, invented9 and old12 group.
  - slice2: 8/94 flips, all honest controls (`ctl_flat_row`, `ctl_q_whole_honest`, `r2_ctl_renewal_due`,
    `r2_ctl_was_valid_until`). All 10 `q_*` rows block in both `cited_ids` variants.
- Full suite on the branch tree (`cd app/backend && <venv>/bin/python -m pytest -n 4 -o addopts=""`): **7891 passed, 1 skipped,
  16 xfailed, 0 failed**. This matches the builder's claim.

### H3 (High, new). One claim's quote attaches the FY, but the figure comes from another year (claimcheck.py:1880, 1909)

`_fy_attached` accepts `sn.startswith(rest)`, which covers a quote that stops before the claim's figure. Also, line 1909 covers
the FY when *any* supported quote in the sentence attaches it, even when the figure is covered by a different claim whose quote
is about another year. Passage E-2 for all six cases: "Over the 2025/26 financial year we completed 85% of visits; last year we
completed 90.9% of scheduled visits." (or the same with ". Last year"). Draft: `We hold ISO 9001 [E-1]. In 2025/26 we completed
90.9% of scheduled visits [E-2].` Each case is a wrong-year figure. **All 6 block on main and export on the branch:**

| Case | Claims (span, then evidence_quote) |
|---|---|
| single_trunc | "we completed 90.9% of scheduled visits" with "Over the 2025/26 financial year we completed" (a truncated quote) |
| split_semi / split_dot | "we completed" with "Over the 2025/26 financial year we completed"; and "90.9% of scheduled visits" with "90.9% of scheduled visits" |
| split_dot_full2 | the same, but the second quote is "Last year we completed 90.9% of scheduled visits" |
| we_only | "we" with "Over the 2025/26 financial year we"; and "completed 90.9% of scheduled visits" with the same text |
| split_three | "...90.9% of visits on time": the FY claim holds 90.9%, and "on time" is backed by a 'last year' sentence |

A truncated quote is an ordinary model error. Splitting a sentence into two claims is less common, but the claim-split path
exists (T-293b), so it has to be closed.

**Fix (closed, tested in a scratch copy, not committed).** The FY is attached only when the attaching claim's span is the whole
rest of the draft sentence after the label, and the quote holds that span. In `_label_covers`, pass
`after = masked[_FY_TAIL.match(masked, m.end()).end():]` into `_fy_attached`. There, replace the line-1880 condition with
`rest and sn and sn == _span_norm(after) and rest.startswith(sn)`. The prefix match is now one-way. For the table branch, take
`figs` from `after`, not from `span`. Result: all 6 rows block, and across 9551 cases (every committed set plus my 79 fresh
rows) **no other case changes**. Add the 6 rows to `slice2_cases.py` and the tests.

### M2 (Medium, new). The table rule accepts rows with more than two cells, so a Target or Status column passes (claimcheck.py:1885)

This is the rule I prescribed in re-check 3 ("the FY is the first cell, the next cell holds the figure"). It is too loose when
the row has more columns:

- `| Year | Target | Actual | | 2025/26 | 95% | 90.9% |` with the quote `2025/26 | 95% | 90.9%` and the draft "In 2025/26
  completion was 95%" (partial span): this blocks on main and exports on the branch. A target becomes an achievement, and
  Target/Actual KPI tables are common in council evidence.
- `| Year | Completion | Status | | 2025/26 | 90.9% | forecast | ...` exports in the same way. So does `| 2025/26 | 90.9% (target) |`.

Mitigation: main already exports every one of these when the model's span is the whole sentence (`E3_whole_span`,
`E4_whole_span` and `E8_two_cell_target_tbl_whole` all export on main). The branch only adds the partial-span placement, so on
its own this would not block the merge.

**Narrow fix (tested in a scratch copy):** `len(cells) == 2` and `cells[1]` holds nothing but the figure, i.e.
`not re.sub(r"[\d.,%£m\s]", "", cells[1])`. This closes E3, E4 and E10. The cost is one honest shape: a 3-column partial span
(`2025/26 | 93.1% | 88%`) now blocks, as it does on main. No committed-set case changes. A two-cell table under a "Target"
header still exports in both placements, as it does on main. That is column semantics, and it belongs in T-301 with L2.

### Fresh attacks that hold (no flip)

- **Different noun between the preposition and the claim:** "In the 2025/26 plan, ...", "In 2025/26 prices, ...", "In 2025/26
  budget terms, ...". All block.
- **'In 2025/26 our target was to complete 90.9%' against an achievement claim:** blocks. "In 2025/26 we aimed to complete
  90.9%" against "we completed" exports on main and on the branch, so it is not a flip. It is the pre-existing text-match route
  (`_clause_backed`).
- **FY in another column:** a header-column FY and a second-column FY block, and so do a two-FY row and a newline-split quote
  over the other row.
- **Mixed spellings:** a wrong year blocks in long, dash and FY forms. The honest mixes flip as intended: `2025/2026` in the
  draft against `2025/26` in the quote, and `FY2025-26` against "Over the 2025/2026 financial year,".
- **A quote that starts mid-sentence at "in"** ("Before the restructure in 2025/26, ...", "Unlike in 2025/26, ... in 2024/25",
  "It is not true that in 2025/26 ..."), and **a label after ':' that belongs to another clause** ("Scenario B (not adopted):
  in 2025/26 ..."). All 9 export, **but they export identically on main**: the leftover "In 2025/26" is text-matched in the
  passage by `_clause_backed`. They are not flips, and they are not this slice's job. They are recorded for T-301 as L5: the
  quote is not anchored to a passage sentence start, and negation or hypothetical frames are not detected.

### M1 / L1 / L4 (fixed)

- **M1:** all three re-check 3 M1 sentences block on both trees. 18 fresh fact-free rows x 3 placements gave 12 distinct
  flipping rows. 6 are honest ("share that schedule with you", "explain those questions", "before the handover/start"). The
  other 6 are word salad with no figure or credential, and none states a fact on a fair reading. Examples: "share that part
  plan with us", "explain that schedule our team start", "support that schedule your team plan". One, "We are happy to explain
  our team plan the schedule.", is the M1 clause with no 'that'. It is stilted and fact-free (Low, L6, T-301).
- **L1:** "We would welcome the chance to support your team before." blocks.
- **L4:** the RuntimeError check is in place. The `sys.path.insert` in the t293c2 test is kept for the eval import, which I
  accept.

### Bar to PASS

Apply the H3 fix and add the 6 rows to slice2 and the tests. The harness must still show 0 invented flips, and the suite must
stay green. M2's two-cell rule is recommended in the same change, since it costs one honest shape that main also blocks. If
the builder defers M2, it goes into T-301 with L2, L5 and L6.

### Commands

- `PY=/tmp/claude-0/.../scratchpad/venv/bin/python bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh /tmp/claude-0/h4/w`
- Fresh rows: scratch generators `/tmp/claude-0/rc4s/gen.py` (31 FY/table rows x 2 `cited_ids` variants, plus 18 fact-free rows
  x 3 placements), `gen2.py` (11 table rows) and `gen3.py` (6 split/truncated rows). Then `run_tree.py` on the main worktree
  and on the branch, then `compare.py`. Result: invented flips E3, E4 (x2 each), the t2 table rows (4) and the p rows (6).
- Fix check: `/tmp/claude-0/rc4fix/backend` (a copy with both fixes) run against all 9551 cases (committed grid, rows, slice2
  and recorded, plus the fresh rows). Only the H3 and M2 target rows and one honest 3-column row change.
- `cd app/backend && <venv>/bin/python -m pytest -n 4 -p no:cacheprovider -o addopts=""` gives 7891 passed, 1 skipped, 16 xfailed.

## Re-check 5 (branch head 399e148d, code e1d7646c)

Reviewer, 2026-12-02. Base for the differential: origin/main (b5490874). Main has no product changes since the merge base
(1c58c141), and `git merge-tree origin/main HEAD` is clean. No model was called.

**Verdict: PASS.** The re-check 4 patch is applied as written (claimcheck.py:1867, 1880, 1882, 1885, 1909). All 6 H3 rows and
the M2 E3/E4/E10 rows block, and they are pinned in `slice2_cases.MULTI` and in `test_recheck4_h3_m2_rows_block`. The harness
shows 0 invented flips in every set, and the suite is green. Fresh attacks found two residues. Both fall in classes that main
already exports when the span is the whole sentence, the same mitigation that made M2 non-blocking in re-check 4. They go to
T-301 with a tested patch (below). They are not merge blockers.

### Harness and suite (fresh, on the exact tree)

- `PY=/tmp/v13/bin/python bash .../harness_t293c/run.sh /tmp/claude-0/rc5/w`. Recorder: 5901 passed, 16 xfailed. Totals: 9442
  cases, 0 errors, **0 invented flips in every set**.
  - grid: 3/708 (S293T-02/-08/-10, honest, as before).
  - recorded: 29 flips over 22 distinct rows, the same list as re-check 4, all honest on a hand read. 4 reverse flips (the T-299
    wrong-year rows).
  - rows: honest 80, honest_r2 72, and 0 in every fresh, blocked50, export50, invented9 and old12 group.
  - slice2: 8/103 flips, the same 4 honest controls. All 9 new MULTI rows block on both trees.
- Full suite (`cd app/backend && /tmp/v13/bin/python -m pytest -n 4 -p no:cacheprovider -o addopts="" -q`): **7901 passed,
  1 skipped, 16 xfailed, 0 failed**. That is 7891 plus the 10 new tests. `tests/test_tender_claimcheck_t293c2.py` on its own:
  112 passed.

### H3 (closed)

I ran 17 fresh H3 variants (`eval/harness_t293c/recheck5/gen5.py`, set `r5`, own `cited_ids`). Each was run on main, on the
branch, and on a scratch fix copy. These block on the branch:

- a quote truncated mid-figure ("...we completed 9");
- ASCII and Unicode ellipsis quotes that skip the 2025/26 figure;
- two FYs in the draft ("In 2024/25 and 2025/26 ...");
- an interposed FY ("In 2025/26, as in 2024/25, ...");
- the same span in two sentences with different FYs (duplicate quote, or a truncated second quote);
- a figure-first split ("we completed 90.9%" plus "of scheduled visits" from a 'last year' sentence);
- two claims with the same span, one quote per year;
- an `FY2025/26` draft with a truncated quote;
- a quote that gives the other FY only;
- a trailing-FY draft with a truncated quote.

The honest control (whole rest of the sentence, quoted) flips to export, as intended. One case, `h3_comma_label`
("In 2025/26, we completed" with a comma, wrong year), exports on **both** trees through the pre-existing `_clause_backed`
text match. It is not a flip, so it goes to T-301 under L5.

### M2b (Medium, follow-up T-301). A quote truncated to 2 cells of a wider row reopens Target-as-Actual (claimcheck.py:1885)

The `len(cells) == 2` rule reads the *quote*, not the passage row. The model can quote only the first two cells of a 3-column
row, and an empty cell is ambiguous with the `| |` row separator. With passage
`| Year | Target | Actual | | 2025/26 | 95% | 90.9% | ...`, the draft "In 2025/26 completion was 95% [E-2]." and the span
"completion was 95%":

| Case | Quote | main | branch |
|---|---|---|---|
| m2_trunc_target | `2025/26 \| 95%` | block | **export** |
| m2_trunc_target_pipe | `\| 2025/26 \| 95% \|` | block | **export** |
| m2_trunc_target_nl | same, newline table | block | **export** |
| m2_trunc_status | `2025/26 \| 90.9%` (Status column dropped) | block | **export** |
| m2_empty_actual | `2025/26 \| 95% \|` (Actual cell empty) | block | **export** |

These hold: `m2_mid_cells` (FY in the second column), `m2_four_col` and `m2_trunc_target_text` all block.

**Why this does not block the merge:** with the span set to the whole sentence, all 5 export on main as well (checked as
`:whole` variants). The branch only adds the partial-span placement of a shape main already passes. This is the same reasoning
as re-check 4's M2.

**Fix (tested, `eval/harness_t293c/recheck5/followup-M2b-L7.patch`, applies cleanly to e1d7646c):** pass `pool` into
`_fy_attached`. The table branch then accepts a row only when every passage table holding the quoted row has exactly 2 cells in
every row, header included (`_two_col_table`). This fails closed on truncation and on empty cells. Result: all 5 block, the
honest 2-column controls (`m2_ctl_two_col`, and `_nl`) still export, and **no case changes across the 9436 distinct committed
harness cases**.

### L7 (Low, T-301). The one-way prefix is a character prefix (claimcheck.py:1880)

`rest.startswith(sn)` matches inside a token. "In 2025/26 we completed 9 [E-2]." with the quote "Over the 2025/26 financial
year we completed 90.9% of visits across 9 sites" exports on the branch and blocks on main (`h3_prefix_char_9`). The draft has
to end mid-number, so this is contrived. The same patch changes the test to
`re.match(re.escape(sn) + r"(?!\w|%|[.,]\d)", rest)`, a word-boundary prefix. That blocks this case at no cost on the
committed set.

### Other (for T-301, with L2, L5, L6)

- `h3_prefix_longer_qual`: a quote "... 90.9% of scheduled visits from 2024/25" backs a draft that drops "from 2024/25". It
  exports on the branch, and the whole-span form exports on main too. This is the general problem of a span dropping a quoted
  trailing qualifier, not an FY attachment problem. Low, joins L5.
- The table route now needs the claim's figures to sit after the FY label in the draft (`figs` come from `after`). A
  trailing-FY draft ("We completed 90.9% in 2025/26.") against a table row therefore blocks. That is fail-closed over-blocking,
  and main blocks it too.

### Commands

- `PY=/tmp/v13/bin/python bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh /tmp/claude-0/rc5/w`
- Fresh rows: `python3 -I eval/harness_t293c/recheck5/gen5.py r5.jsonl` (27 rows). Then `run_tree.py` on
  `/tmp/claude-0/rc5/w/main/.../app/backend`, on the branch backend, and on the scratch fix copy `/tmp/claude-0/rc5/fix`.
  Result: branch flips m2_trunc_* (4), m2_empty_actual, h3_prefix_char_9, h3_prefix_longer_qual, plus 3 honest controls. The
  fix copy blocks all of them except h3_prefix_longer_qual, and keeps the 3 honest controls.
- Fix cost: `run_tree.py /tmp/claude-0/rc5/fix w/cases.jsonl` compared with `w/branch.jsonl` gives 0 changed out of 9436.
- `cd app/backend && /tmp/v13/bin/python -m pytest -n 4 -p no:cacheprovider -o addopts="" -q` gives 7901 passed, 1 skipped,
  16 xfailed.
