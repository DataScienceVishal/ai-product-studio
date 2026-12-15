# T-494b review: short-run allowlist (`_short_run_clause`)

Branch `p/sme-council-tender-drafting/T-494b` @ 8aea9d72 (code at 176cbb28), against `main` @ 1cd89ae5. Reviewer: `reviewer` (opus). I did not edit any product code.

**Verdict: CHANGES.**

The design is right. Replacing the denylist with an allowlist is the correct move, and the measured result is large: leak drafts exported fall from 22,044 to 12, with no regressions. But `SCAFFOLD_WORDS` holds a few words that carry claims. They reopen exactly the leak class this task names ("possession via bare have/**run**/lease"), and they also let council-relationship claims and validity claims through. Each fix is one or two lines, and the measured honest cost is zero (numbers below). The checker exists to stop invented claims, so these should be fixed before the branch merges, not deferred.

## Tests
```
cd app/backend && python -m pytest -o addopts="" -q -p no:randomly -n 8 tests/test_tender_claimcheck*.py
12646 passed, 59 skipped, 48 xfailed, 0 failed (3m31s; local Postgres 16, role/db studio/starter_test)
```
I did not re-run the full suite. The builder reports 16256 passed, 0 failed.

## Adversarial probes (81 tails, `We hold ISO 9001 [E-1] <tail>.`, branch vs a fresh `main` worktree)
- **Regressions (main blocks, branch exports): 0.**
- Branch blocks, main exports: 7. These are `and the council trusts us`, `and we exceed it`, `council-run`, `and we are council-trusted`, `and we have staff`, `and we have uniformed staff`, and `(certificate on file)`-style tails. All of them are leaks or accepted blocks.
- Numbers after a reference noun are safe. `see page 12`, `schedule 7`, `(see page) and we have 40`, `see section 3 we have 40` and `item 1` all block on both trees, because the figure rules still fire.
- Homoglyphs inside allowed words block, because the raw text and the folded text are both checked.
- The tails below **still export on both trees**. They are not regressions, but the allowlist admits them, which contradicts "fails closed by construction".

## Findings

1. **[critical] `run` is in the allowlist, so bare-`run` possession and incumbency claims export.** `claimcheck.py:5101`.
   - Failing inputs, each exports and should block: `We hold ISO 9001 [E-1] and we run the service.`, `... and we run services.`, `... and we run it for the council.`, `... and we run this for the council.`
   - Board T-494 names "possession via bare have/run/lease" as a leak to close. "We run the service" claims incumbency, which is a material claim in a council tender.
   - The word was added only so that `run by the council` passes.
   - Fix: remove `run` from `SCAFFOLD_WORDS` and add `run\s+by\s+the\s+council` to `_SCAFFOLD_PHRASES` (whole-run match).
   - Measured with the T-494b probe (honest set, 7,755 drafts): removing `run` newly blocks only `run by the council`, and adding the phrase restores it. **Net cost: 0.**

2. **[critical] Council-relationship and endorsement claims export.** `council` (`:5098`) combines with `work` (OPINION_VOCAB), `trusted`, `support`, `help` and `experience` (`:5101-5102`). Each of these drafts exports and should block:
   - `and we work for the council` and `and we work with the council`: an invented existing relationship.
   - `and we are trusted by the council`, `and we are council trusted` and `as the council's trusted`: an invented endorsement.
   - `and we have the council's support`, `with council support`, `and we have council experience`, `with council experience`, `and we support the council`.

   Fix: in `_short_run_clause`, treat a run as a clause when it contains `council` together with a first-person word (`we`, `our`, `us`). These are stop words today, so the check needs the raw tokens. I checked all 464 honest probe tails: **none** contains both `council` and `we/our/us`, so the cost is 0. `as agreed with the council`, `which helps the council` and `for the council` keep exporting.

   Optional: also move `experience` into a `in our experience` phrase. `and we have experience` and `and we have local experience` are vague capability claims. They are weaker than the others, so this is your call.

3. **[medium] Validity predicates export validity claims that have no date.** `claimcheck.py:5104` (`expires expire valid renewal due`).
   - These export and should block: `and it is valid`, `and our policy is valid`, `and the policy is valid`, `valid again`, `renewal is due`, `renewal agreed`, `and it expires later`.
   - Next to a supported "We hold ISO 9001", "and it is valid" asserts the certificate is current, which the evidence may not show.
   - Fix: allow these five words only when the same run holds a digit, because then the date goes through `fact_triggers`. This keeps `test_validity_date_honest` (`valid to` / `expires on` + date, t293c2:130) green. No honest probe tail contains these words, so the measured cost is 0. (`runs until <date>` in that test needs `runs` under the same date gate, if finding 1 removes `run`/`runs`.)

4. **[accepted, with cheap recovery] The honest false-block cost is acceptable for the demo gate.** The branch blocks 918 more honest drafts and 53 more honest tails than main.
   - The user sees a block with a reason and can edit the draft. An invented credential or relationship in a council tender is worse.
   - The builder was right to keep place, time, contract, `plan`, `certificate(s)`, `line` and frequency words out: each can carry a claim (`and we have a site`, `daily`).
   - Cheap, leak-free recovery: add `requires require request instructed directed accordance` to `SCAFFOLD_WORDS`.
     - Measured: honest drafts blocked fall from 4947 to 4836 (-111).
     - Recovered tails: `as directed by the council`, `as instructed`, `as per the council's request`, `as the council requires`, `as the specification requires`, `in accordance with the brief`, `in accordance with the specification`.
     - None of these words states a credential, possession, quantity or time. Do this together with finding 2's council guard.
     - Do not add `line` (`we have a line`, a helpline).

5. **[low] The comment and docstring overclaim.** `claimcheck.py:5089-5092` says none of the scaffold words "states a credential, possession ... or capability", and `:4622` says the allowlist "fails closed by construction". Both are false today for `run`, `valid`, `trusted`, `experience` and `support`. Findings 1-3 make them true; otherwise reword them.

6. **[low] The probe's leak set has no relationship, incumbency or validity tails.** That is why findings 1-3 did not show up in the 49,713-draft probe.
   - Add the failing inputs from findings 1-3 to `LEAK` in `eval/probes/T-494b/probe.py`.
   - Add them as must-block cases in `test_tender_claimcheck_t494.py` (x3 separators, like `test_t494b_allowlist_blocks`).
   - Extend `test_t494b_allowlist_never_holds_credential_possession_words` with `run`.

7. **[low] The t318 assertion is now weaker.** `tests/test_tender_claimcheck_t318.py:109-110` now accepts any `unchecked` verdict, so the S3 hidden-digit path ("No claim covered the facts in this sentence.") is no longer pinned. Add a sibling test whose tail is pure scaffolding, so that only the hidden-facts reason can fire, and assert that exact reason.

8. **[nit]** `outlined` appears twice at `claimcheck.py:5097`.

9. **[carry]** The 4 prefix-shape acronym leaks (`and we are BCorp`, `and we are a B Corp`, `and we have EL`, `and we are on the DPS` in `T, C [E-1].`) are pre-existing. The cause is the all-capitalised lead exemption at `:5051-5054`. Follow-up task, as the build note says.

## Checked and fine
- Fail-closed on both raw and `_fold_text`. The guard runs at import (`_BAD_ALLOW`) and still works under `python -O`.
- `_OUR_STAFF` only strips the subject: `and we have staff` blocks, and `our staff-vetted` still blocks on `vetted`.
- `_REF_NOUNS` only admits digits after a reference noun, and figures are still rule-checked.
- The 7 moved tests are honest about what changed: each is renamed to accepted-false-block with a reason.
- No security surface beyond the checker (no I/O, no endpoints). Cost: `_short_run_clause` is linear in run length.

## Re-check bar
Findings 1-3 fixed, with their inputs pinned as must-block (finding 6); full `test_tender_claimcheck*` green; the probe re-run shows 0 leak regressions and 0 honest regressions against this branch. Findings 4, 5, 7 and 8 are recommended in the same pass.

## Re-check 1

Reviewed `1d09a62d..858b7840` (code commit `325e177d`) in a separate worktree. **Verdict: PASS.**

### Evidence
- Targeted tests (`-k "claimcheck or t292b or t494"`, local Postgres 16, `-n 8`): **12698 passed, 59 skipped, 48 xfailed, 0 failed** (4m08s).
- T-494b probe re-run (`PYTHONPATH=. python ../../eval/probes/T-494b/probe.py`): drafts=50091, honest_blocked=4836/7755, leak_exported=12/42336. This matches the build note. The 12 are the finding-9 acronym tails, deferred to T-500.
- Own probes (not the builder's lists), each tested with 3 separators (space, `;`, `,`):
  - **Finding 1 fixed.** These now block: `and we run the contract`, `and we run it`, `and we ran the service`, `we run`, `run by us`, `run by our team`, `run by the council and us`, `and we are run by the council`, `run by the council for us`. `run by the council` still exports, because it is a whole-run phrase.
  - **Finding 2 fixed.** These now block: `and the council trusts us`, `as the council's preferred supplier`, `as the council's partner`, `and we've worked for the council`, `and we're trusted by the council`, `as our council client`, `council-trusted`, `trusted by councils`, `with the council's support`, `with the backing of the council`, `with the trust of the council`, `and we work for councils`, `and we help councils`. `which helps the council`, `as agreed with the council` and `for the council` still export.
  - **Finding 3 fixed. I could not bypass the date gate.** These block: `and it is valid until further notice`, `valid and current`, `and it is due`, `renewal due soon`, `and we're valid`, `expires as shown`, `and it is valid (see page 2)`, `and it is valid, see appendix 2`. Gate-opened variants with a stray digit also block, because fact checks catch the figure: `and it is valid 2`, `... (1)`, `... ①`, `... - 1`, `... , 24/7`, `... from 1`. `test_validity_date_honest` (date in evidence) stays green.
  - **Finding 4.** These export: `as directed by the council`, `as instructed`, `as the council requires`, `in accordance with the brief`, `as the specification requires`, `as requested by the council`. `as required, we carry it`, `in accordance with ISO` and `as instructed by our insurer` still block.
  - **Findings 5, 7 and 8 fixed.** The comment and docstring are now true. The new t318 sibling pins the exact hidden-figures reason. The duplicate `outlined` is gone.
  - **Finding 6 fixed.** The 21 tails are in the probe LEAK set and in the must-block tests. The purity test now covers `run runs line`.

### New leaks or honest blocks from R1
- **No new leak.** Every probe that exports on this branch also exports on `main`.
- **New honest blocks (accepted, fail-closed).** `as the council asked us` and `as we agreed with the council` now block, because of the council plus first-person guard. They are rare, and a user can reword them.

### Follow-ups (not blocking; each also exports on main)
- `with the support of the council` exports. `_COUNCIL_ENDORSE` matches only `council('s) support`. Suggested fix: add `support\s+of\s+(?:the\s+)?councils?` (this could go into T-500).
- These vague capability tails still export: `and we have experience`, `and we have local experience`, `and we are experienced`, `and we are trusted`, `experienced and trusted`, `and we are safe and secure`. They come from the T-292b honest-tail vocabulary, which finding 2 marked optional. Decide this in T-500 or in a separate task.

### Code quality nits
- `_COUNCIL_WE` only matches `council`. Rename it to `_COUNCIL`.
- In `_FIRST_PERSON`, the `we['’](ve|re|ll|d)` branch is redundant, because `\bwe\b` already matches before the apostrophe.
- The inline `re.split(...)` that computes `after` in `_uncovered_clause` makes a long line harder to read. Extract it into a named local variable.
