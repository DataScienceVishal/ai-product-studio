# T-501 review: location nouns in honest leads (F-A, F-B)

Branch `p/sme-council-tender-drafting/T-501`, HEAD `188ac07c`, compared with main at `ce6bc379`.

**Verdict: CHANGES**

## Summary
The honest-lead fix works: `At DWP sites,`, `In the NHS and HMRC estate,` and `Across NHS and DWP sites,` now export when the evidence names the bodies. But the change also lets through a large set of invented **scope, count, possession and frequency** claims that blocked on main. Most of them come from adding the location nouns to `SCAFFOLD_WORDS`. That change applies to **every** short uncovered run, anywhere in a sentence, not just to leads. It is also not needed for the honest cases (see the mutation check below). The leak tests do not catch any of this, because every one of them already passes on main.

## Evidence
- Targeted tests (t501, t500, t494*, t292b), `/usr/bin/python3`: **377 passed, 3 xfailed, 0 failed** (34.1s).
- Probe: `probe.py` in the reviewer scratchpad ran 110 drafts against main (`/home/user/ai-product-studio`) and against the branch. The evidence is the t500 `_EV` plus "Sites include DWP, HMRC and NHS premises. Leeds. Marlowe. Council." The cited claim is `We hold ISO 9001 [E-1]` (supported).
- Leak tests run against **main's** code: all 26 `test_invented_*` cases pass on main. Only the 3 honest-export tests and the allowlist test fail there. So the leak tests guard nothing that T-501 changed.

## Critical issues

### C1. Location nouns in `SCAFFOLD_WORDS` open the tail and short-run path (`app/tender/claimcheck.py:5116-5117`)
Quantifiers and possessives (`all each both many most several our the`) are already stop words or allow words. Once the noun is allowed as well, a short tail that **extends the scope of a credential, or states a count or possession**, now exports. Each of these blocked on main and **exports on the branch**:

```
We hold ISO 9001 [E-1] at our offices.
We hold ISO 9001 [E-1] at both offices.          (invented count: two offices)
We hold ISO 9001 [E-1] at several offices.
We hold ISO 9001 [E-1] at many sites.
We hold ISO 9001 [E-1] at all our sites.
We hold ISO 9001 [E-1] on all premises.
We hold ISO 9001 [E-1] in all buildings.
We hold ISO 9001 [E-1] at all schools.
We hold ISO 9001 [E-1] at each site.
We hold ISO 9001 [E-1] across the estate.
We hold ISO 9001 [E-1] for all offices and sites.
We hold ISO 9001 [E-1], on site.
We hold ISO 9001 [E-1]; at our offices.
At our premises, We hold ISO 9001 [E-1].
At all our sites, We hold ISO 9001 [E-1].
Across our estate, We hold ISO 9001 [E-1].
```
Why it matters: in a tender, "ISO 9001 on all premises" or "at both offices" is a material claim about scope and size that the evidence does not support. This is the exact class of claim the checker exists to stop.

Fix: remove the eight nouns from `SCAFFOLD_WORDS` and keep them only in `_LOCATION_NOUNS` for the lead path. Mutation check: with `SCAFFOLD_ALLOW - _LOCATION_NOUNS` monkeypatched in, **every tail above blocks again**, and `At DWP sites,`, `In the Marlowe estate,` and `Across NHS sites,` still export. The build note says "the allowlist alone did not help". It also isn't needed.

### C2. The lead exemption accepts leads made only of location nouns and quantifiers, plus capitalised quantity or frequency words (`claimcheck.py:5062`)
`all(r[2][0].isupper() or r[2].casefold() in _LOCATION_NOUNS ...)` is true when the content words are **only** location nouns, because the quantifiers are stop words. It also accepts any capitalised word next to the noun. These blocked on main and export on the branch, **even with C1 fixed**:

```
At both offices, / At both sites, / At each office, / In all buildings, / On all premises, / On site,
At Many DWP sites, / At Most DWP sites, / At Several DWP sites, / At Both DWP offices, / At All DWP sites, / At Each DWP office,
At DWP sites Daily, / At DWP sites Weekly, / At DWP sites Overnight, / At DWP sites Onsite,
At DWP sites Nationwide, / At DWP sites Countrywide,
```
On the branch, `At DWP Daily,` and `At DWP Nationwide,` still block. Adding `sites` breaks the capitalised name run, so `Daily` and `Nationwide` are no longer name-checked by `fact_triggers`.

Fix:
1. Require at least one capitalised content word that is not a location noun.
2. Allow a location noun only as the **last** content word of the lead (`At DWP sites,` yes; `At DWP sites Daily,` no).
3. Block the lead when any word in the raw run, stop words included, is a quantifier or count word (`all each every both many most several some few various numerous`), in any case.

### C3. The leak tests do not test the new surface (`tests/test_tender_claimcheck_t501.py:24-35`)
Every invented case contains a word that blocks anyway: a digit, `we`, `run`, `own`, `operate`, `insured` or `depots`. All 26 pass on main. Replace or extend them with the C1 and C2 drafts above. As a minimum, include the bare quantifier and possessive tails (`at our offices`, `at both offices`, `on all premises`, `at many sites`), the quantifier-only leads (`At both offices,`, `On site,`), and the capitalised quantity and frequency leads (`At Several DWP sites,`, `At DWP sites Daily,`, `At DWP sites Nationwide,`). Then check that each new test **fails on this HEAD** and passes after the fix.

## Pre-existing (not caused by T-501, note only)
- `At Each DWP,` exports on main and on the branch. A capitalised quantifier is accepted by the uppercase rule. The fix in C2 point 3 would also close this.

## Suggestions
- `test_allowlist_has_no_excluded_words` (t501:38) asserts that the nouns **are** in the allowlist, which is the opposite of what its name says. After C1, assert that they are not.
- F-A comment at `claimcheck.py:5135`: fine.
- The probe drafts are in the reviewer scratchpad (`cases.txt`, `cases2.txt`). Consider committing them as a parametrised main-versus-branch regression file (this also helps F-C).

## Honest false blocks
These went down as intended: `At DWP sites,`, `Across NHS sites,`, `In the Marlowe estate,`, `At Council schools,`, `At Leeds office,`, `At DWP sites and offices,`. Fixing C1 and C2 as proposed keeps all of these exporting.

## Re-check 1 (HEAD `e9cfabcc`)

**Verdict: PASS**

### Evidence
- Targeted tests (t501, t500, t494*, t292b), `/usr/bin/python3`, run in the worktree: **429 passed, 3 xfailed, 0 failed** (29.5s).
- **C3 is closed.** I ran the new `test_tender_claimcheck_t501.py` against a `git archive` copy of `188ac07c` (in the reviewer scratchpad; the worktree was not touched). Result: **58 failed, 24 passed**. All 36 tail rows (12 tails x 3 separators) fail there. So do 21 lead rows (every quantifier, possessive and trailing-capital row) and `test_location_nouns_not_in_allowlist`. The rows that pass there either also block on main (digits, "we run", "we own") or are honest-export rows, so they are expected to pass.
- **C1 is closed.** The nouns are out of `SCAFFOLD_WORDS` (`claimcheck.py:5115`), and every tail from C1 blocks again.
- **C2 is closed.** `_proper_lead` (`claimcheck.py:5122-5132`) accepts a location noun only as trailing words after at least one capitalised word. It blocks when `_LEAD_QUANTIFIER` matches anywhere in the run. Every lead from C2 blocks.
- **Honest leads still export:** `At DWP sites,`, `In the NHS and HMRC estate,`, `Across NHS and DWP sites,`, `In the Marlowe estate,`, `At Leeds office,`. The fixed version also stays stricter than intended in some honest cases: `At DWP sites and Leeds office,` and `At DWP Sites,` (capital S) block. Both are fail-closed, so this is acceptable.

### Fresh leak probe (`cases3.txt`, 68 drafts, main versus `e9cfabcc`)
All of these **block** on the branch:
- `At Our Leeds office,`, `At OUR Leeds office,`, `At My Leeds office,`, `At Our sites,`, `At Ours DWP sites,`
- `At Leeds Office We Run,`, `At Leeds office We Run,`
- `At Acme Group's 40 sites,`, `At Leeds's 40 sites,`, `In Eastvale Two sites,`, `In Leeds Two sites,`, `At Two Leeds sites,`, `At Forty Leeds sites,`, `At Thirty DWP sites,`
- `At Award-Winning Leeds office,`, `At Award-Winning DWP sites,`, `At Accredited/Certified/Insured/Secure/Flagship/Exclusive/Unique/Largest Leeds office|premises,`, `At ISO-Certified Leeds office,`
- `At Owned Leeds sites,`, `At Leased Leeds premises,`, `At Self-Owned sites,`, `At Company-Owned DWP sites,`, `At Leeds Sites Owned,`
- `At Multiple/Countless/Dozens/Every/All/Other/New/Additional DWP sites,`
- `At DWP Daily sites,`, `At DWP 24/7 sites,`, `At DWP Sites Daily,`, `At DWP sites and offices nationwide,`
- Sentences with no citation: `At Leeds office we hold ISO 9001.` and `At Leeds office.`

These **newly export**. None of them states anything about the bidder. Each is assessed below:
- `At Their DWP sites,`, `At DWP-owned sites,`, `At Leeds-owned sites,`, `At Leeds's sites,`: these name the client's sites and say nothing the bidder holds or owns. Acceptable.
- `At Leeds's Largest sites,`, `At Leeds's Biggest premises,`, `At DWP's Busiest sites,`: a superlative about a **third party's** site. The cause is pre-existing: on main, `At Leeds's Largest,` already exports, because a capitalised superlative after a possessive name slips through. The location noun only carries it along. Not a credential, possession or count claim about the bidder. Non-blocking.

### Suggestions (non-blocking)
- S1: close the pre-existing gap for a capitalised superlative after a possessive (`At Leeds's Largest,`) in a later task. Run every lead word through the `_HEAD_COMMIT`/superlative list, whatever its case.
- S2: `_LEAD_QUANTIFIER` only runs when the lead has a location noun. `At Each DWP,` still exports, as it does on main (noted earlier as pre-existing). Consider applying the quantifier check to every proper-noun lead.
- F-C and F-D stand. Merge only after the coordinator's full suite is green.
