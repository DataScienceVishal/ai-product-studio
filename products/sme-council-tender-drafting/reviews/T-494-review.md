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
