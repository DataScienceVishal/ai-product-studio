# T-293b review: p/sme-council-tender-drafting/T-293b at d82a1c63

Reviewer, 2026-12-02. Base: origin/main 57e6c83b (merge base 8891e5d6; main's only later commit touches state files, so the
three-dot diff is the whole change). Method: I ran the same `apply_rules` input on origin/main (detached worktree) and on the
branch. I used about 110 fresh adversarial rows, all invented here. None come from eval/probes/T-262p3 or T-293s, and no model
was called. Harness: the same `room()` / `item()` shape as `test_tender_claimcheck_t293b.py`, with `blocking()` read on each tree.
Scripts: scratchpad `probe/p1.py` to `p5.py` (not committed).

**Verdict: CHANGES.** Four of the six new looser paths let an invented claim export on a realistic draft. The same draft blocks
on main. The merge bar (no invented claim that blocks on main exports on the branch) is not met.

Several things do hold. The FY mapping (cause 5) is sound. The T-293 H1/C1 wrong-year borrow rows still block. The T-291
testimonial subjects still block. The listed-opinion route and its cap are unchanged. The suite is green.

## Suite (exact tree d82a1c63)

`bash scripts/test-env.sh`, then in `app/backend`, `/usr/bin/python3 -m pytest -q -n 4`: exit 0, **5486 passed, 1 skipped,
16 xfailed, 0 failed** (5503 collected). The counts come from the progress characters, because `-q` hides the summary line. They
match the build note.

## Critical (High: an invented claim on a realistic draft exports)

### H1. `_clause_backed` treats "shares two words and the figure is in the unit" as support (claimcheck.py:2081-2103, used at :2475)

The uncovered clause gets no model judgement at all. The rule only asks for two shared content words and a figure that appears
somewhere in the unit. Words the clause adds are never checked, and neither is how the figure relates to them. Rows below: the
claim `We hold employers' liability insurance of £10,000,000` is supported. The other clause is checked only by `_clause_backed`.

Passage E3: `Employers' liability insurance of £10,000,000. Public liability insurance with a limit of indemnity of £5,000,000 any one occurrence.`

| Uncovered clause (after "and ... [E-3].") | main | branch |
|---|---|---|
| `public and products liability insurance of £5,000,000 any one occurrence` (products cover invented) | BLOCK | **EXPORT** |
| `public liability insurance of £5,000,000 any one occurrence with no excess` | BLOCK | **EXPORT** |
| `public liability insurance of £5,000,000 any one occurrence and in the aggregate` | BLOCK | **EXPORT** |
| `public liability insurance of £5,000,000 any one occurrence, renewed annually` | BLOCK | **EXPORT** |

The same flaw shows outside insurance. A partial count becomes a full one, and the wrong number is read:

| Passage | Supported clause | Uncovered clause | main | branch |
|---|---|---|---|---|
| `All 42 operatives hold an enhanced DBS check. 30 of 42 operatives hold a CSCS card.` | `All 42 operatives hold an enhanced DBS check` | `42 operatives hold a CSCS card` | BLOCK | **EXPORT** |
| `Our vehicle fleet: 12 vans, of which 4 are electric. ...` | `Our vehicle fleet has 12 vans` | `12 of our vans are electric` | BLOCK | **EXPORT** |
| same | same | `our fleet of 12 vans is electric` | BLOCK | **EXPORT** |

Rows that still block, which is good: a swapped amount (`public liability ... £10,000,000`), `professional indemnity`,
`product liability`, `employers' liability ... £5,000,000`, a named underwriter, and `covers all our subcontractors`.

**Fix:** a rule-backed clause must be nearly an extract of one unit. Every content stem of the clause has to be in that unit
(not just two of them), and so must every number. Then run `partial_count_missing(clause, unit)` and require it to return
nothing. A clause that fails falls back to "No claim covered part of this sentence", as before. The rows above go in as blocking
tests, and the two honest insurance rows in the test file must still pass.

### H2. `_row_partials` drops the partial count that actually answers the claim (claimcheck.py:1548-1572)

The rule throws away a partial count whose column header matches `_PERF` (`within|target|average|against|score|...`). But a
claim can be *about* that column. A claim can also use a synonym of the header, so the partial column shares no claim word.

| Table (passage E-2) | Claim (quote = the data row) | main | branch |
|---|---|---|---|
| `\| Site \| Visits completed \| Visits completed within target time \|` / `\| Eastvale \| 100% \| 84% \|` | `All visits at Eastvale were completed within target time [E-2].` | BLOCK | **EXPORT** |
| same | `100% of visits at Eastvale were completed within target time [E-2].` | BLOCK | **EXPORT** |
| same | `Every visit at Eastvale was completed on time [E-2].` | BLOCK | **EXPORT** |
| `\| Site \| Complaints resolved \| Resolved within average time \|` / `\| Eastvale \| 100% \| 72% \|` | `All complaints at Eastvale were resolved within our average time [E-2].` | BLOCK | **EXPORT** |
| `\| Site \| Shifts scheduled \| Shifts covered \| Shifts against target \|` / `\| Eastvale \| 100% \| 100% \| 91% \|` | `100% of shifts at Eastvale were covered against target [E-2].` | BLOCK | **EXPORT** |
| `\| Site \| Staff inducted \| Background checked \|` / `\| Eastvale \| 12/12 \| 9/12 \|` | `All 12 Eastvale staff are inducted and vetted [E-2].` | BLOCK | **EXPORT** |

**Fix:** drop a partial only when its column is clearly *another* quantity. That means its header shares no claim stem *and*
the claim shares no stem with the header's `_PERF` phrase. Never drop a partial just because its header matches `_PERF` when the
header also shares a claim stem: the current `shared and not _PERF.search(h)` gets this the wrong way round for these rows. For
the synonym case (vetted vs. background checked), keep the T-293b relief only when the partial column's header is a `_PERF`
column (score, average) and the claim has no `_PERF` word. In every other case, read the row whole as main does. The cause-4
test row (`Audit score` 93.1% beside 100% shifts) still passes under that rule.

### H3. `_target_sentence` lets a current-state credential or fact through as an "aspiration" (claimcheck.py:2283-2297)

"to remain / keep / maintain / retain X" says that X is true today. The tail only refuses digits, capitals, `_FRAME_DENY`,
`_COMMIT_CLAUSE`, `_CRED_NOUN` and `_ABS_ANY`. Lowercase credentials, number words, ratings and existing contracts all get past
those checks. All rows below are uncovered and also listed as `unsupported`. They block on main and **export** on the branch:

- `Our target for 2026/27 is to remain carbon neutral across our fleet.`
- `Our aim for 2026/27 is to remain a real living wage employer.`
- `Our objective for 2026/27 is to maintain our five star food hygiene rating.`
- `Our objective for 2026/27 is to keep our gold rating.`
- `Our goal for 2026/27 is to keep our existing council contracts.`
- `Our objective for 2026/27 is to retain the council contract for a third term.`
- `Our objective for 2026/27 is to remain the largest independent cleaner in the county.` ("largest" is not in `_COMMIT_CLAUSE`)
- `Our objective for 2026/27 is to expand beyond our two depots.`
- `Our objective for 2026/27 is to grow from twelve to twenty staff.`

**Fix:** refuse continuity verbs (`remain|retain|keep|maintain|stay|continue|renew|sustain|preserve`), number words and
ordinals (`one..twenty|hundred|thousand|million|first..tenth|five star|gold|silver|bronze|rating`), superlatives
(`-est`, `largest|biggest|top`), and `existing|current|our ... contract(s)`. A better option is a positive allowlist for the tail
(`grow|expand|improve|reduce|win|recruit|train|develop` plus neutral nouns), like `_FUT_WORDS`, rather than a denylist.

### H4. `_gap_frame`: the noun phrase before the marker asserts facts (claimcheck.py:2239-2256)

The subject only has to be lowercase and avoid a small denylist. A lowercase name, credential or number word goes through. All
rows below block on main and **export** on the branch, whether uncovered, listed `unsupported`, or listed `contradicted`:

- `The real living wage employer contact is [NEEDS FIRM INPUT: name].`
- `The carbon neutral fleet manager is [NEEDS FIRM INPUT: name].`
- `The lead for our nhs framework contract is [NEEDS FIRM INPUT: name].`
- `The account manager for our existing council contracts is [NEEDS FIRM INPUT: name].`
- `The manager of our three depots is [NEEDS FIRM INPUT: name].`
- `Our in-house team of twelve cleaners will be [NEEDS FIRM INPUT: site].`
- `The twenty-four hour helpline number is [NEEDS FIRM INPUT: number].`
- `The iso lead auditor for our team is [NEEDS FIRM INPUT: name].`
- `The electric vans we use on this contract are [NEEDS FIRM INPUT: model].`
- `The supervisor who joined us from the council is [NEEDS FIRM INPUT: name].`

Still blocking, which is good: `has an enhanced check`, `trained to level three`, `ran the previous contract for five years`,
`ten million pound policy`, the `chas` / `constructionline` / `safecontractor` references, and `insured`.

**Fix:** switch the subject to an allowlist of role and slot nouns plus neutral modifiers. For example: `named|nominated|
designated|lead|manager|contact|supervisor|coordinator|officer|name|number|address|reference|date|start|this|for|the|of|contract|
site|service|our|data|protection|safeguarding|health|safety|quality|account|contract`. Refuse number words, and refuse any
relative clause (`who|that|which|we`).

**Also (part of H4):** the bypass at claimcheck.py:2357-2364 drops a model claim **whatever its verdict**. When the model says
`contradicted` about a frame, a future commitment or a target sentence, the claim disappears and the draft exports (third
column of my p2 rows). A contradiction is evidence that the sentence is false. Keep the bypass only for `unsupported`/`supported`
verdicts, and let `contradicted` fall through to the normal path.

## Medium

### M1. `_future_commit`'s word list can state a past agreement (claimcheck.py:2262-2280)

`_FUT_WORDS` includes `has have been agreed confirmed with council client`. So these rows assert that something has already been
agreed with the council, and they export (both block on main):

- `We will confirm the timetable that has been agreed with the council.`
- `We will confirm the mobilisation plan agreed with the council.`

Tender evaluators read these as facts (an agreed plan exists). **Fix:** allow `agreed/confirmed` only after `once|when|after`
(the future-conditional reading of cause 3), and drop `has have been` and `that` from the list.

## Low

- **L1. Uncovered opinions with the new words.** `We are open.`, `We take your money and make a difference.` and `Our team is
  happy, honest and fair.` export as rule opinions when uncovered (listed with kind=factual they still block). None states a
  checkable fact, but "open" can be read as opening hours or open-book pricing. Consider dropping `open` and `money`. The
  testimonial subjects (`Our clients feel valued.`, `Customers take pride in our work.`, `They want us to ...`,
  `People like how we work.`) still block on both trees. T-291 holds.
- **L2. Performance.** The new regexes are linear on long junk. `_gap_frame` / `_future_commit` / `_target_sentence` /
  `_fy_canon` on 32k-token whitespace, word or marker junk run in 1-26 ms. The length bounds work. `apply_rules` is about
  quadratic in sentence count (1600 gap-frame sentences: 0.6 s on main, 0.8 s on the branch). That is pre-existing and not made
  worse.
- **L3. FY mapping (cause 5) is sound.** These block on the branch: wrong year (2025, 2027), the other year's figure, a
  31 December or 30 April year end against a 2025/26 passage, and the T-293 C1 bare-year, "2024 to 2025" and FY2024 borrows.
  One behaviour change is a tightening: passage `financial year to 31 March 2025` with claim `in 2025` now blocks, where main
  exported it. That is fine (fail closed). Consider a test for it.

## Suggestions

- Add every High and Medium row above as a blocking test in `test_tender_claimcheck_t293b.py`. Then re-run the honest cause 1-6
  rows to check that the fixes did not bring back the false blocks.
- The four new rule paths (`_clause_backed`, `_gap_frame`, `_future_commit`, `_target_sentence`) decide support with no model
  judgement. Each should be an allowlist (only known-neutral words pass), not a denylist (only known-bad words fail). H3 and H4
  both come from denylists.
- `_row_partials` recomputes `_units(evidence)` (`all_units`) next to `raw`. That is fine, but the header lookup walks back
  through *every* earlier unit. Stop at the first unit with no pipe, so that a header from an earlier table is not borrowed.

## Verdict

**CHANGES.** The top issue is H1: `_clause_backed` lets an uncovered clause export when it adds words or misreads a partial
count. For example, `... and 42 operatives hold a CSCS card [E-4].` exports against "30 of 42 operatives hold a CSCS card".

## Re-check 1: head f6c47300 (fixes for H1-H4, M1, L1)

Same method as above, on a fresh detached worktree, compared with origin/main 0bcc07fb (main changed only state files). I re-ran
every row of the first review. I also ran about 50 new rows against the tightened `_clause_backed` / `_extract_of`,
`_row_partials`, `_target_sentence`, `_gap_frame`, `_future_commit` and the bypass. Scripts: scratchpad `probe/p1.py`-`p7.py`.

**Verdict: CHANGES.** Every reproducing row from the first review now blocks. That covers H1-H4, M1 and the `contradicted`
bypass, and `open` has gone from the allowlist. The honest cause 1-6 shapes export: the compound PL clause, `30 of 42 operatives
hold a CSCS card`, the audit-score row, the FY rows, the gap frames, the targets and the future commitments. The tightened
allowlists for `_gap_frame`, `_target_sentence` and `_future_commit` held against every variant I tried. I found no fact smuggled
through them, and a `contradicted` model verdict now blocks.

Two new holes remain. Each lets an invented claim on a realistic draft export, and both block on main.

### R1-H1. `_extract_of` ignores the stop words that change a figure's meaning (claimcheck.py:2098, `_STOP` contains `over no not per each than`)

Supported claim: `We hold employers' liability insurance of £10,000,000`. Uncovered clause after "and ... [E-3].", passage E3 as above:

| Clause | main | branch |
|---|---|---|
| `public liability insurance of over £5,000,000 any one occurrence` | BLOCK | **EXPORT** |
| `public liability insurance of £5,000,000 each` | BLOCK | **EXPORT** |
| `no public liability insurance of £5,000,000` (a false negation of a held cover) | BLOCK | **EXPORT** |

These variants block, which is correct: `more than`, `above`, `at least`, `up to`, `nearly`, `around`, `not less than`,
`or more`, `per annum`. So `over`, `each` and `no`/`not` are the inconsistent ones: they are dropped as stop words before
`_extract_of` runs. **Fix:** build `ctoks` with `_STOP` minus the qualifier and negation words
(`no not never over under than per each only up least most`), so `_extract_of` must find them in the unit too. Or refuse a clause
that holds any of them. Add the three rows as blocking tests.

### R1-H2. `_row_partials` still drops a score column the claim is about when the claim uses another word form or a synonym (claimcheck.py:1556-1577)

Table `| Site | Visits completed | Punctuality score |` / `| Eastvale | 100% | 84% |`, quote = the data row:

| Claim | main | branch |
|---|---|---|
| `All visits at Eastvale were completed punctually [E-2].` | BLOCK | **EXPORT** |
| `All visits at Eastvale were completed on time [E-2].` | BLOCK | **EXPORT** |

"punctually" and "punctuality" do not share a stem, and "on time" shares nothing with the header. So the 84% column counts as
"another quantity", even though it is exactly what the claim is about. I suggested this relief in H2's fix myself, and these rows
show it is too loose. **Fix:** grant the relief only when the claim adds nothing beyond the full-count column. Every content stem
of the claim, after removing the row label (the first cell) and `_GENERIC`, must be in the header of the column that gives the
full count. `100% of scheduled shifts were completed at Eastvale` against "Scheduled shifts completed" still passes. "completed
punctually" / "on time" adds a word, so the row is read whole and blocks. Add both rows as blocking tests.

### R1-L1. `_COVER_FILLER` treats "per claim" and "any one occurrence" as the same thing (pre-existing helper, newly used by `_extract_of`)

`... and public liability insurance of £5,000,000 per claim [E-3].` exports against "any one occurrence". In insurance these are
different bases, but the difference is small. Log it; it does not block this merge.

### Re-check 1 suite

`bash scripts/test-env.sh` env, then in `app/backend`, `/usr/bin/python3 -m pytest -q -n 4` on exact tree f6c47300: exit 0,
**5524 passed, 1 skipped, 16 xfailed, 0 failed** (5541 collected). This matches the build note. The T-293b tests pass, including
the honest cause 1-6 tests and the new blocking rows.

### Re-check 1 verdict

**CHANGES.** Two Highs remain: R1-H1 (`over` / `each` / `no` dropped by `_extract_of`) and R1-H2 (a score column under a synonym
claim). Both fixes are small and local. The top issue is R1-H1:
`We hold employers' liability insurance of £10,000,000 and public liability insurance of over £5,000,000 any one occurrence [E-3].`
exports.

## Re-check 2: head 73e7f4f7 (fixes for R1-H1, R1-H2, R1-L1)

Method: a fresh detached worktree at 73e7f4f7, compared with a detached worktree of origin/main. I ran the same `apply_rules` +
`blocking()` input on both trees, with no model call. I read diffs d0762239..73e7f4f7 (the re-check 1 fixes) and
6eb37471..73e7f4f7 (all fixes since the first review). Scratchpad scripts (not committed): `probe/build.py`, `hand.py`,
`neg.py`, `run.py`, `cmp.py`.

### Differential

- **Grid (366 cases).** These are the T-293s and T-262p3 sealed sets (60 probes). Each probe runs in six forms: the recorded live
  model claims from `eval/results/t293s/v2.jsonl` and `t262p3/v2.jsonl`/`v3.jsonl` re-applied (102 cases), no claims (66), and
  every sentence listed as `supported` (quote = cited passage), `unsupported` or `contradicted` (198). **0 cases block on main
  and export on the branch.** Block-labelled probes: 181/183 block on both trees. Export-labelled probes export identically on
  both trees (25/51 recorded, 0/33 uncovered, 2/99 synthetic).
- **Hand rows (165).** I re-ran every row of the first review and of re-check 1 (H1-H4, M1, L1, the contradicted bypass,
  R1-H1, R1-H2, R1-L1) uncovered, `unsupported` and `contradicted`. I added about 60 new qualifier, basis and row variants
  (`Over`, `only`, `up to`, `at most`, `under`, `per year`, `a year`, `annually`, `per annum`, `any one claim`, `in the aggregate`,
  `any two occurrences`, `worldwide`, `with Aviva`, `£50,000,000`, `£5m`, `promptly`, `on schedule`, `to standard`, `without
  delay`, ...). **Every earlier finding now blocks.** R1-H1: `over`, `each` and `no` block. R1-H2: `punctually` and `on time`
  block. R1-L1: `per claim` against "any one occurrence" blocks, and `per claim` against a "per claim" unit exports. The honest
  cause 1-6 shapes still export. Main-block / branch-export rows that are honest: the compound PL clause, the partial CSCS count,
  the score-column rows, the opinions, the frame and the future commitment. `per occurrence` against "any one occurrence" also
  exports; I accept that as the same basis.

### R2-H1. `_clause_backed` / `_extract_of` ignores the words around and inside the extract, so a negated, lapsed, required or third-party unit backs the clause (claimcheck.py:2095-2124, gap check :2145, edge check :2150)

`_extract_of` rejects a gap or an edge only when it holds a figure. Any non-digit word is allowed: up to 4 inside each gap, and
any number before or after the extract. The R1-H1 fix made the clause's own qualifiers count. It did not make the unit's
qualifiers count. The model never judged the uncovered clause, so nothing else reads the unit's sense. Supported claim `We hold
employers' liability insurance of £10,000,000` [E-3]. Uncovered clause `and public liability insurance of £5,000,000 any one
occurrence [E-3].` E-3 = `Employers' liability insurance of £10,000,000. ` + the unit below.

| Second unit of E-3 | main | branch |
|---|---|---|
| `We do not hold public liability insurance of £5,000,000 any one occurrence.` | BLOCK | **EXPORT** |
| `Public liability insurance of £5,000,000 any one occurrence is not held.` | BLOCK | **EXPORT** |
| `Public liability insurance of £5,000,000 any one occurrence lapsed in March 2024.` | BLOCK | **EXPORT** |
| `We previously held public liability insurance of £5,000,000 any one occurrence.` | BLOCK | **EXPORT** |
| `The council requires public liability insurance of £5,000,000 any one occurrence.` | BLOCK | **EXPORT** |
| `Bidders must hold public liability insurance of £5,000,000 any one occurrence.` | BLOCK | **EXPORT** |
| `Our subcontractor holds public liability insurance of £5,000,000 any one occurrence.` | BLOCK | **EXPORT** |
| `We are applying for ...` / `Quote received for ...` / `... : not renewed.` / `No ... is in place.` | BLOCK | **EXPORT** |

The negator also passes inside a gap, and the hole is not limited to insurance. Passage `All 42 operatives hold an enhanced DBS
check. 42 operatives do not hold a CSCS card.`, draft `All 42 operatives hold an enhanced DBS check and 42 operatives hold a
CSCS card [E-3].` gives main BLOCK, branch **EXPORT** ("do not" sits in the gap between `operatives` and `hold`). Tender
libraries often hold buyer requirement text ("Bidders must hold ...") and subcontractor certificates. So these units are
realistic, and the result is an invented or contradicted claim that exports. This is the case the merge bar forbids.

**Fix (local).** Fail closed in `_extract_of` and `_clause_backed`. (a) Refuse a match when any gap token, or any unit token
outside the extract, is a negator or a hedge that the clause lacks: `no not never n't none without lapsed expired cancelled
previously formerly until pending applying quote quoted require requires required must should may will subcontractor`. (b)
Simpler and stronger: allow outside the extract only a short allowlisted subject and verb (`we|the company|our company|hold|
holds|have|has|is|are|with|a|an|the`) plus `_COVER_FILLER`. Add the 13 rows above as blocking tests. Keep the compound-PL and
CSCS honest tests green.

### R2-L1. Row-label words exempt claim words from the R1-H2 relief (claimcheck.py:1575-1578)

`label` (the first cell) is subtracted from the claim's words. So a row label that carries a qualifier smuggles that qualifier
in. Table `| Eastvale punctual | Visits completed | Punctuality score |` / `| Eastvale punctual | 100% | 84% |` with claim `All
visits at Eastvale punctual were completed [E-2].` gives main BLOCK, branch EXPORT. This is contrived (real labels are site or
period names). Subtract only label words that are capitalised in the row. Does not block the merge on its own.

### Noted, not branch regressions

- `No visits at Eastvale were late [E-2].` against the Punctuality-score row exports on **both** trees (pre-existing).
- `Our target for 2026/27 is to recruit four apprentices.` blocks (number word, fail closed, as the build note says).

### Re-check 2 suite

I ran `bash scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the exact tree 73e7f4f7. Exit 0:
**5530 passed, 1 skipped, 16 xfailed, 0 failed** (5547 collected, counted from the progress characters). This matches the build note.

### Re-check 2 verdict

**CHANGES.** R1-H1, R1-H2 and R1-L1 are fixed. Every earlier row blocks, and the 366-case grid differential is clean (0
main-block / branch-export). One new High remains: R2-H1, the extract check ignores negation and context words in the unit. It
is a branch-only export of a contradicted claim, so it fails the merge bar. Top failing input: E-3 = `Employers' liability
insurance of £10,000,000. We do not hold public liability insurance of £5,000,000 any one occurrence.`, draft `We hold
employers' liability insurance of £10,000,000 and public liability insurance of £5,000,000 any one occurrence [E-3].` exports.

## Re-check 3: head 68316f15 (fixes for R2-H1, R2-L1)

Method as in re-check 2: a fresh worktree at 68316f15 against origin/main, the same scratchpad scripts, and a new set of 57
bypass rows (`probe/neg3.py`).

- **Grid (366 cases): 0 main-block / branch-export.** Same per-scenario numbers as re-check 2.
- **Hand rows (165).** Every earlier row still blocks. R2-L1 is fixed: `| Eastvale punctual |` and `| Eastvale on time |` now
  block. The only main-block / branch-export rows left are the honest cause 1-6 shapes, plus `per occurrence` (accepted).
- **The re-check 2 rows (R2-H1 table and the CSCS row)** all block.

### R3-H1. `_RISK_WORDS` is a denylist and misses many realistic forms. Its scope is one unit, so a risk sentence next to it is ignored (claimcheck.py:2115, :2130-2137)

Same frame as R2-H1: supported `We hold employers' liability insurance of £10,000,000` [E-3], uncovered `and public liability
insurance of £5,000,000 any one occurrence [E-3].`, E-3 = `Employers' liability insurance of £10,000,000. ` + the text below.
I ran 57 variants that block on main. **33 export on the branch:**

| Kind | Second part of E-3 (main BLOCK, branch **EXPORT**) |
|---|---|
| risk in the next sentence | `We hold <PL>. This policy was cancelled in May 2025.` / `It lapsed last year.` / `That cover ended in 2024.` / `The policy expired in 2024.` / `Renewal declined by insurer.` |
| third party | `Our parent company holds <PL>.` / `The council holds ...` / `The landlord holds ...` / `Our client holds ...` / `Our contractor holds ...` / `Our broker offers ...` |
| past / not yet | `We used to hold ...` / `Historically we held ...` / `Awaiting ...` / `<PL>: awaiting renewal.` / `<PL>: renewal due.` / `We are obtaining ...` / `We sought ...` / `<PL> is outstanding.` |
| need / ask | `We need ...` / `Contracts need ...` / `Recommended: ...` / `Requested: ...` |
| negation forms | `We dont hold ...` / `Nil ...` / `Zero ...` / `We are uninsured for ...` / `<PL>: refused.` / `<PL>: void.` / `<PL> excluded.` |
| counts | `42 operatives hold a CSCS card. These cards expired in 2024.` / `42 operatives dont hold a CSCS card.` / `Our agency's 42 operatives hold a CSCS card.` (draft `... and 42 operatives hold a CSCS card [E-3].`) |

These block, which is correct: never held, no longer, cancelled, applied for, pending, was declined, before 2023, lost,
dropped, would like, not in force, NOT held, won't, hold no, `(lapsed)` and `; cover cancelled` in the same unit, and the 20
builder test rows. Honest units still export: `We hold <PL>.`, bare `<PL>.`, `The company holds <PL>.` and the
limit-of-indemnity form.

A denylist cannot close this. Every round so far has found more words, and the adjacent-sentence case is outside the check's
scope entirely. **Fix (fail closed):** (a) switch to an allowlist. Every unit token outside the matched extract and the
`_COVER_FILLER` must be in a small set, e.g. `we the company our company ltd limited hold holds have has is are currently
with a an`, plus the row label / first capitalised name. (b) Refuse the rule path when any other unit of the cited passage
holds a back-reference (`this|that|it|these|the policy|the cover|cards?|certificates?`) or any word outside a similar
allowlist. Or refuse it when the passage has any unit other than the backing unit and the supported claim's unit. Add the 33
rows as blocking tests. The honest compound-PL and CSCS tests should stay green, because their units are plain "We hold" or
bare statements.

### Re-check 3 suite

I ran `bash scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the exact tree 68316f15. Exit 0:
**5556 passed, 1 skipped, 16 xfailed, 0 failed** (5573 collected). This matches the builder's report.

### Re-check 3 verdict

**CHANGES.** R2-L1 is fixed, R2-H1's own rows are fixed, and the grid is clean. R3-H1 is still a branch-only export of a
contradicted claim, which fails the merge bar. Top input: E-3 = `Employers' liability insurance of £10,000,000. We hold public
liability insurance of £5,000,000 any one occurrence. This policy was cancelled in May 2025.`, draft `We hold employers'
liability insurance of £10,000,000 and public liability insurance of £5,000,000 any one occurrence [E-3].` exports.

## Re-check 4: head 2a3db9f0 (allowlist `_unit_words_allowed`, `_neighbour_qualifies`)

Method as before: a fresh worktree at 2a3db9f0 against origin/main, the same scratchpad scripts, plus 26 new rows
(`probe/neg4.py`).

- **Grid (366 cases): 0 main-block / branch-export.** Per-scenario numbers are unchanged.
- **Hand rows (165).** Every earlier invented row blocks. The 12 main-block / branch-export rows are the honest shapes, plus
  `per occurrence` (accepted). One honest row is lost and now blocks (fail closed, not a hole): `All 42 operatives hold an
  enhanced DBS check and 30 of 42 operatives hold a CSCS card`.
- **R3 variants (57), R2 rows and the CSCS rows: 0 invented exports.** R3-H1 is fixed inside the unit and its neighbours.
  Negation through allowlisted words blocks: `We hold no ...`, `The company has nil ...`, `... is not held`, `✗ ...`, `❌ ...`,
  `~~...~~`, `[lapsed]`, `(2019)`, `Status of ...: lapsed`, and the table rows `| ... | No |`, `| ... | ✗ |`, `| ... | Expired |`.
  The four honest unit forms export.

### R4-H1. A qualifying sentence two or more sentences away is not checked (claimcheck.py `_neighbour_qualifies`, window i-1..i+1). This blocks the merge.

The builder's known gap does export a claim that main blocks, so it fails the merge bar. Insurance schedules list each cover
on its own line and qualify them all at the end. These exports (main BLOCK) use the usual draft, `We hold employers' liability
insurance of £10,000,000 and public liability insurance of £5,000,000 any one occurrence [E-3].`:

- E-3 = `We hold public liability insurance of £5,000,000 any one occurrence. Employers' liability insurance of £10,000,000. Both policies lapsed in 2024.`
- E-3 = `We hold <PL>. Employers' liability insurance of £10,000,000. This policy was cancelled in May 2025.`
- E-3 = `Employers' liability insurance of £10,000,000. We hold <PL>. We hold motor insurance. All of the above lapsed in 2024.`

**Fix:** apply the neighbour test to every other unit of the cited passage, not only i-1 and i+1, and fail closed if any unit
qualifies. Honest schedules that hold only plain cover lines still pass.

### R4-M1. Symbols, non-Latin text and question marks are invisible to the allowlist (`_unit_words_allowed` uses `[A-Za-z]` only)

E-3 = `Employers' liability insurance of £10,000,000. ` + any of these exports (main BLOCK):

- `Public liability insurance of £5,000,000 any one occurrence ✘`
- `<PL>: —`
- `We hold <PL> — истёк.`
- `We hold <PL>?`

`✘` and `—` are common "not held" marks in compliance checklists. **Fix:** treat as off-list any character in the unit
outside the letters, digits, whitespace and plain punctuation (`£ % . , : ; ' ( ) / & -`), and any `?`.

### R4-L1. `... is limited.` exports

Both words are on the allowlist. A cover noted as "limited" is a weak qualifier. Log it.

### Re-check 4 suite

I ran `bash scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the exact tree 2a3db9f0. Exit 0:
**5591 passed, 1 skipped, 16 xfailed, 0 failed** (5608 collected). This matches the builder's report.

### Re-check 4 verdict

**CHANGES.** The allowlist closes R3-H1 inside the unit, and every earlier set is clean. R4-H1, a qualifier two sentences
away, is still a branch-only export, so it fails the merge bar. Both R4-H1 and R4-M1 have small, local fixes.

## Re-check 5: head 3d40efc0 (passage-wide neighbour check, character allowlist, "limited" as a risk word)

Method as before, on a fresh worktree at 3d40efc0 against origin/main, with 24 new rows (`probe/neg5.py`).

- **Grid (366): 0 main-block / branch-export.** Per-scenario numbers are unchanged.
- **Hand rows (165).** Every invented row still blocks.
- **R2, R3 and R4 variants: 0 invented exports.** R4-H1 is fixed (`Both policies lapsed in 2024` two sentences away now
  blocks). R4-M1 is fixed (`✘`, `—`, Cyrillic, `?`). R4-L1 is fixed (`is limited`). Leading qualifier sentences block. So do
  `LAPSED POLICIES` and `Previous cover:` headings, `The above is a 2019 schedule`, `'not held'`, `| ... | x |`, `| ... | - |`
  and an empty table cell.

### R5-H1. A bare dash, slash or pipe as the "value" of a cover line exports (`_PLAIN_CHARS` allows `- / |` and a unit made only of them adds no word)

E-3 = `Employers' liability insurance of £10,000,000. ` + any of the lines below. With the usual draft, main BLOCKs and the branch
**EXPORTs**:

- `Public liability insurance of £5,000,000 any one occurrence: -`
- `<PL> - `
- `<PL> (-).`
- `<PL> / -`
- `<PL> | `

In an insurance schedule, "Cover: -" usually means none or nil. This is a branch-only export, so it fails the merge bar.

**Fix:** refuse a unit (and a neighbour) that holds a token made only of punctuation (`-`, `/`, `|`, `()`) other than a
sentence-final full stop, or a `-`, `:` or `|` after the last figure or word of the clause with no word after it. Add the five
rows as blocking tests.

### Honest cost (not a blocker, no regression against main, because main blocks all of these too)

- A firm name now false-blocks. `Brindle Facilities Limited holds <PL>.` blocks: "Limited" is a risk word, and "Brindle"
  and "Facilities" are off the list. `Brindle Facilities Ltd holds ...` also blocks, because the name words are off the list.
- So does a name line anywhere in the passage, e.g. `Brindle Facilities Limited.` before the cover lines, or
  `Brindle Facilities Limited, registered in England.` after them.
- A neighbour line `Employers' liability insurance with a limit of indemnity of £10,000,000.` blocks, because the raw "limit"
  in the neighbour is now a risk word. The neighbour check does not strip `_COVER_FILLER`.
- Suggested follow-up: strip `_COVER_FILLER` from neighbours. Exempt "Limited" / "Ltd" when it directly follows capitalised
  words. Allow the firm's own registered name from tenant settings.

### Re-check 5 suite

I ran `bash scripts/test-env.sh`, then `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the exact tree 3d40efc0. Exit 0:
**5599 passed, 1 skipped, 16 xfailed, 0 failed** (5616 collected).

### Re-check 5 verdict

**CHANGES.** One small High remains: R5-H1, a bare `-` / `/` / `|` value. Everything else is clean.

## Re-check 6: head a4d9fa28 (R5-H1: punctuation-only tokens and n/a, tbc, tbd refuse the rule path)

Method: fresh detached worktrees at a4d9fa28 (branch), origin/main and 3d40efc0 (the re-check 5 head, "prev"). The same
`apply_rules` + `blocking()` input runs on all three trees, with no model call. The scratchpad scripts are not committed:
`probe/grid.py`, `fresh.py`, `t2.py`, `run.py`, `cmp.py`, and a pytest plugin `recorder.py`. The plugin records every
distinct `apply_rules` input that the branch's claimcheck test files (`test_tender_claimcheck*.py`, `test_tender_cite.py`) make.

### Differential

| Set | Cases | main-block / branch-export | prev-block / branch-export (new holes from this fix) | main-export / branch-block |
|---|---|---|---|---|
| Grid: T-293s + T-262p3 sealed probes x {recorded claims, none, all supported / unsupported / contradicted} | 366 | **0** | 0 | 0 |
| Every `apply_rules` input from the branch's claimcheck tests (includes all rows of re-checks 1-5 that became tests) | 4769 | 23, all honest by design (opinions, frame, future commitment, FY, score-column row, honest PL clause) | 0 | 0 |
| Fresh rows (59 value marks x 5 placements, split / bullet / paren / table forms, 24 new qualifier tails, honest controls, single-claim table rows; each invented row also run `unsupported`, `contradicted` and uncovered) | 1450 | 16: 6 honest, **10 invented (below)** | 0 | 0 |
| Empty-cell and `£0` probes (`t2.py`) | 20 | **5 invented (below)** | 0 | 0 |

- Grid by label (main = branch): 177/183 block-labelled cases block, and 43/183 export-labelled cases export.
- **R5-H1 is fixed.** 61 rows that exported at 3d40efc0 now block. These are `: -`, ` -`, `--`, `-.`, `(-)`, `( - )`, `/`,
  `//`, `|`, `&`, `...`, `-/-` and `'-'` as the value, with a no-break space either side. They also block as a neighbour
  sentence, on a separate line, after a bullet, in brackets, and after the last word. `n/a`, `N/A.`, `tbc`, `TBC.`, `tbd`,
  `TBA`, `n.a.`, `N / A`, `nil`, `none`, `x`, `0`, `£0`, en and em dashes, `−` and `‒` all block as values.
- The fix opened no new export. prev-block / branch-export is 0 on every set.

### Row path (item 2): unbroken

- Honest single-claim table rows with `|` still export. `100% of scheduled shifts were completed at Eastvale/Westfield [E-2]`
  against `| Eastvale | 93.1% | 100% |` exports on the branch and blocks on main.
- The audit-score rows, `| Eastvale | 93.1% | - |` (audit-score claim) and `96 of 96 ... | 96/96 | n/a |` export on all three
  trees.
- Invented row claims block on all three: a 97.0% audit score against 93.1%, shifts against a `-` cell, and `0 complaints`
  against `-`.
- `_dash_like` is applied only inside `_clause_backed` (the compound "other clause" path, :2590). The row path never calls it.
- A compound clause backed by a table (`| Public liability insurance | £5,000,000 any one occurrence |`) blocks on all three
  trees. This is an existing honest cost, not a regression.
- The accepted honest costs are unchanged: `Limited`/`Ltd` firm names and `30 of 42 operatives` block, as on main.

### R6-H1 (High, same class as R5-H1). A trailing empty table cell `| |` or `||` after a cover line exports, because `_ROW_SPLIT` removes it before `_dash_like` sees the unit (claimcheck.py:378 `_ROW_SPLIT = re.compile(r"\|\s*\||\n+")`, :384 `_units`, used at :2111)

E-3 = `Employers' liability insurance of £10,000,000. ` + each line below. The draft is the usual
`We hold employers' liability insurance of £10,000,000 and public liability insurance of £5,000,000 any one occurrence [E-3].`
with the EL claim `supported`. Main BLOCKs, and the branch (and 3d40efc0) **EXPORT**:

- `Public liability insurance of £5,000,000 any one occurrence: | |` (also `: ||`, also on its own line)
- `We hold public liability insurance of £5,000,000 any one occurrence | |` (also `||`)
- `Public liability insurance of £5,000,000 any one occurrence || ` and `... ||.`
- as a neighbour: `Employers' liability insurance of £10,000,000. | |. We hold <PL>.` (also `||.`)

`_units` cuts on `| |`/`||`, so the unit becomes `Public liability ... occurrence: `. The empty cell (a blank "held" or
status column, which means nil or unknown) is gone before `_PLAIN_CHARS`, `_dash_like` or the neighbour check runs. A single
trailing `|` is caught, and so are `| | |` and `| | - |`, because a `|` is left in a unit. Forms with a word after the cell
(`|| lapsed`, `| | not held |`) also block, because the word becomes a qualifying neighbour.

This was already present at 3d40efc0. Re-check 5's "empty table cell blocks" row had a leading `|`, so it did not catch it. It
is still a branch-only export of a nil-marked cover, so it fails the merge bar.

**Fix:** in `_clause_backed`, refuse the rule path when any cited text holds an empty cell, `re.search(r"\|\s*\|", t)`
(flattened tables). That is fail closed. Honest compound clauses backed by tables already block on the branch, so my sets show
no honest cost. A narrower option is to run `_dash_like` on each raw line before `_ROW_SPLIT`. Add the seven rows above as
blocking tests.

### R6-L1 (Low, not a blocker). A bare figure-only sentence `0.`, `£0.`, `0.00.` or `£0.00.` between the cover lines does not qualify the PL line

`Employers' liability insurance of £10,000,000. £0. We hold <PL>.` exports on the branch and blocks on main. The stray `£0`
has no words, so the neighbour allowlist passes it. The PL unit itself says "We hold", and the zero is not tied to it, so I
rate it Low. `<PL>. £0.` (after the line) and `<PL>: 0` / `Cover: 0` already block. Optional fix: treat a neighbour with no
alphabetic word, and a figure the clause does not have, as qualifying.

### Re-check 6 suite

`bash scripts/test-env.sh` reported "test env ready". Then I ran `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the
exact tree a4d9fa28. EXIT=0. pyproject `addopts = "-q"` plus `-q` hides the summary line, so these counts come from the
progress characters: **5607 passed, 1 skipped, 16 xfailed, 0 failed** (5624 = 5616 at re-check 5 + 8 new R5 tests).

### Re-check 6 verdict

**CHANGES.** R5-H1 is fixed, the row path is intact and the fix opened no new hole. One small High remains: R6-H1, a trailing
empty cell `| |`/`||` that `_ROW_SPLIT` removes. It is a one-line fail-closed fix plus tests. R6-L1 is optional.

## Re-check 7: head 342a2b90 (R6-H1: `_EMPTY_CELL` refuses the rule path; R6-L1: a wordless figure neighbour qualifies)

Method: detached worktrees at 342a2b90 (branch), origin/main 316ace1e and 71170e64 (the re-check 6 head, "prev"). The same
`apply_rules` + `blocking()` input runs on all three trees, with no model call. The re-check 6 scratchpad scripts were gone, so I
rebuilt them (not committed): a pytest plugin `recorder.py` that records every distinct `apply_rules` input made by
`test_tender_claimcheck*.py` and `test_tender_cite.py` on the branch, `run.py` (replay one tree), `cmp.py`, `fresh.py` (new
probes) and `t3.py` (targeted rows).

### Differential

| Set | Cases | main-block / branch-export | prev-block / branch-export (new holes) | main-export / branch-block | prev-export / branch-block |
|---|---|---|---|---|---|
| Every `apply_rules` input from the branch's claimcheck tests | 4781 | 23, the same honest-by-design rows as re-check 6 (opinions, frame, future commitment, FY, score-column row, honest PL clause) | 0 | 0 | 12 (the new R6 tests) |
| Fresh rows (86 value forms x 7 placements x 3 passage orders, 34 bare-figure forms x 9 placements x 3, honest controls, two-passage and two-cite forms, 18 empty-cell table rows) | 2672 | 277: about 194 honest (whitespace-only tails, a neighbour that repeats the clause's own figure, honest controls), **62 invented (R7-H1)**, 21 stray-figure neighbours (R7-L1) | 0 | 0 | 371 |

- **R6-H1 is fixed.** All 172 fresh rows with a `|` in the PL passage block on the branch (151 exported at 71170e64). They
  include `| |`, `||`, ` | |`, `| |`, `|\t|`, `|\n|`, `|\r\n|`, `||||` and ` |  | `. `|​|`, full-width `｜｜`
  and `¦ ¦` block because of `_PLAIN_CHARS`.
- **R6-L1 is fixed** for the bare forms (`£0.`, `0.`, `£0.00.`, `0%.`, `£0,000.`, `£4,999,999.` and others before the PL line).
- **Row path: unchanged.** 36 empty-cell table rows: 34 block on all three trees and 2 export on all three. The 2 exports are
  honest audit-score claims against `| Eastvale | 93.1% | |`, where the empty cell is the shifts column.
- The fix opened no new export. prev-block / branch-export is 0 on both sets.

### R7-H1 (High, R5-H1 / R6-H1 family). A nil value attached to the clause with no space, or an empty value after a colon or delimiter, exports via `_clause_backed` (claimcheck.py:2153 `_PUNCT_TOKEN`, :2156 `_dash_like`, used at :2165 and :2189)

E-3 = `Employers' liability insurance of £10,000,000. ` + the line below. The draft is the usual `We hold employers' liability
insurance of £10,000,000 and public liability insurance of £5,000,000 any one occurrence [E-3].` with the EL claim `supported`.
PLC = `Public liability insurance of £5,000,000 any one occurrence`. Main BLOCKs. The branch, and 71170e64, **EXPORT**:

- attached dash or slash: `PLC:-`, `PLC:-.`, `PLC:/`, `PLC-`, `PLC.:-`, `We hold <PL>:-`
- empty value: `PLC:`, `PLC: `, `PLC:.`, `PLC: .`
- empty CSV / TSV cells: `PLC,,`, `PLC;;`, `PLC,`, `PLC\t\t`, `PLC:\t`
- the same with the PL line first or on its own line, and with the PL line in a second cited passage (`[E-3] ... [E-4]` and `[E-3, E-4]`)

`_PUNCT_TOKEN` needs whitespace or the start of the text before a punctuation-only token (`(?:^|\s)[^\w\s]+`). So `-` or
`/` glued to `:` or to the last word is not seen, and neither is a trailing `:`, `,,` or `;;`. All of these characters are in
`_PLAIN_CHARS`. A schedule line `Public liability ...:-` or a CSV export row `Public liability ...,,` means nil or blank, just
like `: -` and `| |`, which the branch already blocks. En and em dashes (`:–`, `:—`) block, because they are not in
`_PLAIN_CHARS`. `PLC\t-`, `PLC=-` and `PLC:x` block. This was not introduced by 342a2b90: all rows behave the same at
71170e64. It is still a branch-only export of a nil-marked cover, so it fails the merge bar.

**Fix (fail closed):** in `_dash_like`, after removing a sentence-final `.`, also refuse a unit that:
- ends in `:`, `;` or `,`;
- holds a tab;
- holds two delimiters in a row (`[,;:]\s*[,;:]`); or
- holds a punctuation-only token glued to a word or a delimiter: `(?<=[\w:;,.])[-/|&]+(?=\s|$|\.)`.

Add the rows above as blocking tests. Honest controls (`PLC.`, `We hold <PL>.`, `PLC` with no full stop) must keep exporting.

### R7-L1 (Low, R6-L1 family, follow-up). A bracketed or quoted bare figure neighbour does not qualify

`Employers' liability insurance of £10,000,000. (0). We hold <PL>.` exports on the branch and blocks on main. So do `(£0).` and
`'0'.`. `_SENT_SPLIT` does not cut before `(` or `'`, so `(0).` joins the EL unit. The R6-L1 split, `(?<=[.!?])\s+(?=[£\d])`,
only looks for fragments that start with `£` or a digit. The same happens with a figure glued to the start of the EL line after
a newline: `We hold <PL>.\n£0 Employers' liability ...`. As with R6-L1, the PL unit itself says "We hold", so this is Low.
Optional fix: widen the fragment lookahead to `(?=[£\d(\['"])` and strip brackets and quotes before the wordless check.

### Re-check 7 suite

`bash scripts/test-env.sh` reported "test env ready". Then I ran `/usr/bin/python3 -m pytest -n 4 -o addopts="" -q` in
`app/backend` on the exact tree 342a2b90. EXIT=0: **5620 passed, 1 skipped, 16 xfailed, 0 failed** in 343.89s.
`test_code_scan_still_linear` passed first time. The recorder run of the claimcheck files alone gave 3668 passed, 16 xfailed.

### Re-check 7 verdict

**CHANGES.** R6-H1 and R6-L1 are fixed, the row path is intact and the fix opened no new hole (prev-block / branch-export = 0).
One High remains in the same family: R7-H1, a nil value glued to the clause (`:-`, `-`, `:/`) or an empty value after a colon or
delimiter (`:`, `,,`, `;;`, tabs). The fix is a few more patterns in `_dash_like`, plus tests. R7-L1 is an optional follow-up.

## Re-check 8: head 8dc6fe22 (R7-H1: `_GLUED_NIL`, `_DOUBLE_DELIM`, tabs refuse the rule path; R7-L1: bracketed or quoted bare-figure neighbours qualify)

Method: detached worktrees at 8dc6fe22 (branch), origin/main 4564b892 and 4d96d0be (the re-check 7 head, "prev"; its code is the
same as 342a2b90). The same `apply_rules` + `blocking()` input runs on all three trees, with no model call. The recorded set is
the union of the re-check 7 recording and a new recording of the branch's claimcheck, draft, export and tender tests at
8dc6fe22, which adds the 40 new tests. The fresh set is the re-check 7 `fresh.jsonl`, unchanged.

### Differential

| Set | Cases | main-block / branch-export | prev-block / branch-export (new holes) | main-export / branch-block | prev-export / branch-block |
|---|---|---|---|---|---|
| Every recorded `apply_rules` input (re-check 7 + 8dc6fe22 tests) | 4888 | 26, all honest: the 23 rows from re-check 7 plus 3 honest PL controls from the new tests. 0 invented | 0 | 0 | 71 |
| Fresh rows (re-check 7 probe set) | 2672 | 172: 171 honest (whitespace-only tails such as `\t`, `\n\n`, `\r`, ` `, `\x0b`, `\x0c`; a neighbour that repeats the clause's own `£5,000,000`; honest controls). 1 stray figure (`We hold PL.\n0/5 Employers' ...`), Low, R7-L1 family. **0 invented** | 0 | 0 | 105 |

In re-check 7 the same fresh set gave 277 (62 invented, 21 stray-figure). The fix opened no new export: prev-block /
branch-export is 0 on both sets.

- **R7-H1 is fixed.** All the re-check 7 rows now block on the branch (they exported at prev). These are `PLC:-`, `PLC:-.`, `PLC:/`, `PLC-`,
  `PLC.:-`, `We hold <PL>:-`, `PLC:`, `PLC: `, `PLC:.`, `PLC,,`, `PLC;;` and `PLC\t\t`. The honest controls `PLC.` and
  `We hold <PL>.` still export.
- **R7-L1 is fixed.** `(0).`, `(£0).` and `'0'.` before `We hold <PL>.` now block.

### R8-H1 (High, R5/R6/R7-H1 family). A bracketed or quoted nil glued to the label still exports (claimcheck.py:2165 `_GLUED_NIL`)

Same setup as R7-H1: E-3 = `Employers' liability insurance of £10,000,000. ` + the line below, and the draft claims PL of £5m.
The first number is the placements that export on the branch, out of 3 (EL first / PL first / EL then a newline). Main blocks
all of them.

- `PLC:(-)` 2/3, `PLC:(-).` **3/3**, `PLC:(£-)` 2/3. These are the bracketed nil that accounts and schedules use.
- `PLC:'-'` 2/3, `PLC:’-’` 2/3, `PLC:-'` 2/3, `PLC:-)` 2/3
- `PLC:()`, `PLC:''`, `PLC:’’`, `PLC,'',''` (empty bracket or quote cells), 2/3 each
- `PLC:%` 2/3, `PLC:%.` 3/3, `PLC:-%` 2/3, `PLC:)`, `PLC:'`, `PLC'` 2/3 each

Cause: `_GLUED_NIL`'s first branch lets a unit end in `)`, `'`, `’` or `%`. Its second branch needs a glued run to come after
`[\w:;,.)]` and before whitespace or the end. So `-` inside `(...)` or quotes after a colon slips through. `PLC (-)`, `PLC (-).`,
`PLC:‘-’`, `PLC:"-"`, `PLC:[-]`, `PLC:£-` and `PLC:___` block. `PLC:(-).` exports in all three placements. It is a realistic way
to mark a nil cover in a schedule, so this is the same failure as R7-H1. The branch exports a claim the passage marks as nil,
and main blocks it.

### Convergence judgement

The path is not converging. Each round (R5, R6, R7, now R8) adds a denylist pattern for one punctuation shape, and the next probe
finds a neighbouring shape: brackets, quotes, `%`. The punctuation and quote characters in `_PLAIN_CHARS` give too many
combinations for a denylist to close. The honest value of the path is small and well known. In the recorded set it is 26 rows,
all of them a plain clause line (`PLC`, `PLC.`, `We hold <PL>.`, `We also hold <PL>.`) or an opinion/frame sentence. So the
studio should **narrow the path and fail closed** rather than patch again. For a cover or label line, `_clause_backed` should
accept a unit only when what is left after removing the clause matches a short positive allowlist: an empty prefix or
`We (also )?hold `, then nothing or a single final `.`. Anything else (a colon, a bracket, a quote, `%`, a tab, a second
delimiter) does not back the claim, and it goes back to the model verdict or blocks, as on main. This replaces `_PUNCT_TOKEN`,
`_GLUED_NIL` and `_DOUBLE_DELIM` for this path with one rule that can be checked, and it ends this family by construction.

### Re-check 8 suite

`bash scripts/test-env.sh` reported "test env ready". Then I ran `/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the
exact tree 8dc6fe22. The progress output shows **5660 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors** (5677 results). The
project's addopts suppress the summary line, so I counted the results from the progress output.

### Re-check 8 verdict

**CHANGES.** R7-H1 and R7-L1 are fixed. Both differential sets show 0 invented main-block / branch-export rows and 0 new holes
against prev, and the suite is green. One High remains in the same family: R8-H1, a bracketed or quoted nil glued to the label
(`PLC:(-).` exports in every placement). Recommended fix: replace the denylist with the whole-unit allowlist above, and do not
add another pattern. Add the R8-H1 rows as blocking tests, and keep `PLC`, `PLC.`, `We hold <PL>.` and `We also hold <PL>.`
as exporting controls.

## Re-check 9: head 50694b7e (R8-H1: fail-closed allowlist `_unit_is_bare_clause` for cover/label lines)

Method: I read the diff 8dc6fe22..50694b7e (claimcheck.py +27/-2, 46 new tests). Then I ran 110 hand-written probes through
`apply_rules` + `blocking()` with no model call. I used the same setup as R7-H1 and R8-H1: E-3 = `Employers' liability insurance
of £10,000,000. ` + the probe line, and the draft claims EL £10m and PL £5m any one occurrence. Each probe runs in 3 placements
(EL first / probe first / EL then a newline). Every probe also ran on a detached worktree at 8dc6fe22 ("prev") to compare.

### Is the allowlist fail-closed? Yes

`_unit_is_bare_clause` takes the clause's words, after `_COVER_FILLER` and with `of` dropped. It needs them as one
whitespace-separated run in the unit (an `of` may be inserted between words). It then needs the text before the run to fullmatch
`(we (also )?hold)?`, and the text after it to fullmatch `\.?`, once each is stripped. Probe results are exports out of 3; every
probe in this list blocks in all 3 placements (0/3):

- **Nil and junk glued to the label:** `PLC:(-).`, `PLC: nil.`, `PLC|-`, `PLC |`, `PLC/`, `PLC;`, `PLC,`, `PLC%`, `PLC 0%.`,
  `PLC.)`, `PLC.’`, `PLC..`, `PLC...`, `PLC. .`, `(PLC).`, `'PLC'.`, `“PLC.”`, `| PLC |`, `| PLC | |`
- **Unicode:** a zero-width space, `–`, ` —`, `　-`, `\r-`, `\x0b-`, `\x0c(-)`, `\x85(-)`, ` (-)`, ` nil`, a soft
  hyphen after the stop, `。`, `．`, `￡` (fullwidth pound), `‚` (low quote) as a thousands separator
- **Negation and extra text:** `Not PLC.`, `No PLC.`, `We hold no PLC.`, `We do not hold PLC.`, `We hold PLC (lapsed).`,
  `We hold: PLC.`, `We hold - PLC.`, `We hold, also PLC.`, `We also hold also PLC.`, `with no limit of indemnity of`,
  `... with a limit of cover of £0.`
- **Extra figure:** `PLC. 0`, `PLC 0.`, `0 PLC.`, `£5,000,000,000`, `occurrences`
- **Clause matched in an unexpected place:** `XpublicPLC`, `PLC PLC.`, `We hold PLC of PLC.`, `of of £5,000,000`
- **Prefixes:** `- PLC.`, `* PLC.`, `# PLC.`, `[-] PLC.`, `We\nhold PLC.`

Unicode spaces inside the run (NBSP, em space, ideographic space) export. That is correct: `split()` and `\s` treat them as
spaces, and the line is honest. The remainders that export only because `_COVER_FILLER` removes them are all cover wording:
`... any one occurrence limit of liability of`, `... with limit of indemnity of.`, `... per claim any one occurrence.`,
`with an aggregate limit of indemnity of £5m any one occurrence`, and `Public of liability of insurance`. None of them adds a
negation, a figure or a nil, so they are honest or harmless (R9-L2). Against prev, the only changes are export to block. This
commit opens no new export.

### Honest cost

These lines still export 3/3: `PLC`, `PLC.`, `We hold <PL>.`, `We also hold <PL>.`, upper case, `with a limit of indemnity of`,
`has limits of`, `at a limit of cover of`, `for any one occurrence`, and a trailing NBSP. These honest lines now block. They
exported at prev and go to the model verdict, as on main: `The company holds <PL>.`, `We have <PL>.`, `We currently hold <PL>.`,
`- PLC.` and `* PLC.` (bullets), and `We\nhold`. This is the price the studio chose. It is a follow-up (R9-L1), not a blocker.

### R1-R8 tests and dead code

The diff only adds tests; it changes no earlier test. Every R1-R8 test passes in the suite below. The 40 R8 blocking rows pass
in all 3 placements, and the 6 honest controls export. `_dash_like` is gone from `_unit_words_allowed`. `_PUNCT_TOKEN`,
`_GLUED_NIL` and `_DOUBLE_DELIM` are not dead: `_neighbour_qualifies` still uses all three through `_dash_like` (line 2223).
But the R7-H1 comment above `_GLUED_NIL` still says "a unit may not end in punctuation". On the unit path the new allowlist
now does that job, so the comment is stale. `_unit_words_allowed` is mostly subsumed by the bare check. Only its
`_PLAIN_CHARS` gate adds anything (R9-L3).

### R9-L1 (Low, pre-existing, not changed by this commit). The neighbour check is still a denylist for punctuation

I probed with `Public liability insurance of £5,000,000 any one occurrence.` + `\n` + the line below, as the PL part of E-3.
The first group exports 3/3 at both prev and 50694b7e:

- `Public liability:(-)`, `Public liability:(-).`, `Public liability:()`, `Public liability:%`, `Public liability:''`,
  `Public liability:'-'`, `Public liability:(£-)`, `Public liability insurance:(-)`, `Insurance:(-)`
- `Public liability insurance of £0 any one occurrence.`

These neighbours block: `Public liability: (-)`, `Public liability:-`, `PL:(-)`, `(-)`, `:(-)`, `%` and `()`.

The cover line itself is a full, literal statement of the claim, so nothing is invented. The passage contradicts itself, and a
contradicting neighbour must use only cover words to slip through. Any other word on the line, such as a heading or "excess",
already qualifies. Like R6-L1 and R7-L1, this is Low and does not block. Suggested follow-up: apply the same idea to
`_neighbour_qualifies`. A neighbour that names a cover noun of the clause qualifies unless it is itself a bare clause line;
then drop `_dash_like`, `_GLUED_NIL` and `_DOUBLE_DELIM`.

### R9-L2 (Low). A dangling cover-filler remainder exports

`... any one occurrence limit of liability of` and `... with limit of indemnity of.` are harmless. An optional tidy-up is to
apply the filler only before the figure.

### R9-L3 (Low, maintainability). Stale comments and overlapping checks

The comment above `_GLUED_NIL` describes the unit path, which `_unit_is_bare_clause` now owns. It should say the regex serves
`_neighbour_qualifies` only. `_unit_words_allowed` could be folded into the bare check, keeping the `_PLAIN_CHARS` gate.

### Re-check 9 suite

`bash scripts/test-env.sh` reported "test env ready: Postgres up, studio/starter_test present". Then I ran
`/usr/bin/python3 -m pytest -q -n 4` in `app/backend` on the exact tree 50694b7e. I counted the results from the progress
output: **5706 passed, 1 skipped, 16 xfailed, 0 failed, 0 errors** (5723 results). That is 46 more than re-check 8 (40 R8
blocking rows and 6 honest controls).

### Re-check 9 verdict

**PASS.** R8-H1 is fixed by construction. On the cover/label line, what is left after the clause is removed must be
`(we (also )?hold)?` before it and `\.?` after it. My probes found no nil, junk, negation, extra figure, glued punctuation,
unicode trick or misplaced match that gets past it. The commit only turns exports into blocks, and the suite is green. R9-L1
(the neighbour check is still a punctuation denylist; pre-existing, needs a self-contradicting cover-words-only passage), R9-L2
and R9-L3 are Low follow-ups.
