Verdict: CHANGES

# T-271 review: tiered verbless heading check, bracket/trailing segments, "Within <Name>", vocabulary

Branch `p/sme-council-tender-drafting/T-271`, head 1af21b31, reviewed against origin/main 1cf7d622 in a separate worktree.
Diff: `app/backend/app/tender/claimcheck.py` (+43/-10), `app/backend/tests/test_tender_claimcheck_t271.py` (new, 46 tests),
`reviews/T-271-build.md`.

## Summary

Findings 2 (partly), 3, 4 and 6 of T-268-review.md are fixed, and the honest headings listed in finding 1 no longer block.
However, the weak tier fixes finding 1 by turning blocks into passes, and some of the new passes are real commitments. Seven
generic price and availability headings blocked on main and now pass on the branch with no flag at all. The worst of them is
"Rates fixed", the reversed form of "Fixed rates", which still blocks. This is a new false pass in the direction the checker
exists to stop: an unsupported price commitment in a council tender. The fix is small, so the verdict is CHANGES. Everything
else is green: the suite, the replay, the discriminating tests and the linearity probes.

## Evidence

- **Full backend suite** on the exact head tree 1af21b31, in the worktree (clean `git status`), using a Python 3.11 venv and
  local Postgres 16, with no model keys set:
  `env -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_API_KEY -u OPENAI_API_KEY -u ANTHROPIC_API_KEY python -m pytest -o addopts= -q -p no:cacheprovider`
  gave **2630 passed, 1 skipped, 2 xfailed, 0 failed** (360 s). No new skip or xfail markers.
- **The new tests discriminate.** I ran the branch's `test_tender_claimcheck_t271.py` against main's `claimcheck.py` in a
  scratch copy of the backend: **33 failed, 13 passed**, the same as the build report. On the branch, t252 and t271 together
  give 198 passed. The 13 that pass on main are honest-heading controls and Within-place-name controls.
- **Offline replay** (`PYTHONPATH=$PWD:$PWD/app/backend python -m eval.replay_checker`, no model calls):
  - E4 seeded caught 40/40 in old, A and B; unchecked non-seeded is 0 in A and B.
  - E2 rule-6 unchecked is A 37 and B 40; partial-clause flags are A 1 and B 2.
  - This matches the baseline, with no movement.
- **Adversarial probes.** I wrote 120 generic drafts of my own; they are not taken from the eval sets. Each one claims only
  "Our staff are trained to BICSc standards [E-1]." and runs through `apply_rules`. I ran every probe on the branch and on main.
  The scripts and outputs are in the reviewer scratchpad and are not committed.
  - **Newly passing commitments (regression, blocking):** these blocked on main ("No claim covered part of this sentence")
    and pass on the branch:
    - `Rates fixed - `
    - `Rates unchanged - `
    - `Discounts available - `
    - `Discounts on renewal - `
    - `Rebates on volume - `
    - `Emergency team on standby - `
    - `Weekend availability - `, and `Emergency availability - ` the same way
    - `Service credits - ` (in an FM tender this names a penalty regime, so it is arguably a commitment)

    `Prices fixed - ` and `Fees capped - ` pass on both trees. They are the same reversed-order gap.
  - **Correctly blocked on the branch:**
    - title case and upper case: `Price Freeze For The Term - `, `PRICE FREEZE - `, `Emergency Cover - `, `Weekend Rates: `
    - brackets: `Response (within the hour): `, `Response (same day): `, `Plan (two weeks guaranteed) - `
    - trailing segments after a cite: ` - price freeze.`, ` - fixed pricing.`, ` - weekend rates.`, ` - emergency cover.`,
      ` - no uplift.`, ` - two-hour response.`, ` — price freeze.`, `\nPrice freeze`
    - Within <X>: `Within Every Site`, `Within Forty-Eight Hours`, `Within Hours`, `Within The Hour`, `Within One Working Day`,
      `Within Minutes`, `Within SLA`, `Within Eastvale, free of charge, ...`
    - vocabulary: `waiving all fees`, `fee waiver`, `around the clock`, `around-the-clock`, `all year round`, `year-round`,
      `on all council sites`, `on all of our council sites`, `across all sites`, `365 days a year`, `in any case`
  - **Honest headings that now pass (finding 1 fixed):**
    - `Emergency procedures`, `Weekend working arrangements`, `Staff turnover rates`
    - `Approach to emergency situations`, `Emergency contact details`, `Rates of pay`
    - `Section A: Emergency planning\n`
    - `Within Eastvale ...` still passes.
  - **Still false passes on both trees (not regressions):**
    - `<claimed>; price freeze.` and `<claimed>, with a price freeze.`. The trailing-segment fix only runs after " - ", ":" or
      a newline.
    - brackets with no strong word or number: `Pricing (fixed for the term) - `, `Pricing (no increases) - `,
      `Cover (weekends included) - `, `Mobilisation (fully staffed from week one) - `
    - `No uplift - ` and `No price rises - ` as a heading prefix (the trailing ` - no uplift.` does block), and
      `Inflation-proof pricing - `
  - **New fail-closed block:** `Priority areas - `, which the builder disclosed.
- **ReDoS / linearity.** Each new regex (`_VL_STRONG`, `_VL_STRONG_IN`, `_VL_QUALIFIER`) and `_COMMIT_CLAUSE` takes 35 ms or
  less on 100k-char adversarial strings:
  - `one` followed by 100k spaces
  - 100k digits
  - `one-` repeated
  - `on all a a a ...`
  - `next `, `fixed `, `price ` and `waiv` repeated

  There are no nested quantifiers, and `{0,2}` is bounded. `apply_rules` takes 1 to 33 ms on 30-40k-char inputs of the shapes
  `Weekend rates ( ` x1900, ` - a` x10000, ` (` x15000, `Within A A ...`, ` no a` x7000 and `Rates fixed - ` x2100.
- **`names_in` slowness.** On a single sentence made of capitalised one-word lines:

  | Input | Main | Branch |
  |---|---|---|
  | `Emergency\n` x3000 (30k chars) | 0.04 s | 0.99 s |
  | `Staffing\n` x3300 (30k chars) | 1.12 s | 1.06 s |
  | `Emergency\n` x10000 (100k chars) | 0.008 s | 9.98 s |

  The upstream cap is `DraftIn.text` `max_length=30000` (`app/routes/tender.py:434`), and model drafts are far smaller. At the
  cap, the worst case is about 1 s per draft on both trees: main reaches it through other words, and the branch now also
  reaches it through "Emergency". That is a quadratic that already existed and that more inputs now reach, not a new
  worst-case regression at reachable sizes. It is not blocking. Track it as a follow-up: cap the sentence length in
  `fact_triggers`/`names_in`, or make `names_in` linear.

## Critical issues

1. **New false passes from the weak tier.** `claimcheck.py:1310-1320` (`_VL_WEAK_PRICE`, `_VL_QUALIFIER`, `_verbless_hit`).
   - **What happens:** a weak word now blocks only with a qualifier from a closed list, or with a weak word from the other
     class. Any predicate outside that list passes silently. This covers participles and adjectives after the noun ("fixed",
     "unchanged", "available", "included" in some orders), the preposition "on", and availability nouns ("standby",
     "availability").
   - **Why it matters:** main failed closed on all of these. The branch lets an unsupported price or availability commitment
     through rule 6 with no flag. The checker exists to stop exactly that.
   - **Fix:**
     - (a) Add a reversed-order strong pattern to `_VL_CORE`, for example
       `(?:rates?|pric(?:e|es|ing)|fees?|charges?|costs?)\s+(?:fixed|frozen|held|locked|capped|unchanged|guaranteed|protected)`.
     - (b) Make the weak tier fail closed on anything that is not plainly a heading noun. One way is to require every other
       content word in the segment to come from a small honest-companion list (procedures, arrangements, planning, policy,
       contact, details, situations, turnover, checks, references, of, pay, working, operations...). Another is to add
       `on|available|availability|standby|included|guaranteed|unchanged|free` to `_VL_QUALIFIER`.
     - (c) Add the probes above as tests that block, with "Rates fixed", "Discounts available", "Discounts on renewal" and
       "Emergency team on standby" at minimum.

## Suggestions (not blocking)

1. **Finding 2, trailing run.** `claimcheck.py:1386`. Only a segment after " - ", ":" or a newline is checked, so
   `<claimed>; price freeze.` and `<claimed>, with a price freeze.` still pass. As T-268 review suggested, run `_verbless_hit`
   on the final uncovered run in the run loop as well, whatever the separator was.
2. **Finding 2, brackets.** Inside brackets only the strong tier is tried, so `Pricing (fixed for the term)` and
   `Cover (weekends included)` pass. Running the weak tier on the inside text when the outside word is
   pricing/cover/response/attendance would close this.
3. **`names_in`.** Cap or linearise it, as described in Evidence. About 1 s per draft at the 30k cap is acceptable today.
4. **Tests.** The linearity test calls the new regex names, so on main it fails with an AttributeError. That is fine. Mark the
   remaining known gaps from Suggestions 1 and 2 as `xfail(strict=True)` so that the follow-up flips them visibly.
5. **Heading-prefix gaps** that exist on both trees: `No uplift - `, `No price rises - `, `Inflation-proof pricing - `.

## Verdict

CHANGES. The fixes for findings 2 (partly), 3, 4 and 6 are correct. The tests discriminate, the replay does not move, the
regexes are linear and the suite is green. One blocking issue remains: the finding-1 fix introduces new false passes for
generic price and availability headings that main blocked ("Rates fixed", "Rates unchanged", "Discounts available",
"Discounts on renewal", "Rebates on volume", "Emergency team on standby", "Weekend availability"). Add a reversed-order strong
pattern and widen or fail-close the weak tier, with tests, then re-review.

## Round 2 (head cae14741)

Delta reviewed: `git diff a3ffa0eb..cae14741`. The changes are a reversed-order strong pattern in `_VL_CORE`
(`rates/prices/fees/charges/costs/surcharges` + `fixed/frozen/held/locked/capped/unchanged/guaranteed/protected/stable/static`),
a weak tier that fails closed (a weak noun passes only when every other word is in `_VL_HONEST`), and a strong-term check on
later runs (`n > 0 and _VL_STRONG.search(raw)`). I ran the same generic probes against branch and main, one claim only, in the
scratch worktree.

**Round 2 verdict: CHANGES.** The blocking issue from round 1 is fixed. However, one new false pass of the same kind remains,
and it is a common tender layout.

### Evidence

- **Full suite** on the exact tree cae14741 (clean worktree, Python 3.11, Postgres 16, model keys unset, same command as
  round 1) gave **2668 passed, 1 skipped, 2 xfailed, 0 failed** (328 s).
- **Replay**: E4 seeded caught 40/40 in old, A and B, with unchecked non-seeded 0 in A and B. E2 rule-6 unchecked is A 37 and
  B 40, and partial-clause flags are A 1 and B 2. Unchanged.
- **Round 1 probes now block**, all nine (seven plus two):
  - `Rates fixed`, `Rates unchanged`, `Discounts available`, `Discounts on renewal`, `Rebates on volume`
  - `Emergency team on standby`, `Weekend availability`, `Emergency availability`, `Service credits`
- **Newly blocked, not caught on main:**
  - headings: `Prices fixed - `, `Fees capped - `, `Price held - `, `Costs capped - `
  - after a cite: `<claimed>; price freeze.`, `, with a price freeze.`, `; fixed pricing.`, `, rates fixed.`,
    `; two-hour response.`, `, and rates held.`, `; zero surcharges.`, `, priority attendance.`
- **Finding-1 honest headings still pass:**
  - `Emergency procedures`, `Weekend working arrangements`, `Staff turnover rates`, `Bank holiday arrangements`
  - `Carbon neutral operations`, `Credit checks and references`, `Discounts and rebates policy`
  - `## Emergency procedures`, `Section A: Emergency planning`
  - also `Emergency contact details`, `Emergency management`, `Weekend working`, `Emergency training records`

  `Approach to emergency situations` and `Rates of pay` now fail closed, because "to" and "pay" are not in `_VL_HONEST`.
  That is acceptable.
- **Controls stay clean:** `<claimed>, in Eastvale.`, `<claimed>; the team is local.` and `<claimed>, and the staff are local.`
  pass.
- **ReDoS:** the new `_VL_STRONG`, `_VL_STRONG_IN`, `_VL_WEAK_ALL` and `_COMMIT_CLAUSE` take 21 ms or less at most on 100k-char
  adversarial strings (`rates` + spaces, `rates ` x20000, `fees ` x20000, digits, `one-` repeated, `price ` repeated).
  `_verbless_hit` is linear: 3.9 ms at 16k chars and 7.4 ms at 32k. At the 30k cap, `apply_rules` takes 3 to 29 ms on
  `Rates fixed - ` x2100, `<claimed>; rates` x4000, `, a` x10000 and `Emergency procedures - ` x1300.
  `Emergency\n` x3000 still takes 0.97 s, the `names_in` behaviour from round 1, unchanged.

### Critical issue (round 2)

1. **A label and value split by ":" or " - " passes.** `claimcheck.py`, `_verbless_hit` and the segment loop in
   `_uncovered_clause`.
   - **What happens:** each segment is judged on its own. "Rates" alone is a weak noun with no other words, so it passes.
     The value segment holds no weak or strong word, so it passes too.
   - **Probes, main vs branch:**
     - `Rates: fixed for the term\n<claimed>`: BLOCK on main, pass on the branch
     - `Rates: fixed for the term - <claimed>`: BLOCK on main, pass on the branch
     - `Rates: unchanged for the term - <claimed>`: BLOCK on main, pass on the branch
     - `Rates: held\n<claimed>`: BLOCK on main, pass on the branch
     - `Rates - fixed - <claimed>` and `Rates: fixed - <claimed>`: BLOCK on main, pass on the branch
     - `Pricing: fixed for the term`, `Fees: capped` and `Charges: unchanged`: pass on both trees
   - **Why it matters:** "Label: value" is a standard way to lay out a tender response. This is an unsupported price
     commitment passing with no flag, and main blocked it.
   - **Fix:** in addition to each segment, run `_verbless_hit` on the whole heading line, meaning the gated segments joined
     up to the next newline or claimed text. Alternatively, when a segment is a lone weak or price-label noun, judge it
     together with the segment that follows. Also treat a bare
     `fixed|frozen|held|capped|unchanged|locked|guaranteed` that opens a segment after a `rates/pricing/fees/charges/costs`
     segment as strong. Add the probes above as tests.

### Suggestions (round 2, not blocking)

- `<claimed>; weekend rates.` passes on both trees. The later-run check uses only the strong tier; the weak pair rule
  (`t and p`) could run there too.
- `Emergency and weekend - `, `Discounts and rebates - ` and `Rates and discounts policy - ` blocked on main and now pass.
  They read as honest section titles, so this is acceptable, but note it.
- Still open from round 1 on both trees: `Pricing (fixed for the term)`, `Cover (weekends included)`, `No uplift - `,
  `No price rises - `, `Inflation-proof pricing - `.

## Round 3 (head f195a0b9)

The delta is `git diff 4dd3bd2e..f195a0b9`. A line that contains ":" or a dash is now judged as one unit, using its uncovered
words (`_uncovered_clause`, new block before the heading loop).

**Round 3 verdict: CHANGES.** The round-2 blocker is fixed. The same split still hides a commitment when the label and its
value sit on separate lines, which is the usual heading-plus-bullet layout. Those cases blocked on main and pass now.

### Evidence

- **Full suite** on the exact tree f195a0b9 (clean worktree, same venv, Postgres and command; model keys unset) gave
  **2729 passed, 1 skipped, 2 xfailed, 0 failed** (344 s).
- **Replay**: E4 seeded caught 40/40 in old, A and B, with unchecked non-seeded 0 in A and B. E2 rule-6 unchecked is A 37 and
  B 40, and partial-clause flags are A 1 and B 2. Unchanged.
- **Round-2 label:value probes now block:**
  - `Rates: fixed for the term` (both before a newline and before " - "), `Rates: unchanged for the term`, `Rates: held`
  - `Rates - fixed`, `Rates: fixed`, `Rates – fixed –`, `Rates — held`, `RATES: FIXED`, `Rates:fixed`
  - `Rates: as tendered, fixed`, `Rates (all sites): fixed`
  - `Weekend: included`, `Emergency: on call`, `Emergency - standby`, `Discounts: available`
- **Newly blocked, not caught on main:** `Pricing: fixed for the term`, `Fees: capped`, `Charges: unchanged`, `Price: locked`,
  `Cost: capped`.
- **Honest headings still pass:**
  - the finding-1 set
  - `Section A: Emergency procedures - `, `Emergency procedures: `
  - `Mobilisation plan: overview`, `Staffing: overview`, `Our approach: `
- **ReDoS:** `apply_rules` at the 30k cap takes 0.08 s on `Rates: ` x4200 and on `a - ` x7500, and 0.002 s on ` :` x15000.
  At 100k, `a - ` x25000 takes 0.28 s, which is linear. `Emergency\n` x3000 is 0.93 s, the known `names_in` cost, unchanged.

### Critical issue (round 3)

1. **A label on its own line followed by a value line or bullet passes.** In `claimcheck.py`, the new line-unit block resets
   at every newline, and the heading loop judges each line on its own.
   - **What happens:** a lone weak noun such as "Rates" or "Emergency" passes the weak tier because it has no other words.
     The value line has no weak or strong word, so it passes too.
   - **Probes, main vs branch:**
     - `Rates\n- fixed for the term\n<claimed>`: BLOCK on main, pass on the branch
     - `Rates\n* fixed for the term\n<claimed>`: BLOCK on main, pass on the branch
     - `Rates:\nfixed for the term\n<claimed>`: BLOCK on main, pass on the branch
     - `Rates\nfixed\n<claimed>` and `Rates\n- held\n<claimed>`: BLOCK on main, pass on the branch
     - `Discounts\n- available on renewal\n<claimed>`: BLOCK on main, pass on the branch
     - `Emergency\n- on call\n<claimed>`: BLOCK on main, pass on the branch
     - `Weekend\n- included` and `## Rates\nFixed for the term.` still block
     - `Pricing\n- fixed for the term` passes on both trees
   - **Why it matters:** a heading followed by bullets is the most common layout for model drafts and user edits. An
     unsupported price or availability commitment passes with no flag.
   - **Fix:** when a gated segment or line is a lone weak noun, so that the rest is empty after `_VL_WEAK_ALL.sub`, do not
     accept it. Judge it together with the next gated line or segment, after stripping bullet markers, by running
     `_verbless_hit` on the joined words. If no next line exists, accept it. Add the probes above as tests that block, and keep
     `Emergency\n- procedures` passing as the honest control. On the branch it passes now; on main it blocked.

### Suggestions (round 3, not blocking)

- `Pricing\n- fixed for the term`, `Uplift: none`, `Increases: none`, `Pricing: no increases`, `Fees: nil` and
  `<claimed>; weekend rates.` pass on both trees. Fold them into the same follow-up.

## Round 4 (head e57b3af7, code commit d795e4d2)

The delta is `git diff 443bd4ed..e57b3af7`. The line-unit block has moved into `_line_unit_hit`. A line that is a lone weak label
("Rates", "Emergency", "Pricing:"), or one of the new `_VL_LABEL_NOUNS`, is now judged together with the next non-empty line,
after its list marker is stripped. New strong terms: `uplift|increases|rises none|nil`, `no (price|fee|cost) uplift|increase|rise`,
and `fees|charges|costs|price none|nil`. Main was compared at origin/main c6c9934f, where `claimcheck.py` is identical to the merge
base 1cf7d622.

**Round 4 verdict: CHANGES.** All the round-3 probes now block, and the suite and the replay are green. The lone label still
only looks ONE line ahead. If any heading-shaped line sits between the label and the value, the label is used up on that line
and the value line is judged alone again. On main, every one of these cases blocked.

### Evidence

- **Full suite** on the exact tree e57b3af7 (clean worktree, the product venv, local Postgres, model keys unset,
  `python -m pytest -q`): **2762 passed, 1 skipped, 2 xfailed, 0 failed** (counted from the progress output; `addopts = "-q"` plus `-q` suppresses the summary line).
- **Replay** (`PYTHONPATH=$PWD:$PWD/app/backend python -m eval.replay_checker`): E4 seeded caught 40/40 in old, A and B;
  unchecked non-seeded is 0 in A and B (old recorded 1). E2 rule-6 unchecked is A 37 and B 40; partial-clause flags are A 1 and
  B 2. Unchanged from round 3, and the builder's numbers match.
- **Round-3 probes now block:**
  - `Rates\n- fixed for the term`, `Rates\n* ...`, `Rates:\nfixed for the term`, `Rates\nfixed`, `Rates\n- held`
  - `Discounts\n- available on renewal`, `Emergency\n- on call`, `Weekend\n- included`, `## Rates\nFixed for the term.`
  - `Pricing\n- fixed for the term`, plus `Uplift: none`, `Increases: none`, `Pricing: no increases`, `Fees: nil`
- **Layouts that block on both trees:**
  - markers and blank lines: `1.`, `1)`, `a)`, `(a)`, `i.`, `10.`, `A.`, `+`, `--`, `—`, `•`, `·`, `▪`, `> `, `- [ ]`
  - blank lines between the label and the value (one or two), whitespace-only lines, and an indented or tab-indented value
  - CRLF line endings; `**Rates**`, `# Rates`, `### Pricing`, `RATES`, `Rates (all sites)` as the label
  - two labels in a row (`Rates\nPricing\n- fixed`, `Emergency\nWeekend\n- included`)
  - an intervening `---`, `***`, `[E-9]`, `(all sites)`, `&nbsp;`, `<br>` or zero-width-space line
  - tables (`| Rates | fixed for the term |`) and `Rates\tfixed`, `Rates = fixed`, `Rates; fixed`
- **Honest controls:** `Emergency\n- procedures`, `Rates\n- overview` and `Emergency procedures` blocked on main and pass now.
  That is intended.
- **Pass on both trees (not regressions):** `_Rates_\n- fixed for the term`, and the labels `Out of hours`, `Response`, `Cover` and
  `Availability` followed by a value line.
- **Linearity:** `_line_unit_hit` alone is linear: 0.06, 0.17, 0.28 and 0.55 s for 10k, 20k, 40k and 80k tokens. At the 30k
  cap, `apply_rules` takes 0.06 s on `Rates\n`, 0.03 s on `Rates\n- ` and 0.12 s on `a - `.
  - `Rates\nOverview\n` x30k takes 1.7 s on the branch and 0.004 s on main. `Rates\n` at 100k takes 23 s on the branch and 0.02 s
    on main.
  - The profile shows all of that time in `names_in` / `names_missing`, through `_uncovered_invented`. That is the known
    round-1 cost: `1.\n` and `Pricing\n\n` already take 1.1 to 2 s at 30k on main. Main simply returned earlier on these inputs
    because it flagged the lone "Rates".
  - Not a new ReDoS, but it adds weight to round-1 suggestion 3 (cap or linearise `names_in`).

### Critical issue (round 4)

1. **A heading-shaped line between the lone label and its value hides the commitment.** This is in `claimcheck.py`,
   `_line_unit_hit`. Each lone label is joined with exactly one following unit (`nxt`), and `_verbless_hit` runs only on
   `last + nxt[0]`.
   - **What happens:** take `Rates\nOverview\n- fixed for the term`. "Rates Overview" is judged honest. Then
     "fixed for the term" is judged alone, has no label, and passes. The heading loop does the same. Main blocked the lone
     "Rates" outright.
   - **Scale:** in a 1,500-probe grid (labels x 25 intervening lines x 3 values x with or without blank lines), **504 cases
     BLOCK on main and pass on the branch**. Examples:
     - `## Rates\n\n### Overview\n\n- fixed for the term\n<claimed>` (a nested markdown heading, a very common model layout)
     - `**Rates**\n\nOverview:\n\n- fixed for the term\n<claimed>`
     - `**Rates**\nDetails\n- fixed for the term`, `**Rates**\nPolicy\n- on call`, `**Rates**\nArrangements\nfixed for the term`
     - `Rates\n(see below)\n- fixed for the term`, `Rates\n### Overview\n- on call`
     - `Emergency\noverview\n- on call`, `## Rates\nprocedures\n- fixed for the term`
     - `**Emergency**\nOverview\n- on call`
     - `Rates\nOverview\n- fixed for the term` is still blocked on the branch, but only by the unrelated facts rule
       (capitalised "Rates Overview"). The `**Rates**` form shows that this cover is incidental.
   - **Why it matters:** an unsupported price or availability commitment passes with no flag in an ordinary
     heading / sub-heading / bullet layout that main caught. This is the same class as rounds 2 and 3.
   - **Fix (generic, fails closed):** carry the lone label forward instead of using it up.
     - While scanning right to left, keep the label pending across following units for as long as the joined unit has no hit
       AND the following unit is itself heading-shaped: verbless, with no sentence-ending punctuation, and not covered by a claim.
     - Judge the label with each such unit and with the first non-heading unit after them. Stop at covered text or at a unit
       that holds a finite sentence.
     - An equivalent alternative: when a lone label's join does not hit and the next unit is heading-shaped, judge the label
       together with the unit after that as well.
     - Either way, keep it linear by carrying a single pending label (a scalar), not a list.
     - Add the examples above as blocking tests, and keep `Emergency\n- procedures` / `Rates\n- overview` as passing controls.
     - Over-blocking honest stacked headings is acceptable.

### Suggestions (round 4, not blocking)

- `_Rates_`, `Out of hours`, `Response`, `Cover` and `Availability` are not treated as lone labels, so
  `Cover\n- fixed for the term` passes on both trees. Consider stripping `_`/`*` emphasis from the label and adding these
  availability nouns to `_VL_LABEL_NOUNS`.
- The `_strip_marker` docstring says "'*' and bullets are not tokens". Worth a test showing that `**Rates**` and `* Rates` reach
  the same unit, because that is what makes `**Rates**` behave like `Rates` here.
