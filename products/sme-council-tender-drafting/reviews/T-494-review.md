# T-494 slice 1 review: cred-clause leaks and honest recoveries

Branch `p/sme-council-tender-drafting/T-494` @ 2af081dd, diff against `main` (3 files: `claimcheck.py` +20/-2, new
`test_tender_claimcheck_t494.py`, `T-494-build.md`). Reviewer: `reviewer` (opus). Product code not edited.

**Verdict: CHANGES**

The `_CRED_CLAUSE` additions and `_POSSESS` work, and no tail that main blocked now exports through them. The problem is
`_SCAFFOLD_PHRASES`. It removes `under the framework` and `this framework` wherever they appear in the run. A short invented claim of
framework membership ("and we are on this framework", "and we are a supplier under the framework", "and we were appointed to this
framework") then has no credential word left, so it **exports on the branch after blocking on main**. Framework membership is a core
tender credential, and T-292b R1 added `framework` precisely to block these. This breaks the brief's own rule: no previously blocked
tail may export.

## Evidence

### Tests
```
cd app/backend && /opt/venv494/bin/python -m pytest -o addopts="" -q -p no:randomly -n 4 \
  tests/test_tender_claimcheck_t494.py tests/test_tender_claimcheck_t292b.py tests/test_tender_claimcheck_t278.py
176 passed, 3 xfailed, 5 warnings in 5.41s
```
This matches the builder's figure. I did not re-run the full suite; the builder reports 16073 passed, 0 failed.

### Harness
I used a `git worktree` of `main` next to the branch, with the same draft shape as t292b/t494:
`blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))`. The scripts are in the reviewer scratchpad and are not committed. Columns: main / branch.
B = blocks, e = exports.

**A. Invented claims hidden by scaffold-phrase removal (block on main, export on branch):**

| main | branch | tail |
|---|---|---|
| B | e | `and we are on this framework` |
| B | e | `and we are already on this framework` |
| B | e | `, and we are on this framework` / `and are on this Framework` |
| B | e | `and we are a supplier under the framework` |
| B | e | `and we were appointed to this framework` |
| B | e | `and we secured this framework` |
| B | e | `and we are contracted under the framework` |
| B | e | `and we qualify under the framework` / `and named under the framework` / `and appointed under the framework` |
| B | e | `and we deliver under the framework` / `and we work under the framework` / `and we are under the framework` |
| B | e | `this framework agreement` / `under the framework agreement` / `this framework's supplier` |
| B | e | `and we are listed above` / `and are listed above` |
| B | e | `and the contract passed to us` / `and the work was passed to us` |
| B | e | `and are tried and tested` / `all tried and tested` |
| B | e | `and we trade where permitted` |

Still blocked on both trees: `and we are on the framework`, `and we hold this framework`, `and we won this framework`,
`and we were awarded this framework`, `and we are a member of this framework`, and every GUARDS-style run that has a separate
credential word (`and we are on this framework and insured`, `and we are certified as permitted`).

**B. Your specific questions about removal:**

| Probe | Result | Note |
|---|---|---|
| Joining words (`as listedbelow`, `aslisted below`) | not removed; same as main | replaced by a space, so nothing joins |
| Credential word next to a removed phrase (`tried and tested-certified`, `this framework-listed`, `under the framework-approved`, `passed to us-vetted`) | B / B | `\b` keeps the neighbour intact |
| `tried and tested` hiding `tested`: `our vans are tried and tested annually`, `and our vans are tried and tested`, `and tried and tested yearly` | B / B | 3 or more content words still trip `_FRAG_MIN_WORDS`, because content is counted on the unmodified run. Only runs of at most 2 content words export (`and are tried and tested`, `all tried and tested`), which is the honest-recovery intent. |
| Homoglyph in the phrase (`tried and tеsted`, `as lіsted below`, `under the frаmework`) | B / e | The fold pass removes it, and the raw pass has no Latin credential word. This matches the plain-text recovery, so it is no leak beyond finding 1. |
| Homoglyph credential next to a phrase | still blocks via the fold pass | |
| NBSP / trailing ZWSP (`tried\xa0and\xa0tested`, `tried and tested​`) | B / e | same as the plain recovery |
| ZWSP inside the phrase (`tried and​tested`) | B / B | `\s` does not match ZWSP, so the phrase is not removed and `tested` blocks |

**C. `_POSSESS`, EL/DPS and assessment forms (no regressions: no B -> e in 90 probes):**
- New blocks: `have a fleet`, `have also now a fleet`, `HAVE A FLEET`, `hаve a fleet` (homoglyph), `have\xa0a fleet`, `have\na fleet`,
  `have EL`, `and EL`, `EL​`, `ЕL` (Cyrillic E), `on the DPS`, `on the DPЅ`, `reassessed`, `preassessed`, `re-evaluated`,
  `peer-reviewed`, `shortlisted`, `B-Corporation`, `on the register`, `on the roster`.
- Lowercase or dotted forms still export, by design: `el`, `El`, `E.L.`, `dps`, `Dps`, `D.P.S.`. The case-sensitive scoped flag
  `(?-i:EL|DPS)` works on raw. The fold pass also catches homoglyph capitals.
- Still exporting on both trees (residual, not regressions): see follow-ups 3 to 5.

## Findings

1. **HIGH: `_SCAFFOLD_PHRASES` makes framework-membership claims export (regression).** The problem is in
   `app/backend/app/tender/claimcheck.py`: `_SCAFFOLD_PHRASES` (`under\s+the\s+framework|this\s+framework`) and `_cred_clause` remove
   the phrase anywhere in the run, with any subject or verb in front. In "and we are on this framework", the claim *is* the scaffold
   phrase. At least 15 invented tails in table A block on main and export on the branch.
   **Fix:** recover a scaffold phrase only when it *is* the run. Strip leading `and`/`,` and allow at most one honest lead word
   (`as`, `where`), then `fullmatch` the phrase, instead of `sub` inside a longer run. Failing that, drop `under the framework` and
   `this framework` from the list (they cost one edit; a false export costs a disqualified bid). Add table A's framework rows to
   t494 `GUARDS` as must-block.
2. **MEDIUM: the same anywhere-removal also hides weaker claims.** Examples: `and we are listed above` (listing claim),
   `and the contract passed to us` (invented fact), `and we trade where permitted` (implies a licence), `and are tried and tested`.
   The finding-1 fix (whole-run match) closes all of these, and `as listed below`, `where permitted` and the other recoveries still work.
   Add `and we are listed above` and `and we are on this framework` to the t494 must-block rows.

### Follow-ups (no new export vs main; for the allowlist task)
3. The `re`/`pre` prefix is added only to `assessed`. These still export on both trees: `reinspected`, `retested`, `recertified`,
   `reaccredited`, `reapproved`, `revetted`, `reaudited`, `revalidated`, `reverified`, `reevaluated`, `reappraised`, `rescored`,
   `selfassessed`. A generic `(?:re|pre|self)-?` prefix on the participle group would close the class.
4. `_POSSESS` is narrow, not fail-closed. These still export on both trees: `have the fleet`, `have twenty/thirteen vans` (number
   words stop at twelve), `have several/many/both/dual depots`, `have vans`, `we've a fleet`, `have got a fleet`, and other verbs
   (`keep`, `maintain`, `use`, `hire`, `possess`). The noun exclusion is bypassed by a hyphen (`have a look-alike fleet`, `a say-so`,
   because `look\b` matches before `-`). `have a​fleet` exports. `have a plan` / `have a duty` export by design.
5. List words: `on a register`, `on their register`, `on the list`, `on the panel`, `on the rota` export on both trees. Only
   `on (the) register|roster` was added.
6. LOW: the `_SCAFFOLD_PHRASES` comment says "a credential word elsewhere in the same run still blocks". That is true, but it
   should also say the phrase itself can carry the claim (finding 1). Once fixed, document the whole-run rule.
7. LOW: the build note's measurement says "block->export of any invented tail: 0". That held only for the t292b LEAKS corpus, which
   has no `this framework` / `under the framework` claim rows. Future measurements should include claims built *around* each new
   recovery phrase.

## What is good
- The `_CRED_CLAUSE` additions and `_POSSESS` are additive only: nothing that main blocked exports through them.
- The per-variant (raw, folded) removal, with "any hit blocks", is the right shape. Homoglyph credentials still block.
- The tests pin both directions, and the 3 t292b strict xfails stay xfail.

## Re-check 1

Branch @ cb5daa35. The fix: `_SCAFFOLD_PHRASES` is now `fullmatch`ed against the whole run, after `_RUN_LEAD` strips a leading `and`/comma and
`_RUN_TAIL` strips trailing punctuation. It is no longer removed from inside a run. Reviewer: `reviewer` (opus). Product code not edited.

**Verdict: CHANGES.** The whole-run rule fixes findings 1, 2 and 6 *within a run*, but runs are split at `;`. The subject and verb can sit
in one run ("and we are appointed") and the framework phrase in the next ("under the framework"). Each run then passes alone, so a
framework claim that blocked on main exports again.

### Tests
```
cd app/backend && /opt/venv494/bin/python -m pytest -o addopts="" -q -p no:randomly -n 4 \
  tests/test_tender_claimcheck_t494.py tests/test_tender_claimcheck_t292b.py tests/test_tender_claimcheck_t278.py
203 passed, 3 xfailed
```
The count went up by the 24 new must-block rows plus 3 others. I did not re-run the full suite; the builder reports 16100 passed, 0 failed.

### Table A re-run (main / branch, draft `We hold ISO 9001 [E-1] {tail}.`)
- **25 of 27 table A tails now block on both trees.** That includes every framework claim (`on this framework`, `a supplier under the
  framework`, `appointed to this framework`, `contracted under the framework`, `this framework agreement`, ...), plus `we are listed
  above`, `the contract passed to us`, `we trade where permitted`, `are tried and tested` and `all tried and tested`.
- `and listed above` and `and passed to us` export (B/e). They are the bare phrase with a leading `and`, so they are scaffolding, not
  a claim. Accepted.

### Breaking the whole-run recovery (60 probes)
| Probe class | Examples | main / branch |
|---|---|---|
| Honest recoveries | all 12 phrases, `as  listed\nbelow`, `and as listed below`, `, as listed below`, `, and as listed below`, `(as listed below)`, `as listed below:`, `listed above.`, `passed to the council;`, `and this framework.` | B / e (intended) |
| `and, as listed below` / `and and as listed below` / `and, this framework` | lead regex needs whitespace after `and` | B / B (honest false block, fail-closed; low) |
| Leading `as`/`where` combos | `as where permitted`, `where as permitted`, `as under the framework`, `as this framework`, `where this framework`, `as passed to us`, `as tried and tested`, `as listed below as permitted` | B / B |
| Phrase plus a credential word | `this framework insured`, `insured under the framework`, `under the framework, accredited`, `this framework EL`, `this framework DPS`, `under the framework (EL)`, `as permitted (DPS)`, `where permitted and insured`, `and we have a fleet as listed below` | B / B |
| Preposition or verb before the phrase | `on/to/is/in/for/by this framework`, `also/not under the framework` | B / B |
| Fold and whitespace tricks | `this frаmework` (Cyrillic a), `this\xa0framework`, `this framework​`, `tried and tested​` | B / e, the same as the plain phrase (no hidden claim) |
| | `this​framework`, `this framework​insured`, `as listed belоw` (Cyrillic o) | B / B |
| Separate sentence | `[E-1]. This framework.`, `This framework. We hold ...` | B / B |
| Comma or colon split | `and we are on, this framework`, `and we're on: this framework` | B / B |
| **Semicolon run split** | see finding R1 | **B / e** |

### Findings
**R1. MEDIUM-HIGH (regression; blocks merge): a `;` splits the claim from its scaffold phrase.**
`claimcheck.py` starts a new run at `w == ";"` (the `runs.append([])` in the run builder). With the new whole-run rule, the second run
(`under the framework`) is fully recovered, and the first run (`and we are appointed`, one content word, no credential word) exports
on its own:

| main | branch | draft |
|---|---|---|
| B | e | `We hold ISO 9001 [E-1] and we are appointed; under the framework.` |
| B | e | `We hold ISO 9001 [E-1] and we are a supplier; under the framework.` |
| B | e | `We hold ISO 9001 [E-1] as a supplier; under the framework.` |
| B | e | `We hold ISO 9001 [E-1] and we deliver; under the framework.` |
| B | e | `We hold ISO 9001 [E-1] and we are on; this framework.` |
| B | e | `We hold ISO 9001 [E-1], appointed; this framework.` |
| B | e | `We hold ISO 9001 [E-1] and our vans are; tried and tested.` / `and we are; listed above.` / `and we trade; where permitted.` |
| B | e | `We hold ISO 9001 [E-1]; this framework.` (honest; fine) |

**Fix (any one of these):**
- (a) Recover a scaffold-only run only when it opens its sentence, or directly follows a covered span. Do not recover it when the
  previous run in the same sentence (split only by `;`) had any word.
- (b) For the scaffold check, join a scaffold-only run with the run before it across `;`, and run `_cred_clause` on the joined text.
- (c) Drop `under the framework` and `this framework` from `_SCAFFOLD_PHRASES`. This is the cheapest fix; it closes the framework rows
  but not the `tried and tested` / `listed above` rows.

In every case, add the table rows above as must-block in t494. Also add `We hold ISO 9001 [E-1]; this framework.` as must-export if
(a) or (b) keeps it.

**R2. LOW (follow-up): `and, as listed below` and `and and ...` still block.** `_RUN_LEAD` needs whitespace after `and`. This is a
fail-closed honest false block, so it does not affect the verdict.

### Follow-ups (carried from the first review; none exports anything main blocked)
3. The `re`/`pre`/`self` prefix only applies to `assessed`. `reinspected`, `retested`, `recertified`, `reaccredited`, `reapproved`,
   `revetted`, `reaudited`, `revalidated`, `reverified`, `reevaluated`, `reappraised`, `rescored`, `selfassessed` still export on both
   trees.
4. `_POSSESS` is narrow, not fail-closed. These still export: `have the fleet`, number words above twelve (`twenty`, `thirteen`),
   `several`/`many`/`both`/`dual`, bare plurals (`have vans`), `we've a fleet`, `have got a fleet`, other verbs (`keep`, `maintain`,
   `use`, `hire`, `possess`), and `have a​fleet`. A hyphen bypasses the noun exclusion (`have a look-alike fleet`, `a say-so`).
5. These list words still export: `on a register`, `on their register`, `on the list`, `on the panel`, `on the rota`.

## Re-check 2

Branch @ c87dfa2a. What changed:
- `_cred_clause(raw, recover)` now recovers a scaffold-only run only when `not any(runs[:n])`, meaning no earlier uncovered run in the
  same sentence has words.
- `_RUN_LEAD` strips a leading `and\b[\s,]*` (R2).
- 14 SEMI must-block rows were added.

Reviewer: `reviewer` (opus). Product code not edited.

**Verdict: CHANGES.** The narrow, one-line fix is described in finding R3-1. R1 and R2 are fixed, and no split trick gets through. One
case remains. A framework phrase that directly follows a *cited* claim is recovered, which attaches an unevidenced framework appointment
to that claim. Framework membership is the credential that table A and SEMI exist to block.

### Tests
```
cd app/backend && /opt/venv494/bin/python -m pytest -o addopts="" -q -p no:randomly -n 4 \
  tests/test_tender_claimcheck_t494.py tests/test_tender_claimcheck_t292b.py tests/test_tender_claimcheck_t278.py
221 passed, 3 xfailed
```
I did not re-run the full suite; the builder reports 16118 passed, 0 failed.

### Re-runs (main / branch)
- **Table A (27 tails):** 25 B/B. The 2 B/e are `and listed above` and `and passed to us`, bare scaffolding already accepted in Re-check 1.
- **R1 semicolon drafts (15):** all 14 claim drafts are now B/B. `We hold ISO 9001 [E-1]; this framework.` is B/e (see R3-1).
- **Re-check 1 break probes (60):** unchanged, except that `and, as listed below` and `and, this framework` now export, as intended (R2).

### Trying to break the new rule (39 drafts, `_iso` shape)
| Class | Drafts | main / branch |
|---|---|---|
| Abbreviation "sentence ends" between claim and phrase | `appointed e.g. / i.e. / etc. / approx. / Ltd. under the framework` | B / B |
| Newline, blank line, bullet (`\n- `, `•`), `!`, `?`, `:`, em dash, ` - `, ` / ` | `... and we are appointed\n- under the framework.` etc. | B / B |
| Parenthesised phrase | `appointed (under the framework)` | B / B |
| Citation between the uncovered claim and the phrase | `and we are appointed [E-1] under the framework`, `... [E-2] ...` | B / B (the earlier run has words, so no recovery) |
| Uncovered claim *before* the cited span | `Appointed, we hold ISO 9001 [E-1] under the framework.` / `Appointed; ...` | B / B (run 0 counts even though it is skipped as a proper-noun lead) |
| Separate sentence before | `We are appointed. We hold ISO 9001 [E-1] under the framework.` | B / B (the first sentence is uncited) |
| R2 stripping | `and,,`, `and ,`, `and, this framework` | B / e (intended) |
| | `and;` (its own run), `and, and`, `andas`, `and-as`, `and​ as` | B / B |
| | `AND as listed below` | B / B (`_RUN_LEAD` has no `(?i)`; fail-closed, low) |
| | `& as listed below` | B / e (`&` is not a token; harmless) |
| 1-char tokens before the phrase | `a; this framework` | B / e (`a` is skipped as a token; no claim) |
| **Phrase right after a cited claim** | see R3-1 | **B / e** |

### Findings
**R3-1. MEDIUM (an invented credential exports): a framework phrase after a cited claim extends it with an unevidenced framework
appointment.** The recovery is working as designed here: the phrase opens its run right after the covered span. But for the two
framework phrases, the "honest scaffolding" reading is the risky one:

| span (verdict supported) | draft | main / branch |
|---|---|---|
| `We are a supplier [E-1]` | `We are a supplier [E-1] under the framework.` | B / e |
| `We are on the council approved list [E-1]` | `We are on the council approved list [E-1] under the framework.` | B / e |
| `We hold ISO 9001 [E-1]` | `We hold ISO 9001 [E-1] under the framework.` / `[E-1]; under the framework.` / `[E-1]; this framework.` | B / e |

The evidence check covers only the span, so nothing checks "under the framework" against E-1. That is the same invented framework
appointment that the AROUND row `and we are a supplier under the framework` blocks. The other eight phrases (`as listed below`, `where
permitted`, `as time permits`, `tried and tested`, ...) do not assert a credential after a cited claim, so recovering them there is fine.

**Fix (one line plus tests):** remove `under\s+the\s+framework` and `this\s+framework` from `_SCAFFOLD_PHRASES`. Then move `under the
framework`, `this framework`, `and, this framework` and `; under the framework` from the t494 must-export list to must-block, and add the
three span-shaped drafts above as must-block. This brings back main's behaviour for these phrases, which T-292b Re-check 2 accepted as an
honest false block that costs one edit.

### Follow-ups (none exports anything main blocked)
3. The `re`/`pre`/`self` prefix only applies to `assessed`. `reinspected`, `retested`, `recertified`, `reaccredited`, `reapproved`,
   `revetted`, `reaudited`, `revalidated`, `reverified`, `reevaluated`, `reappraised`, `rescored`, `selfassessed` still export on both
   trees.
4. `_POSSESS` is narrow, not fail-closed. These still export: `have the fleet`, number words above twelve, `several`/`many`/`both`/`dual`,
   bare plurals (`have vans`), `we've a fleet`, `have got a fleet`, other verbs (`keep`, `maintain`, `use`, `hire`, `possess`), and
   `have a​fleet`. A hyphen bypasses the noun exclusion (`have a look-alike fleet`, `a say-so`).
5. These list words still export: `on a register`, `on their register`, `on the list`, `on the panel`, `on the rota`.
6. LOW: `_RUN_LEAD` is case-sensitive, so `AND as listed below` still blocks (fail-closed). Add `(?i)`.
7. LOW: the `_SCAFFOLD_PHRASES` comment is now one run-on sentence over a very long line. Rewrap it and state the two conditions
   (whole run; opens its sentence or follows a citation) as a short list.

## Re-check 3

Branch @ 287cb386. What changed:
- `under the framework` and `this framework` are removed from `_SCAFFOLD_PHRASES`.
- `_RUN_LEAD` is now `(?i)` (finding 6), and the comment is rewrapped (finding 7).
- The three R3-1 drafts are must-block in a new FULL list.

Reviewer: `reviewer` (opus). Product code not edited.

**Verdict: PASS.** R3-1 is fixed. Across every probe set from this review, the only tails that went from blocking on main to exporting
on the branch are the intended bare scaffold recoveries. No framework phrase, credential word or claim-bearing run exports.

### Tests
```
cd app/backend && /opt/venv494/bin/python -m pytest -o addopts="" -q -p no:randomly -n 4 \
  tests/test_tender_claimcheck_t494.py tests/test_tender_claimcheck_t292b.py tests/test_tender_claimcheck_t278.py
227 passed, 3 xfailed
```
I did not re-run the full suite; the builder reports 16124 passed, 0 failed.

### All probe sets, main vs branch (fresh `main` worktree)
| Set | Probes | block->export | export->block |
|---|---|---|---|
| t1: first-review scaffold and removal probes | 70 | 12 | 0 |
| t2: possession, EL/DPS, assessment forms | 92 | 0 | 22 |
| t3: framework-claim probes | 18 | 0 | 0 |
| r1a: table A | 27 | 2 | 0 |
| r1b: whole-run break probes | 60 | 20 | 0 |
| r3: case-insensitive lead (new) | 13 | 6 | 0 |
| Drafts: semicolon (15), sentence-split, citation, R2 and span shapes (39) | 54 | 4 | 0 |

**Every block->export is a bare recovery phrase, optionally with a leading `and`/comma, trailing punctuation, NBSP, a trailing ZWSP or a
homoglyph spelling of the phrase.** Examples: `as listed below`, `listed above.`, `(as listed below)`, `and, as listed below`, `passed to
the council;`, `where the weather permits`, `tried and tested`, `tried and tеsted`, `and passed to us`, and in draft form
`[E-1] and,, as listed below.` and `[E-1] & as listed below.`. None of them carries a credential word or a subject or verb.

**R3-1 verified:** these all block on both trees:
- `We are a supplier [E-1] under the framework.`
- `We are on the council approved list [E-1] under the framework.`
- `We hold ISO 9001 [E-1] under the framework.`
- `We hold ISO 9001 [E-1]; under the framework.`
- `We hold ISO 9001 [E-1]; this framework.`

All 27 framework drafts in the semicolon and sentence-split sets also block on both trees, as do the framework rows in t1 and t3
(`under the framework`, `this framework`, `this Framework`, `this frаmework`, `under the framework agreement`, ...).

**Case-insensitive lead:** `AND as listed below`, `And as listed below`, `aNd where permitted`, `AND, tried and tested`,
`AND\xa0as listed below` and `AND passed to us` now export. These are the same bare phrases that already recover with a lowercase `and`.
These still block: `AND this framework`, `AND under the framework`, `AND we are as listed below`, `And and as listed below`, `ANDas listed
below`, `АND as listed below` (Cyrillic A), and `AND as listed below and insured`. The lead only strips the word `and`, which is a stop
word, so the change cannot recover any run that the lowercase form did not already recover.

### Follow-ups (none exports anything main blocked; carry to the allowlist task)
3. The `re`/`pre`/`self` prefix only applies to `assessed`. `reinspected`, `retested`, `recertified`, `reaccredited`, `reapproved`,
   `revetted`, `reaudited`, `revalidated`, `reverified`, `reevaluated`, `reappraised`, `rescored`, `selfassessed` still export on both
   trees.
4. `_POSSESS` is narrow, not fail-closed. These still export: `have the fleet`, number words above twelve, `several`/`many`/`both`/`dual`,
   bare plurals (`have vans`), `we've a fleet`, `have got a fleet`, other verbs (`keep`, `maintain`, `use`, `hire`, `possess`), and
   `have a​fleet`. A hyphen bypasses the noun exclusion (`have a look-alike fleet`, `a say-so`).
5. These list words still export: `on a register`, `on their register`, `on the list`, `on the panel`, `on the rota`.
6. LOW: a few honest forms still block (fail-closed): `as listed belоw` (Cyrillic o), `and and as listed below`, and `and;` before a
   phrase. Also, `under the framework` / `this framework` are honest false blocks again, by design. They cost one edit.

### Merge conditions
The lead confirms the full suite is green on 287cb386 (the builder reports 16124 passed, 0 failed), then merges to `main`.
