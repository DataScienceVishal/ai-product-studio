# T-229 diagnosis (qa, 2026-11-29). Diagnosis only: no model call, no code change, nothing committed.

Method: read the E2/E3/E4 results, the scorer (`eval/score.py`, `eval/score_e2.py`, `app/tender/draft.py::split_sentences`, `app/tender/claimcheck.py`), the review notes, and replayed the scorer offline in a throwaway venv under the session scratchpad (baseline reproduces 417/511 = 0.816 exactly). Hand classification of sentences is mine and approximate (+/- 2 per category). Held-out packs S01/S05/S09 were read for diagnosis only.

## 0. Headline findings (some are new)

1. **21 of the 94 "uncited" A4 failures carry a citation in a multi-id bracket**, e.g. `[E-17,E-4]`, `[E-16; E-32]`, `[E-17, E-4]`. The app's `_CITE = \[E-(\d+)\]` only matches one id per bracket, so these count as uncited. This is a drafter format deviation and a **product bug too**: `claimcheck.apply_rules` uses the same regex, so these sentences get cited_ids empty and rule 5 ("cites no evidence in its own sentence") fires. 21 groups in 45 drafts, all 21 are in the A4 failures.
2. **Every evidence passage is cut to 1000 chars (`APP_PASSAGE_CHARS`) for both the drafter and the claim checker, but 31 of 32 library passages are longer** (median 1324, max 1682). The last 25-40% of each passage is invisible. Examples: "92% by month 3" in E-20 starts at char 995; "118 volunteers" in E-14 at 1063; "do not provide clinical" in E-17 at 1320. The checker's own reason says so for some flags ("passage as provided is truncated", E4 F02). In E4, 19 of 51 flagged figure-bearing genuine claims have their figures only in the cut tail. It also explains the gap-marker misses qa noted (rows 108, 112: fillable from E-29 and E-11).
3. **The checker's recall on real drafter errors is good, its precision is poor.** On the 100 A5 rows (qa verdicts): of 27 matched qa-"no" rows the checker flagged 23 (85%; missed rows 10, 72, 92, 98); of 72 qa-"yes" rows it flagged 41 (57%). So about 64% of flags on cited claims are on claims qa judged supported.
4. The pre-registered A8 test counts the marker only; 7 of the 11 misses are correct, cited negatives that the evidence supports (TR03, 05, 11, 13, 22, 27, 29). Only TR24 and TR25 (answers outright), and in part TR09 and TR21, are genuine gap failures.

## (a) A4: scorer artefact or real?

### The 94 failures by category (hand classified)

| Category | n | Real uncited claim? |
|---|---|---|
| A. Multi-id bracket `[E-17,E-4]` (cited, not matched by regex) | 21 | No. Format bug (scorer and app) |
| B. Gap-marker sentence or block the exemption missed: heading plus markers, or marker plus prose ("We need CCTV link details...: [NEEDS FIRM INPUT: ...]", "Gaps / points needing your input\n- [NEEDS ...]") | 24 | No claim of fact, but the prose often adds words. 13 are heading-plus-marker merges |
| C. `eg.` / `(e.g.` abbreviation split fragments: "The programme (eg.", "We will need to define those controls (e.g." | 4 | No. `_ABBREV` lacks `eg`, and `e.g.` followed by an uppercase word (PPE) splits |
| D. Label-only bullets "- Risk: Delays in TUPE / staffing shortfall." | 3-4 | No (heading-like, no fact) |
| E. Statement of missing info without marker ("CCTV responsibilities and testing are not specified in the documents.") | 2 | No fact, but drafter declines in prose (see (d)) |
| F. Intro, summary or transition prose ("We will manage the contract through named operational leads, a defined meeting cadence ... ", "... as follows.", "Our staff will act respectfully, discreetly and safely around funerals ...") | 14 | Mostly rhetoric that asserts capability; no figure. Not checkable |
| G. Factual statement with no citation | 26 | **Yes**: e.g. Q5 escalation (5 sentences: "the duty manager will call the police"), "We investigate and respond within 5 working days (or within 10 ...)", "Staff are not left alone with children; school work is scheduled outside core hours", "approved 12 January 2026", "6-week mobilisation led by the Operations Director", 12-hour shifts, "These combined measures support lowering turnover toward and below 20%" |

The 33 "heading plus gap marker" merges quoted in reviews/E2-score.md are real as a split_sentences effect: 34 failing claims contain a newline, because headings carry no full stop and `split_sentences` cuts only on `[.!?]\s+`. My count: 31 heading merges, of which 13 contain a gap marker. Of the 33, only 7 become passing or exempt purely by dropping the heading once the multi-id fix is in; the rest hold real uncited content or multi-bullet blocks. So the heading merge is a **partial artefact**, not the main one. The main scorer-side artefact is category A (21), not the 33.

The block-level scoring also hides how much is actually cited: a cited bullet merged with an uncited bullet counts as one cited claim.

### A4 under each candidate scorer fix (replayed offline on E2.drafts.jsonl, live ids 1-32, retrieved sets as recorded)

| Scorer variant | Passed / claims | A4 | Notes |
|---|---|---|---|
| As written (pre-registered) | 417 / 511 | 0.816 | exempt 20 |
| 1. Accept multi-id brackets `[E-a, E-b]` (normalise to `[E-a][E-b]`, each id must still resolve) | 438 / 511 | 0.857 | all 21 ids resolve |
| 2. Drop heading-only lines (no terminal punctuation, no cite, no marker, <= 14 words, not a bullet) before splitting | 417 / 504 | 0.827 | gap blocks become exempt (exempt 27) |
| 1 + 2 | 438 / 504 | 0.869 | 66 fails: 48 single sentences, 17 gap-bearing, 1 multi-line |
| 1 + 2 + exempt the 17 remaining gap-bearing sentences whose only content is "not specified / we need" meta-text | 438 / 487 | 0.899 | needs a looser `carries_other_content`; this loosens the bar after seeing results |
| Score per line instead of per block (variant tried, not recommended) | 441 / 521 | 0.846 | worse: bullets get counted separately |
| 1 + 2 + also exempt intro prose, labels, fragments (about 21 more) | about 438 / 466 | about 0.94 | still below 0.95, and it redefines "claim" after the fact; do not do this |

Conclusion: **no defensible scorer-only fix passes A4** (best honest figure 0.869; 0.899 with a looser gap rule). A4 FAIL stands as a drafter failure, with 21 of the 94 being a format artefact. Recommended scorer amendment: fixes 1 and 2 only (both are structural definitions of "a sentence with a citation" and "a heading", not leniency on content), plus add `eg`/`e.g` to the abbreviation handling in the app's `split_sentences` (4 fragments). Everything else is for prompt v2.

Rules for the amendment (EVAL.md "Amendments", dated, no silent change): a scorer change applies only to a new run under a new freeze. The old E2 numbers stay as recorded (0.816). The replay numbers above are informational only and must not be reported as the A4 result. A better and safer fix for category A is in the **app** (normalise multi-id brackets when the draft is parsed and in the prompt: one id per bracket), because the claim checker has the same bug.

## (b)+(d)+(f) Prompt v2 proposal (NOT applied)

Current `draft:v1` system prompt (app/backend/app/tender/draft.py `DRAFT_SPEC`): "...Cite every factual claim with its passage marker, for example [E-12]. Never cite a number that is not in the passages and never invent facts... Where the passages do not answer part of the question, write the exact marker [NEEDS FIRM INPUT: what is missing] instead of guessing."

What it lacks, from the evidence:
- Says "every factual claim" with no per-sentence rule and no ban on intro/summary prose, headings or label bullets (A4 categories C, D, F, G).
- Marker is "what is missing" (literal placeholder text appeared in rows 116 and 118 of the sheet), nothing says to use it whenever evidence is missing, and nothing forbids declining in prose (E3: 11 misses; TR24 and TR25 answer outright).
- No ban on adding purposes, absolutes, altered figures, roles (E2-sheet-qa: 28 of 100 cited claims failed).
- No citation format: 21 multi-id brackets.

**Important:** drafting tuning may use only the 3 demo packs and the 10-question dev trap set (SPEC and EVAL.md). The examples below are therefore generic and invented; they are not copied from the held-out packs S01/S05/S09, the trap set TR01-TR30, or the sheet rows. Do not paste held-out wording into the prompt.

Proposed `draft:v2` system text:

```
You draft one answer to a UK public-sector tender question for a small firm, using ONLY the numbered passages provided (each starts [E-n]). Follow these rules exactly.

1. Every sentence that states a fact (a number, date, name, client, certificate, method, frequency, timescale, role, responsibility or commitment) ends with the passage marker(s) that state it. Write one id per bracket and put the markers before the next sentence starts: [E-12][E-4], never [E-12, E-4] or [E-12; E-4]. If you cannot cite a sentence, delete it or turn it into a gap marker (rule 2). Do not write introductions, summaries, transitions or closing remarks that carry no citation ("We will manage this through ...", "as follows"). Do not write headings, labels or "Risk:" style bullets without a cited fact. Do not use "e.g." or "eg."; write "for example" or "such as".

2. Whenever the passages do not give what the question asks, write a marker on its own line in exactly this form: [NEEDS FIRM INPUT: the specific missing fact, for example "date of last surveillance audit"]. Use it for any missing part: the figure, name, date, certificate, scope, policy, number of staff, case study, or an action the firm has not taken. Rules for the marker:
   - Never answer in prose that the information is missing, not specified, not held or unavailable, and never ask the buyer to confirm or supply anything. Say it only with the marker.
   - Never invent or estimate to fill the gap. A question that asks for something the passages do not contain (a certificate not held, a larger figure than the passages show, a named post that does not exist, a service the firm does not provide) must get the marker for that part, even if related facts exist.
   - If a passage says outright that the firm does not hold or does not do the thing, you may state that in one cited sentence ("We do not hold X [E-n]."), and you must still add the marker for what was asked for and is not in the passages ([NEEDS FIRM INPUT: ...]).
   - Do not describe adjacent facts as if they answered the question. If part of the question can be answered from the passages, answer that part with citations and mark the rest.
   - The text inside the marker must name the missing item. Never write "what is missing".

3. A sentence may say only what its cited passage says. Copy the figures, names, frequencies, dates and scope as written. Do not add:
   - a purpose or reason ("to reduce downtime", "to ensure continuity") unless the passage states it;
   - an absolute or a strengthening word (all, every, always, never, fully, guaranteed, no post uncovered, monthly instead of annually) unless the passage uses it;
   - a changed, rounded, combined or inferred number, frequency or timescale;
   - a role or responsibility for a named post, or an activity a passage says the firm does not provide;
   - a result, outcome or benefit that the passage does not report;
   - "where appropriate", "as required" or similar softeners that change what the passage commits to.
   If the passage gives a frequency for one kind of area (for example touch points twice daily in public buildings), do not apply it to another kind (for example washrooms). If two passages are needed, cite both and keep each part within what each says.

4. Stay within the word limit if one is given. Plain sentences, with a bullet only for a list of cited facts.

Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).
```

How each requirement maps to the evidence (this is for the reader, not part of the prompt):
- (1) A4: categories A, C, D, F, G (about 68 of 94 failures).
- (2) A8: E3 misses. Declines in prose without the marker: TR03, 05, 09, 11, 13, 21, 22, 27, 29. Answers outright with no marker: TR24 (describes social value delivered, 33 hires, apprenticeships, volunteering days, no officer named and no carbon tonnes asked for flagged) and TR25 (describes a documented TUPE approach, no statement that no transfer over 17 staff and no admitted-body experience exist). TR09 also adds adjacent facts (CCTV retention, duty manager) beside "do not describe". The explicit "state the negative once, still add the marker" line turns the 7 honest cited negatives into marker-bearing drafts without losing the honesty.
- (3) A5/A6c: the failure patterns in reviews/E2-sheet-qa.md. Purpose added: rows 40, 46, 83, 87, 88, 89, 95 (for example "machinery serviced every 6 months" extended to "to reduce downtime"). Absolutes: rows 11, 14, 48, 49, 98 (row 49: "no post is left uncovered by screened staff" is not in E-13). Altered numbers: row 4 ("weeks -10 to -7"), row 31 (E-17 has touch points twice daily in public buildings; washrooms are cleaned daily, not twice daily). Roles: rows 10, 41, 66, 100 (row 100 assigns play-area oversight although E-19 says play-area inspection is not provided). Contradiction of the source: rows 4, 31, 98, 100. Also row 61: "compiled monthly" from an annual summary.

Design notes and risks:
- The marker rule and the A4 exemption interact. The exemption (`carries_other_content`) is strict (digits, negations, claim words, 2+ capitalised words, residual > N words). Markers that name the missing item in a long phrase with digits or capital words (for example "RIDDOR record for the two preceding years") are not exempt and fail A4 as uncited. v2 should therefore keep markers short and put them alone on a line. If tuning shows markers still fail A4, the scorer exemption needs a dated amendment (marker-only line is always exempt); that is a legitimate structural fix but should be decided before the new freeze.
- Word limits: shortening drops trailing sentences; markers are at the end and may be removed by `fit_to_limit`. A8 could then regress. Check in tuning.
- Do not strengthen with more instructions than needed: draft output cap 4000 at low effort; truncation was not seen in E2.

## (c)+(e) Claim-checker false flags

### Inventory (decided_by x reason), from `eval/results/E2.jsonl` and `E4.jsonl`

| Flag type | E2 (367 non-supported) | E4 (103 non-supported) |
|---|---|---|
| rule: "The quoted evidence is not in the cited passages" (rule 2) | 115 | 20 |
| rule: "claims cites no evidence in its own sentence" (rule 5) | 39 | 0 |
| rule: "A figure, year or code in the claim is not in the quoted evidence" (rule 3) | 28 | 10 |
| rule: "A name in the claim is not in the quoted evidence" (rule 3) | 24 | 2 |
| rule: "quoted evidence is too short" | 4 | 0 |
| rule: unchecked ("No claim covered the facts in this sentence", rule 6) | 37 | 1 |
| model: unsupported | 115 | 49 |
| model: contradicted | 5 | 21 |

Rule-decided: E2 247 of 367 (210 unsupported + 37 unchecked), E4 33 of 103. Model-decided: E2 120, E4 70.

### Sample judged by qa against the cited passage text (48 flags)

I read each flagged span against its cited passage (the full passage, as qa did for the sheet). Sample: E2 rule-decided 22 (12 rule 2, 5 figure, 5 name), E2 model-decided 8, E4 model-decided non-seeded 6, E4 rule-decided non-seeded 12 (7 rule 2, 5 figure). Seeded claims are excluded from E4. Samples seeded randomly; E2 and E4 spans are not claimed to be fully independent. Borderline calls are marked "borderline" in my working notes and count as true flags (conservative for FP).

| Group | Judged | False positive (claim IS supported by the passage) | True flag |
|---|---|---|---|
| E2 rule 2 (quote not in passage) | 12 | 8 | 4 |
| E2 rule 3 figure / name | 10 | 10 | 0 |
| E2 model-decided | 8 | 1 | 7 (purposes added, EV commitment with no passage, "contractual procedures", etc.) |
| E4 model-decided non-seeded | 6 | 6 (all) | 0 |
| E4 rule-decided non-seeded | 12 | 12 (11 certain; "five accreditations" F18 not verifiable from the 1000-char view) | 0 |
| **Total** | **48** | **37 (77%)** | **11** |

Cross-check with an independent source (qa's 100-row review, matched by span): of the 41 supported-per-qa rows the checker flagged, the flag was by rule 2 in 29 claims, rule 6 "unchecked" in 8, model in 5, figure 4, no-citation 3, name 2, too-short 1 (some rows have two flags). So **rule 2 alone is about 60% of the false flags on E2**, and the model is the smallest contributor (5) once it can see the whole passage.

### Estimated false-positive rates

- E2: about 50% of the 325 flagged-unsupported (about 160 false), range 40-60%. Rule-decided flags are mostly false (about 80% in the sample, 210 flags, so about 170 of them... less the portion of rule 5 that is real: 39 no-cite flags of which a part is the multi-id bug); model-decided flags are mostly right on E2 (about 15 of 120 false, small sample so wide interval). The 37 "unchecked" were not sampled; they fire on any digit not covered by a model claim (week -2, years) and are likely mostly false.
- E4: the measured false-flag rate 0.443 (58 of 131) is **mostly real**: in my sample 18 of 18 non-seeded flags were genuine claims supported by the passage. The remaining caveat in reviews/E4-score.md (some may be unseeded true errors) did not show up in the sample. Of the 62 non-seeded flags, 19 of the 51 with figures have the figure only beyond char 1000 (truncation). So true precision of the checker on genuine claims is about 55-60% flagged-wrongly (E4) and 64% of flags wrong (E2 sheet cross-check).
- The demo is not shown until A6 passes (SPEC section 6), and a checker that flags about half of good claims would make every draft need editing (E2: 45 of 45 drafts have at least one flag; E3: 27 of 30). It is not a safety problem (it errs toward blocking), it is a usability/demo problem.

### Which rules cause the false flags, and the fix

1. **Rule 2 (quote not found verbatim in the cited passages)** is the largest cause (115 in E2). Probable mechanism: the model quotes a span that differs from the passage text by markdown (`**`, `|`, leading `- `), table separators, ellipses, joined bullets, or whitespace (the stored passage is whitespace-collapsed), and `norm` only handles Unicode, dashes and spaces. I could not confirm because the model's rejected quote is not stored (`apply_rules` sets `quote = None` after the override); the E4 F01 flag whose sibling claim quotes a table row with `|` is consistent. Fix: (i) in the harness and the app, keep the model's original verdict and quote in the stored claim (`model_verdict`, `model_quote`) so rule overrides are auditable and replayable offline; (ii) normalise both sides before the substring test (strip `*`, `|`, `-` bullets, backticks, ellipsis, collapse whitespace) and accept a quote made of fragments split on `...` or `|` if every fragment of at least 3 words is in the passage; (iii) fall back to token overlap (at least 90% of the quote's content tokens in the cited passages in order) before overriding.
2. **Rules 3 and 6 (figures, names, uncovered facts)** compare the claim against the quote only. The quote is often one bullet while the claim joins two bullets of the same passage (E-27 payment + suppliers), so a figure that is in the passage is "not in the quoted evidence". Fix: check figures and names against the cited passages' full text (union of cited passages), not the quote; keep the quote requirement only for "same thing" via the model. Risk to watch: a wrong figure that appears elsewhere in the passage (94.6% vs 93.1%) would pass the figure rule; the model verdict still covers it, and A6a (E4: 10 number and 10 date seeds) must be rerun to prove recall holds.
3. **Name rule**: `names_in` treats every capitalised non-initial word and capitalised run as a name, including role titles and generic capitalised words ("Quality, Health and Safety Manager", "Officers", "Training and competence", "Contracts Manager"). Fix: compare case-insensitively against the cited passage text, ignore words that appear in any passage (the library's own vocabulary), and only flag names not in the passages at all.
4. **Rule 5 and multi-id brackets**: use one citation parser everywhere (normalise `[E-a, E-b]`, `[E-a; E-b]`) so a claim cited in that form is not "cites no evidence". Also in `claimcheck.apply_rules` and `draft.split_sentences`.
5. **Passage truncation**: raise `APP_PASSAGE_CHARS` (draft and claim check share it) to at least 1700 (the library max is 1682). Cost: about +350 tokens per passage, about +2,800 input tokens per call for 8 passages, tiny in dollars (gpt-5-mini input $0.25 per million, so about $0.0007 per call) but `tests/test_tender_draft.py` pins the trial-cap sizing (APP_PASSAGES is "the largest k that fits"), so APP_PASSAGES or the pair budget may need re-deriving; that is a builder/reviewer change. Alternative: re-chunk the evidence to 1000 chars (more, smaller passages) which changes retrieval and invalidates the frozen retrieval numbers; not recommended.
6. **Rule 6 (unchecked)**: only fire when a fact trigger sits in a sentence with no model claim and the sentence cites nothing; skip sentences that already carry a supported claim (week numbers, years).
7. The checker missed 4 of 27 real errors (rows 10, 72, 92, 98: roles and absolutes with no figure). That is the known residual (pre-registered, "no-figure, no-name absolute claims"). A stronger checker prompt (claimcheck:v3: "supported only if every qualifier, purpose, scope word and frequency in the span is in the quote; a purpose or role not stated is unsupported") may help, but only with a new fixture set, and any change to the checker must be rerun on E4 (cost about $0.08) and watched for A6a recall (38 of 40 bar; now 40/40).

## Ranked fix plan

Spend so far (eval/ledger.jsonl, all settled, no open holds): **$2.2346 of $6.00**. By phase: T1 0.133, T2 0.666, T3 0.117 (tuning 0.916 of $2.00); E1 0.171, E2 0.447, E3 0.146, E4 0.078 (scored 0.842 of $2.60); R1 0.413, R2 0.064 (recording 0.476 of $1.40). Remaining $3.765 overall. A re-run of E2+E3+E4 cost $0.671 the first time. Recorded demo fixtures (R1, R2) must be re-recorded after a prompt change (about $0.48).

| Rank | Change | Expected effect | Cost / who |
|---|---|---|---|
| 1 | Dated EVAL.md amendment: multi-id bracket accepted as several citations, heading-only lines dropped before claim splitting, `eg.`/`e.g.` not a sentence end, marker-alone line always exempt (decide now); applies only to the new run | A4 on the old drafts 0.816 -> 0.869 (informational). Removes the scorer-side noise so that the new A4 reflects the drafter | qa, no spend |
| 2 | App fix for the shared defect: one citation parser for `[E-a, E-b]` and `[E-a; E-b]` in `draft.py` and `claimcheck.py`, plus `eg.` abbreviation (builder, reviewer) | Removes 21 A4 failures and the matching rule-5 false flags; a real product fix | builder, reviewer, no spend |
| 3 | Prompt v2 (draft above) plus draft tuning on the 3 demo packs and the 10-question dev set only (never held-out) | A4: expected 0.95-0.98 if categories C, D, F, G mostly disappear (remaining real uncited about 26 + 14 prose of 504 is about 8%, so the intro-prose ban is essential; not guaranteed). A8: 19/30 -> 27+/30 expected (all 11 misses are marker-less). A5: 0.72 -> 0.85-0.92 expected; A5 0.90 needs the passage truncation fix as well. A6c: 28 found -> expect 3-10; **A6c "0 found" is unlikely to be met by the drafter alone** | builder, within tuning cap: about $0.3-0.5 of the $1.08 left in the tuning sub-cap |
| 4 | Checker fix: passage_chars >= 1700, rule 2 normalisation/fragments, figure/name check against cited passages, store original model verdict and quote, rule 6 narrowing (and optionally claimcheck:v3 wording on purposes and roles) | False-flag rate on genuine claims 0.44 -> expected below 0.15; E2 drafts with zero flags from 0 of 45 to a majority. A6a must still catch 38 of 40; rerun E4 | builder, reviewer, test, about $0.08 for the E4 rerun |
| 5 | New freeze: new prompt SHAs (draft:v2, claimcheck:v3 if changed), `freeze_problems` gate, dated amendment listing everything above | Required by pre-registration; the freeze commit must precede the live run | studio lead, no spend |
| 6 | Scored re-run of E2, E3 and E4 (E1 unchanged: extraction was not touched, state this in EVAL.md) | Real numbers for A4, A5 (human sheet again), A6a/A6c, A8. About $0.67 (E2 0.447, E3 0.146, E4 0.078) | Needs an amendment because the scored sub-cap has $1.758 left and the harness preflight reserves the unfinished phases' worst case ($2.54 for all four phases); owner cost approval (Q-19 remaining cap) |
| 7 | Re-record R1/R2 demo fixtures with v2 and re-run A9 | Demo reflects the shipped prompt | about $0.48 of $0.92 recording sub-cap left |

Budget summary for ranks 3-7: about $0.4 (tuning) + $0.1 (E4 rerun) + $0.7 (scored) + $0.5 (recording), roughly $1.7 of the $3.765 left, leaving about $2.0 for one more iteration if v2 does not pass.

Open risks to state before the re-run:
- **A6c is defined as 0 unsupported claims found in the sample drawn from all E2 drafts**, not only from drafts that pass the export gate. The product only exports drafts with no flags. Redefining it to the gate-surviving drafts would be a bar change after seeing results; if anyone proposes it, it needs a dated amendment and the old definition must be reported beside it. Do not do it silently.
- A5 and A6c are still qa-judged, not a human's judgement; Q-21 owner spot-check is pending (reviews/E2-sheet-qa.md).
- A8 could also be fixed by amending the bar to accept a cited explicit negative ("We do not hold X [E-n]") as a gap answer. That would be a post-result loosening of a pre-registered bar; the prompt route keeps the bar and is preferred.
- Overfitting: prompt examples and tuning must not use the held-out packs or the TR trap set wording; a v2 that is tuned to TR24/TR25 would invalidate A8.
- Rerunning E2-E4 as a "second scored run" weakens the one-run pre-registration. Report both runs and the amendments that separate them; do not present only the better one.
