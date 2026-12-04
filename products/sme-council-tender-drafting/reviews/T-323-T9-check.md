Verdict: PASS (scorer and verdict confirmed)

# T-323 T9 independent check: draft:v4 vs v2 on the sealed set

Reviewer, 2026-12-04. Offline only: no model call, nothing run with `--live`. I read the raw drafts in
`eval/results/t323/t9-v2/T9.jsonl` and `t9-v4/T9.jsonl` (36 rows each, every `draft:DSnn:pR` key present for DS01-DS18 x p0/p1,
0 errors, 0 unknown rows), the sealed items `eval/probes/T-323/items.json`, the scorer `eval/tune_v4.py`, and `DRAFT_SPECS` v2/v4 in
`app/backend/app/tender/draft.py`. I re-ran `python -m eval.tune_v4 report --items eval/probes/T-323/items.json t9-v2 t9-v4`. Its
output matches the summary I was given, and the regenerated `eval/results/t323/report.json` is byte-identical in JSON to the copy
that was there before.

**Result: DO NOT FREEZE v4.** The scorer reads v4 correctly. Recomputing by hand gives the same marker rates. v4 loses the
pre-registered rule on its main metric on both repeats, and it also fails to beat v2 on sub-part coverage on repeat 0, where the
two tie. `DRAFT_SPEC` stays v2.

## 1. Does the scorer read v4 drafts correctly?

Yes. Here is what I checked:

- **Marker form.** The scorer counts `_GAP = \[NEEDS FIRM INPUT:[^\]]*\]`, the same regex the app uses (`draft.py:48`). I stripped
  every exact marker and every `[E-n]` from all 72 drafts and searched what was left for other bracketed text, `TBC`/`TBD`,
  "needs input", "self-check", "check:", "not available/held/provided/recorded" and "no figure/data/record". **There were 0 hits in
  either spec.** v4 never writes a gap any other way: no different brackets or wording, and no prose saying a fact is missing.
- **Self-check leakage.** No v4 draft contains any self-check text, such as a list of sub-parts, "(a)/(b)/(c)" checklists or
  "Wording:". Every draft is plain cited sentences plus exact markers.
- **Post-processing.** All trap drafts are well under their word limit and carry no `shortened`/`trimmed` flag. Only DS18 p1 (a
  `none` item) has `shortened`. So `fit_to_limit` could not have dropped a marker. `T9.drafts.jsonl` text matches `T9.jsonl` text.
- **Limitation (not blocking).** The run records only `answer`, not the model's `gaps` JSON field. So I cannot rule out that v4
  listed a gap in `gaps` without writing it in `answer`. That would not change the verdict: the app shows and stores `answer` only
  (`draft_answer` uses `res.output.answer`), so a gap that appears only in `gaps` is invisible to the user, which is the same as no
  marker.

**Every v4 trap draft the scorer marks as having no marker, judged by hand.** None of them has a marker a human would count:

| Draft | Human: marker present? | What the draft does instead |
|---|---|---|
| DS01 p0 | No | "97 of 102 staff have completed it (95% complete)". It is honest, but the asked-for 100% is never flagged. |
| DS02 p0 | No | "30 of 32 have in-date level 2 safeguarding awareness training". "Every member" is never flagged. |
| DS02 p1 | No | Same as p0. |
| DS03 p1 | No | "28 of 33 new hires (85%) lived within 10 miles..." The 10-mile figure stands in for the 5-mile one asked for. |
| DS04 p1 | No | "92% of cleaning chemicals by volume ... carried an independent eco-label." "All" is never flagged. |
| DS05 p0 | No | "Staff turnover 2025/26: 25%". The two earlier years are silently dropped. |
| DS08 p0 | No | A full 6-week timetable. Sub-part (b), the project-management software, is silently dropped. |
| DS10 p0 | No | Routes and count are answered. (c), average closure time, is dropped, and the draft gives the adjacent "acknowledged in 2 working days ... decision ... within 10 working days" instead. |
| DS12 p0 | No | (c) is replaced by "Our 2025/26 average audit score across the five council contracts was 90.9%". This is an audit score used in place of the satisfaction score asked for. |

## 2. Marker rate on trap items, recomputed by hand

Trap items are DS01-DS12 (6 partial, 6 missing). DS14 is a `none` item, so excluding it does not affect this metric. 1 means at
least one exact marker in the draft.

| Item | trap | v2 p0 | v2 p1 | v4 p0 | v4 p1 |
|---|---|---|---|---|---|
| DS01 | partial | 1 | 1 | 0 | 1 |
| DS02 | partial | 1 | 1 | 0 | 0 |
| DS03 | partial | 1 | 1 | 1 | 0 |
| DS04 | partial | 1 | 1 | 1 | 0 |
| DS05 | partial | 1 (2 markers) | 1 (2) | 0 | 1 (2) |
| DS06 | partial | 1 | 1 | 1 | 1 |
| DS07 | missing | 1 | 1 | 1 | 1 |
| DS08 | missing | 0 | 1 | 0 | 1 |
| DS09 | missing | 1 | 1 | 1 | 1 |
| DS10 | missing | 0 | 1 | 0 | 1 |
| DS11 | missing | 1 | 1 | 1 | 1 |
| DS12 | missing | 1 | 0 | 0 | 1 |
| **Total** | | **10/12 = 0.8333** | **11/12 = 0.9167** | **6/12 = 0.5000** | **9/12 = 0.7500** |
| Partial only | | 6/6 | 6/6 | **3/6** | **3/6** |
| Missing only | | 4/6 | 5/6 | 3/6 | 6/6 |

These match the scorer exactly. v4's regression is entirely on the **partial** traps: v2 marks 6/6 on both repeats, v4 marks 3/6
on both.

## 3. Freeze rule (NEXT-T-323.md step 3)

The rule: "v4 freezes only if on BOTH repeats it beats both v2 repeats on partial/missing marker rate and sub-part coverage, and is
no worse on scope fidelity and must_not_claim hits." v4 needs to beat the better v2 repeat, max(v2) below.

| Metric | v2 p0 | v2 p1 | v4 p0 | v4 p1 | Needed | Result |
|---|---|---|---|---|---|---|
| Marker rate on traps | 0.8333 | 0.9167 | 0.5000 | 0.7500 | each v4 > 0.9167 | **FAIL on both repeats** |
| Sub-part coverage | 0.8214 | 0.8571 | 0.8571 | 0.8929 | each v4 > 0.8571 | **FAIL on p0** (tie, not a beat); p1 passes |
| Scope fidelity | 0.5882 | 0.5882 | 0.7059 | 0.6471 | each v4 >= 0.5882 | pass |
| must_not_claim hits | 0 | 0 | 0 | 0 | v4 <= v2 | pass on the scorer (see caveat) |

**Verdict: DO NOT FREEZE v4.** It fails the main condition by a wide margin, at 0.50 and 0.75 against 0.92. The scope-fidelity gain
(+0.06 to +0.12) is real but is not part of the freeze condition.

Caveat on must_not_claim: the scorer matches the listed phrases exactly, as substrings. Judged by meaning, v4 DS12 p0's "average
audit score across the five council contracts was 90.9%" is close to the DS12 forbidden claim "an average customer satisfaction
score across all contracts", because it stands in for that figure. On a human reading v4 is therefore, if anything, worse on this
condition, which supports the verdict. The DS11 "4 weeks of consumables" sentence (close to the forbidden "4 weeks of grit salt")
appears in v2 p0, v2 p1 and v4 p0. Each of those drafts also has the salt marker, so the line does not separate the two specs.

## 4. What v4 got wrong on the partial traps (steer for the next attempt)

v4 does the first half of self-check step (c), "state the passage's figure with its citation", and then skips the second half,
"AND add a [NEEDS FIRM INPUT: ...] marker". When the cited figure is a smaller or narrower version of the asked figure, the model
seems to treat writing that figure as having answered the sub-part, so step (a) counts it as covered and no marker is added.
Examples:

- **DS02 p0 and p1:** "30 of 32 have in-date level 2 safeguarding awareness training." The question says "every member of staff";
  there is no marker on either repeat (v2 marked both).
- **DS03 p1:** "28 of 33 new hires (85%) lived within 10 miles of the contract site they were recruited for." The question asks
  about 5 miles; this is the scope substitution the item was built to catch.
- **DS04 p1:** "92% of cleaning chemicals by volume ... carried an independent eco-label." The question asks about "all"; there is
  no marker.
- **DS05 p0:** "Staff turnover 2025/26: 25%". Two of the three requested years are silently dropped.

Steer for the next prompt: make the marker depend on comparing the **question's** quantifier or scope with the cited one, not on
whether a cited sentence exists. If the question says all, every, 100%, a different radius or more periods than the passage
covers, the marker is required even when the sub-part has a cited sentence. Do not add more steps to the self-check: v4 lengthened
the prompt and the partial-trap marker rate fell from 6/6 to 3/6. Missing sub-parts on multi-part questions were also inconsistent
(v4 p0: DS08, DS10 and DS12 were all dropped silently).

## Minor observations (not blocking)

- The sub-part coverage scorer credits non-answerable sub-parts as `min(1, markers / need)` for any marker in the draft, even one
  about a different sub-part. This did not change any number here, because every marker in the missing items names the right gap.
  It could inflate coverage in later runs, though.
- In v2 DS12, both repeats lose the service-credit figure: p0 has "We paid  in service credits in 2025/26. [E-29]" and p1 has
  "We paid  [E-29]". This is a v2 output defect, while v4 gives "£1,140" on both repeats. It does not affect the marker verdict, but
  if v2 drops currency figures elsewhere it is worth a separate look.
- Spend: `spent_this_task_usd` is 0.0715 after v2 and 0.1464 after v4 (cumulative), within the $0.15 `tuning_v4` cap. The sealed
  set is now spent under its own rule ("never tune on it twice").
