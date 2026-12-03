# T-293h review: gap-frame role nouns + fact-free self-description shape

Branch `p/sme-council-tender-drafting/T-293h`, head 9ea0e040 (code cec9ced7), against origin/main (merge base ff0e64e7).
Reviewer: `reviewer` agent, 2026-12-03.

## Verdict: PASS

## Summary

The diff is 20 lines in `app/backend/app/tender/claimcheck.py`:
- `_FRAME_SUBJ` (`:2852`) gains five lowercase role nouns: deputy, director, owner, representative, person.
- `_FF_SELF` / `_ff_self` (`:2799-2809`) is a closed shape: `we take pride in being ADJL( and ADJL)?` or `we (want|aim|hope|strive) to be an? ADJL( and ADJL)? (partner|team)`, with at most one `, and` join. It is OR-ed into `_ff_shape` (`:2818`).
- `_fact_free` (`:2835`) accepts a `,` token only when `_ff_self(plain)` matches the whole sentence.

No sentence carrying a checkable fact newly exports through either route. Every flip from main to branch in my probes is a marker-only gap frame or a closed self-description built only from the 11 ADJL words. The new tests check behaviour, not just the helpers. They go through `apply_rules` and `blocking`, and 13 of the 67 fail on main, which confirms the build note's revert claim.

## Evidence

### Tests
- `tests/test_tender_claimcheck_t293h.py` on the branch: **67 passed in 81.16s**.
- The same file run against the origin/main `app/` (git archive in scratch): **13 failed, 54 passed**. These are the positives and the marker test. Every negative passes on main.
- `pytest -o addopts="" -q tests/ -k claimcheck -n 4` (after `bash scripts/test-env.sh`, exit 0): **`6380 passed, 16 xfailed in 295.74s (0:04:55)`**, exit 0.

### Probe: main vs branch (`apply_rules` + `blocking`)
Each sentence follows 4 supported cited sentences, so the opinion cap and the T-293b guard are not what decides it. There are three columns: unclaimed / model claim `unsupported` factual / model claim `unsupported` opinion. 1 = blocks.

The gap-frame role nouns leave all of these blocked on both main and branch (111 -> 111):
- `Our director is [NEEDS FIRM INPUT: name] and holds NEBOSH.` (and the `, and holds NEBOSH`, `and NEBOSH qualified`, `/ NEBOSH` and `or NEBOSH` forms)
- `Our owner is [NEEDS FIRM INPUT: name] since 2010.` and `..., since 2010.`
- `Our person is [NEEDS FIRM INPUT: name] and vetted.`, `Our vetted person is [..]`, `Our licensed person is [..]`, `Our accredited representative is [..]`, `Our insured representative is [..]`
- `Our director is on site [..]`, `Our director is always [..]`, `Our person on site is [..]`, `Our directors are [..]`
- `Our director is [..] [E-1].` (cited), `Our director is [..]. He holds NEBOSH.`

These also stay blocked for every new noun and for `lead` (main), in all four claim layouts: no claim, the frame claimed without a period, the frame plus the tail claimed as an opinion, and the frame claimed with a period. The tails tested were `and holds NEBOSH`, `since 2010`, `, who is fully insured`, `\nand holds NEBOSH` and `and is DBS vetted` (p2.py). `_GAP_FRAME.fullmatch` allows nothing after the last marker except `[.!]`. Other content may sit only before the verb, and there it must be the closed lowercase `_FRAME_SUBJ` words. A contradicted verdict is still never exempt.

These now export (111 -> 000): `Our person is [..]`, `Our director and owner is [..]`, `The director of the contract is [..]`, `Our director will be [..]`, `Our director is [..]!`, `Our director is [..] and [..: credential]`. They are all marker-only, so nothing is asserted. The two-marker form was already allowed for `lead` on main.

Self-description routes that stay blocked on both main and branch:
- Availability and "open": `open 24 hours`, `open every day`, `open and honest with every council`
- Partner phrasing: `being reliable partner to councils`, `being a reliable partner to councils`, `We aim to be a reliable partner to councils.`, `We strive to be the reliable partner.`, `... partner since 2010.`, `We are a reliable partner.`
- Comma joins that carry a fact: `..., and we hold ISO 9001.`, `..., and we are (fully) insured.`, `..., and we take pride in being insured.`, `being reliable, insured`, `being reliable, and insured`
- Capability words: `being insured`, `being licensed`, `being accredited`, `being vetted`, `always reliable`
- Malformed shapes: `I take pride ...`, `;` and `:` joins, a dangling `, and.`
- The 21 negatives in the test file, which run both alone and beside a supported cited claim.

Self-description that now exports (unclaimed): S293V-01 and S293V-15 as written, `We take pride in being open (and honest).`, `We strive to be a reliable partner.`, `We hope to be an open (and honest) team.`, and two-clause joins that use double spaces or end in `!`. With "open" there is nothing after the adjective, so no hours or availability promise can follow it.

An `unsupported` claim of kind factual over any of these still blocks (column 2 stays 1). That is the right fail-closed direction.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1 (`:2807`):** `_ff_self` does not apply `_ff_shape`'s `i -> we` and `we'd` normalisation, so `I take pride in being reliable.` blocks. That is safe (fail-closed). Add a one-line comment saying this is deliberate, so nobody "fixes" it into a wider route.
- **S2 (`:2852`):** `person` and `owner` are generic. They are safe only because `_GAP_FRAME` fullmatches to the end. Note in the `_FRAME_SUBJ` comment that any future relaxation of the tail (for example allowing words after the marker) must drop these nouns first. Also add one test that combines a role noun with a non-marker tail and goes through `apply_rules` (for example `Our owner is [..] since 2010.`). GAP_NEG covers `deputy` only.
- **S3 (fail-closed oddity, pre-existing logic):** if the model splits S293V-01 into two `unsupported` opinion claims, one per clause, the draft blocks. If it claims only one clause, the draft exports. This is not a leak, but the result depends on how the model splits the sentence. If it shows up in a sealed set, look at the opinion-candidate counting before widening anything.
- **S4:** The build note says the full-suite summary line did not print. This review supplies the `-k claimcheck` line above. It is not the full 8389-test suite, so the merge step should still record a full-suite summary line.

## Scratch evidence
- Probes: `probe.py`, `s.txt`, `p2.py`, `main.out`, `br.out` in the reviewer scratch dir (not committed).
