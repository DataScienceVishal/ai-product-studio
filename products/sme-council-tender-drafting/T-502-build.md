# T-502 build: lead leftovers from T-500 / T-501

Code: `app/backend/app/tender/claimcheck.py` (`_LEAD_POSSESS`, `_SUPERLATIVES`, `_superlative`, `_proper_lead`). Tests: `tests/test_tender_claimcheck_t502.py`, `tests/test_tender_probe_t502.py`.

## Items
1. Client-owned leads. `Their DWP sites,` / `DWP-owned sites,` (and `At Leeds-owned sites,`) now block. `_proper_lead` rejects a lead holding a possessive pronoun (case-aware: lower or Title case, plus all-caps THEIR/YOUR; `mine` left out for mining sites) or a hyphenated possession suffix (`-owned -leased -operated -run -managed -held ...`). The prefix form (`owned-`, `managed-`) was dropped, so `managed-service` is not hit. Generic, no probe strings in code.
2. Superlatives in a proper lead (`Leeds's Biggest premises,`) now block in any case. A FIXED list (`_SUPERLATIVES`), not an "-est" pattern; `top` and `premier` are excluded. `At Budapest sites,`, `At Bucharest office,`, `At Everest sites,`, `At Ernest Bevin sites,`, `At Premier Inn sites,`, `At Mine Rescue sites,` still export (tested).
3. `At El Corte Ingles,`: NOT reproducible on current main. With evidence naming it (with or without the accent) the draft exports; without the name in evidence it blocks (correct, fail closed). The acronym `EL` false block was fixed in T-500 R1 (case-sensitive acronym list). Pinned with 3 regression tests; no code change. If the reviewer has a specific evidence shape that still blocks, it needs that input.
4. F-C probe. The T-494b 50k tail probe is already on main at `eval/probes/T-494b/probe.py` (the T-500 note was wrong that it is missing). Added `eval/probes/T-502/lead_probe.py` (490 lead drafts, about 1 s) and `tests/test_tender_probe_t502.py`: a fast slice of both always runs; the full 50k tail probe runs only with `PROBE_FULL=1` (about 50 s).

## Probe numbers
- Lead probe, main: honest_blocked 24/398, leak_exported 18/92 (the 9 listed leads, with We and we). Branch (first version of the fix): honest_blocked 24, leak_exported 0. All 24 honest blocks are `Like <org>,` and are identical on main (pre-existing, not touched).
- Tail probe (T-494b, 50,091 drafts), main: honest_blocked=4836/7755, leak_exported=0. Branch re-run of the full probe passed in `test_tail_probe_full_no_leak` (leak_exported=0) with the first version of the fix; it was NOT re-run after the coordinator-requested change to a fixed superlative list (that change only narrows what blocks in proper-noun leads, the tail probe has no leads).

## Not done / notes
- `At ITS sites,` / `At HIS sites,` already block on main by another rule; pinned as strict xfail.
- A lead that merely names a client as honest-but-rare (`At Best Western,`) now blocks (`best` is in the list): fail closed.
- Full-suite counts are in the hand-back (recorded after the final push).
