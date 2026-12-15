# T-503 review: T-502 follow-ups (suffix case, hyphen superlatives, suffix list, quantifier leads)

Branch `p/sme-council-tender-drafting/T-503` @ e1d9f585 vs `origin/main` @ 7605500e. Reviewer worktrees, not the main checkout.

**Verdict: CHANGES**

## Summary
F1, F2, F3 (narrow), the quantifier lead (T-501 S2) and the nits S2-S4 are done as the build note says, and the new tests are meaningful: 22 of 40 t503 tests fail on main. The T-502 lead probe matches the note (490 drafts: honest blocked 24 on main and branch, leaks exported 0 on both).

But **main gets less safe in one place**. Dropping `backed`, `funded` and `run` from `_LEAD_POSSESS` (as T-502 S1 suggested) lets a lead state an **unbacked endorsement, funding or operating claim about the bidder** export. On main those leads block. The gate has no bidder name, so it cannot tell `Council-funded schools` (honest, about a third party) from `Council-backed Acme Group` (an invented endorsement of the bidder). Main fails closed on both. The branch exports both. This conflicts with rules the product already has: `With council support,` and `For Acme Group backed by the Council,` block on main and on the branch through `_COUNCIL_ENDORSE`. Only the hyphen compound gets through.

## Evidence
- Targeted tests on the branch (`pytest -o addopts="" -q -p no:randomly` on t500, t501, t502, t503, probe_t502, t494*): **431 passed, 1 skipped, 2 xfailed, 0 failed**.
- t503 tests copied onto main: **22 failed, 18 passed**. Every F2, F3, quantifier and S1 row and `test_superlative_hyphen_parts` fail on main as they should. Of the F1 rows only `DWP-Owned sites,` fails on main. `At DWP-Owned/OWNED sites,`, `At DWP-Leased premises,` and `At Leeds-Managed sites,` already block on main with this evidence, because the capitalised suffix word is not in the evidence. Those rows pass, but they don't test the regex change.
- `eval/probes/T-502/lead_probe.py`: main and branch both report `drafts 490, honest_blocked 24, leak_exported 0`.
- My own lead probe: 80 leads, each with `We` and `we`, on main and on the branch. The evidence names every organisation used, including the bidder `Acme Group` and real UK names such as All Saints, All Hallows, Clarion Housing, Places for People and Everyone Active. Script and lead list: reviewer scratchpad `rprobe.py`, `leads.txt`, `leads2.txt`.
  - **25 leads export on the branch that block on main.** Every one comes from the dropped suffixes.
  - Newly blocked: 9 leak leads (`DWP-Owned sites,`, `-occupied`, `-tenanted`, `Acme-maintained`, `Biggest-Ever`, `At Each/All/Many/Some/Any DWP,`). Also 10 honest leads, listed below.

## Blocking issue

### B1. Bidder endorsement, funding and operation claims now export (`app/tender/claimcheck.py:5123`, `_LEAD_POSSESS`)
These block on main and export on the branch, with `We` and with `we`:
```
For Council-backed Acme Group,     For Government-backed Acme Group,   For NHS-backed Acme Group,
For Sport England-backed Acme Group,   Council-backed Acme Group,   As Council-backed Acme,
For DWP-funded Acme Group,         For Lottery-funded Acme Group,      For Government-funded Acme,   As NHS-funded Acme,
As Council-run Acme Group,         At Acme-run sites,                  At Acme-run DWP sites,        At Marlowe-run Leeds sites,
At Acme-funded sites,  At Acme-backed sites,  At DWP-run sites
```
When Acme Group is the bidder, `Council-backed Acme Group` says a council endorses the bidder. `DWP-funded Acme Group` claims a funding relationship. `At Acme-run sites,` says the bidder operates sites, which is the claim `At Leeds Office We Run,` makes, and that lead is in the probe's LEAK list. Nothing in the evidence backs any of these, yet the draft exports as checked. These are the invented claims the gate exists to stop, and buyers weigh them heavily in council and social-housing tenders.

The behaviour also depends on case. `For Council-Backed Acme Group,` and `At Acme-Run sites,` still block, but only because the capitalised `Backed`/`Run` is missing from the evidence. The F1 fix made the suffix list case-insensitive, and the suffix removal undoes that for these words.

**Fix (smallest safe option):** put `backed`, `funded` and `run` back in the suffix group and keep `based` out. `Leeds-based Acme Group` states only a location, and `fact_triggers` still checks that the name is in the evidence. Change `test_suffixes_left_out_on_purpose` and the S1 HONEST rows to match, and add the B1 rows above to LEAKS. `Council-funded schools`, `NHS-funded sites` and `Council-run sites` then block again, failing closed as they do on main.

**Optional refinement (only with tests):** let `-funded`/`-run` pass only when the compound is followed by nothing but location nouns (`At Council-funded schools,`). Keep blocking when a proper noun follows (`Council-backed Acme Group`). Never let `-backed` pass. `At Acme-run sites,` would still export under this refinement. Record that as an accepted gap if you take it.

## Low follow-ups (not blocking)
- **L1. The quantifier rule's honest cost** (`claimcheck.py:5143`). These real names block on the branch and exported on main: `At All Saints,`, `For All Saints,`, `At All Saints Academy,`, `For All Saints Primary School,`, `At All Hallows,`, `At All Souls,`, `At Many Hands,`, `For Both Sides,`, `At Each Other,`. All Saints alone covers hundreds of UK schools and churches. It fails closed, but it is a real cost in this market. `At All Saints sites,` already blocked on main through `_LEAD_QUANTIFIER`, so the location-noun branch has the same cost. Suggested fix: a small exemption for fixed names (`All Saints|All Souls|All Hallows`), with tests on both branches of `_proper_lead`. `Everyone Active`, `Anytime Fitness`, `Hall Green` and `Allerdale` behave as before because the word boundaries hold.
- **L2. `maintained` costs a formal UK education term.** `At Council-maintained schools,` exported on main and blocks on the branch. ("Maintained school" is the statutory term for local-authority schools.) `At LA-maintained schools,` already blocked on main. Accept and note it beside the list, or handle it together with the B1 refinement.
- **L3. `test_nhs_run_title_case_no_longer_hits_suffix_rule` depends on the evidence** (`tests/test_tender_claimcheck_t503.py:46-48`). It passes only because the t503 `_EV` contains `Short-Run Press`, so `Run` counts as a known word. With evidence that lacks it, `At NHS-Run sites,` still blocks on the branch (my probe). The build note says the lead "now EXPORTS", which is true only for that evidence. Remove the test, or say in it that the outcome depends on the evidence. It goes anyway if B1 restores `run`.
- **L4. Two quantifier regexes repeat each other** (`claimcheck.py:5119-5120`). `_LEAD_QUANT_WORD` is `_LEAD_QUANTIFIER` without `our|own`. Build one from the other, or comment why `our`/`own` are left out of the no-noun branch.
- **L5. F3 gaps still open (as accepted):** `-let`, `-led`, `-staffed`, `-contracted`. These export on main and on the branch. They are third-party descriptors that say nothing the bidder holds.

## What is fine
- `_superlative` splits on `-`, U+2010 and U+2011 and tests each part. `Rolls-Royce`, `Short-Run` and `Newcastle-under-Lyme` stay clean, `Biggest-Ever` blocks, and the change is a single clear line.
- The pronoun half of `_LEAD_POSSESS` is unchanged and still case-aware (`HER`, `MY` and `Mynydd` are not matched, and tests pin this).
- The nits are done: one strict-xfail test instead of two, `_EV` folded into a literal, and an honest tail slice whose expected count (57/24) matches main.

## Re-check 1 (R1 @ 641ca30d, branch head 6a55a0e8)

**Verdict: PASS**

### Evidence
- Targeted tests on the branch (t500, t501, t502, t503, probe_t502, t494*): **445 passed, 1 skipped, 2 xfailed, 0 failed**.
- R1 t503 tests copied onto main: **18 failed, 36 passed**. Every new LEAK row that exported on main fails there, `test_quantifier_name_exemption_is_narrow` fails, and the `based` pin fails. The B1 LEAK rows pass on main because main blocked them.
- `eval/probes/T-502/lead_probe.py` on the branch: drafts 490, honest_blocked 24, leak_exported 0 (same as main).
- My rprobe, now with 95 leads (the original 80 plus 15 R1 rows), each with `We` and `we`, on main and the branch:
  - **Block on main, export on the branch: 9, all `-based`.** The builder's 4 (`At Acme-based sites,`, `At Leeds-based sites,`, `At Leeds-based Acme sites,`, `For Leeds-based Acme Group,`) plus 5 I added: `For UK-based Acme Group,`, `For Council-based Acme Group,`, `For DWP-based Acme Group,`, `At NHS-based sites,`, `At Council-based sites,`. Nothing else moved toward exporting.
  - Newly blocked: 14. That is 12 leaks (`DWP-Owned sites,`, `-occupied`, `-tenanted`, `Biggest-Ever`, `At Each/All/Many/Some/Any DWP,`, `Across All DWP,`, and `At All Saints and All DWP,` / `At All Saints and Each DWP,`, which shows the exemption doesn't hide a second quantifier) plus `For Both Sides,` and `At Each Other,`.

### B1: closed
`run`, `backed` and `funded` are back in `_LEAD_POSSESS` (`claimcheck.py:5126`), and the suffix group is case-insensitive. All 17 B1 leads from my first review block again with `We` and `we`, as do Title case and all caps (`At Acme-Backed sites,`, `For Council-Funded Acme Group,`, `At Acme-RUN sites,`). Seven of them are now LEAK rows in the t503 tests.

### The `-based` leads: honest location descriptors, accepted
`X-based` says where an organisation or site is. It states no credential, count, possession, endorsement or funding. `fact_triggers` still requires the prefix name (`Leeds`, `UK`, `DWP`) to be in the evidence, and the claim after the comma is still checked on its own. `Evidence-`, `Award-` and `Framework-based` still block. `Council-based Acme Group` and `DWP-based Acme Group` could be read as a weak tie to that body ("based at the council"). That reading is a stretch and the name must be in the evidence, so it is not blocking. Note it beside the suffix list if a real draft ever uses it as an endorsement.

### L1-L4
- L1: closed. `_QUANT_NAMES` exempts All Saints, All Hallows, All Souls and Many Hands, only in the branch of `_proper_lead` for leads with no location noun. The exemption is removed with `sub`, so a second quantifier in the same lead still blocks (probed above). `For Both Sides,` and `At Each Other,` still block. They fail closed, are rare as organisation names, and are accepted.
- L2: closed. `maintained` was removed, so `At Council-maintained schools,` exports again. `At Acme-maintained sites,` exports too, as it does on main (no regression).
- L3: closed. The `NHS-Run` test now pins the lead as blocking, and the outcome no longer depends on the evidence.
- L4: closed. A comment now says why `_LEAD_QUANT_WORD` omits `our` and `own`.

### Low notes (no action needed for merge)
- The build note says `At Short-Run Press,` "blocked on main as well". With the t503 evidence (which names Short-Run Press), it **exports** on main and blocks on the branch, because `-run` is back and the suffix match is now case-insensitive. The test `test_funded_run_descriptors_pinned_blocked[At Short-Run Press,]` fails on main, which confirms this. It is a small new honest block of a real name pattern. It fails closed and is accepted, but correct the note.
- The second assert in `test_quantifier_name_exemption_is_narrow` (`At All Saints DWP,`) passes on main and on the branch through an unrelated rule. It does not exercise `_QUANT_NAMES`. `At All Saints and All DWP,` would make a better row.
