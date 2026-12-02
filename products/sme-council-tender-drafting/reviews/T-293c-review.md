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
