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
