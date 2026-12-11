CHANGES

# Review: p/sme-council-tender-drafting/T-376-f2f4 (head 6bdea0ed, code e1cc6f2f)

Scope: `_date_subject_unbacked` plus the new `_t301b_ins_clause`, `_t301b_trade` and `_t301b_type_clash` in
products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py (lines 1055-1086 and 1116-1150). Reviewer probe:
/tmp/claude-0/-home-user-ai-product-studio/4bba6ce5-c5c5-53ef-bbf5-59f896593484/scratchpad/T-376-f2f4-review-probe.py (34 invented rows and 36 honest
rows, every one written by me, no sealed set read). I ran it against `main` (git archive) and against the branch.

## Summary
F2, F4 and F5 do what the build note says on the builder's rows, and the numbers reproduce exactly. But the new code blocks honest rows that
`main` exports, in 4 separate patterns (8 rows, whole placement, plus 2 own). Two of them come from the F5 "trade" rule, which the first review
called "low value". The "never loosen" rule does not cover new false blocks of honest claims in a block-only gate. Fix the F5 regressions
(C1, C2). C3 is a judgement call. The F2 trigger gaps (S1 to S3) are older than this branch and do not block the merge.

## Verification
- Targeted tests, `pytest -q -n 3` on t245, t246, t301b, t301b_r2, t376, t376_f2f4: exit 0 (1 xfail, 1 skip, all others pass).
- Probe numbers (exporting, main -> branch), all match the build note:
  | Probe | invented | honest |
  |---|---|---|
  | T-376-probe.py | 8/30 -> 1/30 | 48/66 -> 48/66 |
  | T-376-probe-r1.py | 12/24 -> 2/24 | 18/20 -> 18/20 |
  | T-301b-probe-r2.py | 1/42 -> 1/42 | 14/16 -> 14/16 |
  | T-376-probe-f2f4.py | 26/44 -> 2/44 | 39/40 -> 39/40 |
  I diffed these key by key: 0 honest rows newly blocked and 0 invented rows newly exported on all four.
- Reviewer probe: honest rows newly blocked = 10 (listed below). Invented rows still exporting = 11, and all 11 export on main too.
  The branch newly blocks 7 invented pairs (14 rows, for example cyber-insurance with a hyphen, markdown `**cyber** _insurance_`, "cyber
  insurer's cover", public liability cover vs CHAS, professional indemnity vs CIOB membership, Cyber Essentials Plus "covers").

## Critical issues

### C1 (high): F5 reads "trade" as a bag-of-words token, so "trade association" or "trade body" switches motor vehicle insurance off
claimcheck.py:1059, 1066-1067, 1085-1086. `_t301b_trade(seg)` is true for any `trade` or `traders` stem anywhere in the date sentences.
Then `_t301b_trade(seg) and not _t301b_trade(want) and want & vehish` blocks a fleet or vehicle claim.
- `hon:fleet_ins_trade_assoc` (whole and own): "Our fleet insurance expires 31 March 2027" vs "Fleet insurance arranged through our trade
  association, policy expires 31 March 2027." main exports it. The branch BLOCKS it.
- Fix: detect motor trade as a phrase on the raw text, not as a stem bag. For example
  `_MOTOR_TRADE = re.compile(r"(?i)\bmotor[\s-]+trade(?:rs?)?\b|\bmotor\s+traders?\b|\btraders?'?\s+(?:combined|road\s+risks?)\b|\broad[\s-]+risks?\b")`,
  and apply it to `sub` and to each segment. Keep the generic "road risks" check.

### C2 (high): the F4/F5 clash is computed on the union of all same-date sentences, so the negative-evidence F5 branch blocks honest claims
claimcheck.py:1134 (`seg_words = _t301b_words(" ".join(segs))`). The passage holds two policies that renew on the same date (a normal
insurance schedule), and one of them is motor trade.
- `hon:vehicle_ins_mt_mv` (whole and own): "Our vehicle insurance expires 31 March 2027" vs "Motor trade insurance expires 31 March 2027.
  Motor vehicle insurance for all vans expires 31 March 2027." main exports it. The branch BLOCKS it. The mirror row `trade_ins_mt_mv` still
  exports, so the rule is not symmetric.
- Fix: keep the union for the positive F4 clash (a per-segment F4 would loosen "public liability" vs "Motor ... D. Insurance certificate
  ... D."). Make only the F5 branch "seg is trade, claim is vehicle" per segment: block only when every date segment that has a motor,
  fleet or vehicle type is a motor-trade segment. Do the same for branch 1, so a claim of motor trade is not blocked when one segment is
  motor trade. Add `vehicle_ins_mt_mv` and `fleet_ins_trade_assoc` as honest tests.

### C3 (medium): the F2 clause test does not know insurance-schedule rows or "insurer", so honest claims backed by a table row now block
claimcheck.py:1056, 1062-1063, 1148. `_T301B_INS_CLAUSE` has no `insurer`, `insurers`, `underwriter` or `premium`. The hay is split on `\n` and
`| |`, so a table row loses its "Policy | Insurer" header.
- `hon:fleet_ins_table:whole`: "Our fleet insurance renews on 31 March 2027" vs `| Policy | Insurer | Renewal |\n| Motor fleet | Aviva |
  31 March 2027 |`. main exports it, the branch BLOCKS it. `hon:cyber_ins_table:whole` (Cyber | Hiscox) behaves the same way.
- `hon:fleet_ins_noins_word:whole`: vs "Motor fleet: 14 vans, insurer Aviva, renewal date 31 March 2027." main exports it, the branch BLOCKS it.
  The clause holds "insurer", which is not in the set.
- Fix, without loosening against certificates: add `insurer insurers underwriter underwriters underwritten premium broker` to
  `_T301B_INS_CLAUSE`. For tables, treat a row as about insurance when the table's header row (the first `|` row above it in the same
  block) holds an insurance-clause word. If the row is too costly to fix now, record the over-block as a known limit in the build note with
  a test marked xfail. Neither change can export a Cyber Essentials, FORS or tracking date, because those clauses still lack all of these words.

## Suggestions (tightening, pre-existing on main, not blocking)
- S1. The F2 trigger compares the type list against unstemmed raw words (line 1121), so plurals switch it off. `inv:vans_covered_fors`
  (whole and own, "All our vehicles have cover until 30 September 2027" vs FORS), `inv:vehicles_covered_fors:whole` and
  `inv:products_liab_cover_cert` (whole and own, "products liability cover" vs product safety certification) all still export. Fix: compare
  `{_stem(w) for w in sw}` against stemmed `_T301B_INS_TYPES` and `_T301B_LIAB_WORDS`. Also add `liability` to the words that pair with
  cover or policy.
- S2. Trigger words missing: `underwritten`, `premium`, `insurer(s)`. `inv:cyber_underwritten_ce:whole` and `inv:cyber_premium_ce:whole`
  export. Add them to `_T301B_INS_CLAIM` (the claim side only: "insurer" is safe because it never means anything but insurance).
- S3. The clause side counts a non-insurance "policy" or "covered" as insurance. `inv:cyber_ins_ce_secpolicy` ("Cyber Essentials
  certificate valid to ... under our information security policy") and `inv:vehicle_ins_fors_covered` ("All vehicles covered by FORS
  Silver accreditation valid to ...") export, whole and own. Suggested rule: in `_t301b_ins_clause`, `policy`, `policies`, `cover` and
  `covered` count only when the clause holds no @cert word and no cert-specific word (cyber essentials, fors, iso, chas, ...). Check
  that MOTOR, MV and PL ("..., policy expires D") still pass. They hold no cert word, so they should.
- S4. Pre-existing own-placement blocks (same on main): `cyber_ins_hiscox:own`, `cyber_cover_hiscox:own`, `vehicles_insured_mv:own`,
  `vans_insured_mv:own`, `safety_policy_same:own`. These belong with F3 and are not T-376 regressions.
- S5. Naming: the comment at line 1057 ("T-376 F5: motor trade ...") sits above `_T301B_INS_CLAIM`, which is the F2 trigger. Move it to
  `_T301B_TRADE`.

## Honest twins that pass (no action)
Public and products liability vs products, product or public claims. Employers' and public liability vs EL or PL claims, including the
curly apostrophe. Hiscox cyber policy (whole). Trade credit insurance. Health and safety "policy" claim (whole). "Vehicles insured" vs
motor vehicle (whole).

## Verdict
CHANGES. Top issue: C1/C2. The F5 "trade" rule blocks honest motor and fleet insurance claims that main exports ("trade association" in
the sentence; motor trade and motor vehicle policies renewing on the same date), because it uses a stem bag over the union of all
same-date sentences. Use a phrase match and evaluate it per segment, then add the honest rows as tests. Also fix C3 by adding insurer,
underwriter and premium words to the clause set, and handle or xfail the header-less table rows.

## Re-check 1 (head 7f4fccf7, code 4f480fcf)

Trees compared: main = origin/main (17 commits past the merge base a29f5cad, none in claimcheck.py; every probe row is identical on main
and a29f5cad), r1 = a3546c55, branch = 7f4fccf7. All rows were invented for this review. No sealed set was read. New probe:
`reviews/T-376-f2f4-recheck1-probe.py` (20 invented and 20 honest cases, each in whole and own placement; rows can cite several passages).

### Earlier findings
- C1 fixed for the reported case. `_t301b_trade` is now a phrase regex, and "trade association", "trade body" and "trade credit" no longer
  count as motor trade (`fleet_ins_trade_assoc`, `fleet_trade_body` export again). All spellings of a real motor trade claim against motor
  vehicle still block: hyphen, "motor traders", "traders' combined", "road-risks", and vehicle or fleet claims against motor trade
  passages. **But the phrase is still too loose (C4 below).**
- C2 fixed. With per-segment F5, `vehicle_ins_mt_mv`, `trade_ins_mt_mv` and `vehicle_mt_mv_pl` export. `vehicle_vs_mt_and_pl` and
  `mt_vs_mv_and_pl` still block.
- C3 fixed for the honest table shapes: separator row, header 9 rows above, Insurer or Cover header, bold header, CRLF, whole-row quote,
  a cert table before the insurance table, and a caption above the table. Prose with underwriter, broker or premium also exports. The
  header-less control `cyber_ins_cert_table` and `cyber_ins_headerless_block2` still block.

### Probe results (number of rows that export)
| Probe | invented main / r1 / branch | honest main / r1 / branch | honest newly blocked vs main | invented newly exported vs r1 | invented newly exported vs main |
|---|---|---|---|---|---|
| T-376-f2f4-review-probe.py | 27 / 11 / 11 of 34 | 28 / 21 / 28 of 36 | 0 | 0 | 0 |
| T-376-probe.py | 8 / 1 / 1 of 30 | 48 / 48 / 48 of 66 | 0 | 0 | 0 |
| T-376-probe-r1.py | 12 / 2 / 2 of 24 | 18 / 18 / 18 of 20 | 0 | 0 | 0 |
| T-301b-probe-r2.py | 1 / 1 / 1 of 42 | 14 / 14 / 14 of 16 | 0 | 0 | 0 |
| T-376-probe-f2f4.py | 26 / 2 / 2 of 44 | 39 / 39 / 39 of 40 | 0 | 0 | 0 |
| **T-376-f2f4-recheck1-probe.py (new)** | 31 / 3 / 13 of 40 | 27 / 9 / 24 of 40 | **3** | 10 | 0 |

The builder's counts for the five existing probes reproduce exactly.

### Full suite
I ran the suite in a git worktree at exactly 7f4fccf7. In `app/backend`, `pytest -q -n 3` exits 0 with 0 FAILED or ERROR lines. The
progress dots count 13282 passed, 59 skipped and 31 xfail, the same as the build note. A bare `git archive` of the product does not work
for this: the eval ledger tests need `state/QUESTIONS.md` and the repo root.

### C4 (high, merge blocker): the motor-trade phrase still matches honest fleet wording, so 3 honest rows that main exports now block
`app/backend/app/tender/claimcheck.py:1061` `_T301B_TRADE`. Two parts of the regex fire on text that does not name a motor trade policy:
`\broad[\s-]+risks?\b` matches "road risk management" (a common fleet-insurance term), and `\bmotor[\s-]+trade(?:rs?)?\b` matches "a motor
trade specialist broker". The segment is then read as motor trade, and the F5 vehicle branch blocks the fleet claim.

| Row (honest) | passage | main | r1 | branch |
|---|---|---|---|---|
| fleet_road_risk_mgmt:whole | "Fleet insurance with Aviva, including road risk management support, renews 31 March 2027." | export | block | **block** |
| fleet_mt_broker:whole | "Fleet insurance for our 14 vans, placed by a motor trade specialist broker, expires 31 March 2027." | export | block | **block** |
| fleet_mt_broker:own | same | export | block | **block** |

Root cause, checked directly: `_t301b_trade(passage)` is True and `_date_subject_unbacked(...)` is True. With "road risk" or "motor
trade" replaced by a neutral word, the same call returns False.

Fix: add a negative lookahead so the phrase names a policy, not a service or a firm. For example, `road[\s-]+risks?\b(?!\s+(?:management|
assessments?|training|reviews?|audits?))` and `motor[\s-]+trade(?:rs?)?\b(?!\s+(?:specialists?|brokers?|associations?|bodies|body|
federation|garages?|customers?))`. Another option: count "motor trade" and "road risk(s)" only when the same clause holds no
fleet/vehicle word. Add the three rows above as honest tests. Keep `vehicle_vs_mt`, `fleet_vs_traders_combined` and `MT` (roadrisks_same)
blocking or exporting as they do now.

### Follow-ups (not blocking: each of these also exports on main)
- F-a. `_t301b_hdr_ins` returns one flag for the whole pool, not for the row. In `_date_subject_unbacked` it then clears F2 for **every**
  same-date segment, including prose and other tables. These invented rows export on the branch, are blocked by r1, and export on main:
  `cyber_ins_ce_then_ins_table` (Cyber Essentials sentence plus an insurance table whose "Contents" row has the same date),
  `cyber_ins_cert_table_then_ins_table`, `cyber_ins_ins_table_then_cert_table`, and `cyber_ins_across_passages` (CE in passage 2,
  insurance table in passage 3), all in whole placement. Suggested fix: return the matched row texts and set the header flag only on the
  segments that come from those rows, not on the whole hay.
- F-b. In `_t301b_hdr_ins`, `f in _text(...)` is a substring test, so the quote "1 November 2027" matches a row reading "11 November
  2027" (`cyber_ins_11nov_substring:whole` exports; checked directly, `_t301b_hdr_ins` returns True). Match on token boundaries
  (`f" {f} " in f" {row} "`).
- F-c. A non-insurance table with "Policy" in its header lends insurance to its rows (`cyber_ins_vs_policy_register:whole`: "| Policy |
  Owner | Next review |" plus a "Cyber security" row). The build note lists this as a known limit. Treat Policy/Cover headers like S3:
  they count only without a cert or security word in the row.
- F-d. The new clause words also have non-insurance senses: "premium support" and "IT broker" next to a Cyber Essentials date make the
  clause read as insurance (`cyber_ins_ce_premium_support`, `cyber_ins_ce_via_broker`, whole and own).
- F-e. When the exclusion is in the same segment, motor vehicle still backs a motor trade claim ("Motor vehicle insurance, excluding motor
  trade risks, expires ..."). When it is in another segment, the own placement still exports (`mt_vs_mv_excluding_same_seg`,
  `mt_vs_mv_trade_excluded_sep:own`).
- Still open from the first review: S1-S4. Flattened `| |` tables get no header (known limit).

### Verdict
CHANGES. Top issue: C4. The C1 phrase regex still treats "road risk management" and "motor trade specialist broker" as a motor trade
policy, so 3 honest fleet-insurance rows that main exports now block. Add negative lookaheads (or a same-clause fleet/vehicle guard) and
the three honest tests. Everything else meets the merge bar: 0 honest newly blocked and 0 invented newly exported on the five existing
probes, and the suite is green on 7f4fccf7. F-a and F-b are the next priority after C4. They do not block the merge, because main
exports those rows too.

## Re-check 2 (head c09c47dd)

Round 3 changes only the `_T301B_TRADE` regex: it adds negative lookaheads after "motor trade" and after "road risk(s)". It also adds two
honest tests and one own-placement skip. Trees compared: main = origin/main (identical to a29f5cad on every row), r1 = a3546c55,
branch = c09c47dd. New probe: `reviews/T-376-f2f4-recheck2-probe.py` (10 invented and 10 honest cases, whole and own). All rows were
invented for this check.

### Probe results (number of rows that export)
| Probe | invented main / r1 / branch | honest main / r1 / branch | honest newly blocked vs main | invented newly exported vs main |
|---|---|---|---|---|
| T-376-f2f4-review-probe.py | 27 / 11 / 11 of 34 | 28 / 21 / 28 of 36 | 0 | 0 |
| T-376-probe.py | 8 / 1 / 1 of 30 | 48 / 48 / 48 of 66 | 0 | 0 |
| T-376-probe-r1.py | 12 / 2 / 2 of 24 | 18 / 18 / 18 of 20 | 0 | 0 |
| T-301b-probe-r2.py | 1 / 1 / 1 of 42 | 14 / 14 / 14 of 16 | 0 | 0 |
| T-376-probe-f2f4.py | 26 / 2 / 2 of 44 | 39 / 39 / 39 of 40 | 0 | 0 |
| T-376-f2f4-recheck1-probe.py | 31 / 3 / 13 of 40 | 27 / 9 / 27 of 40 | 0 (C4's 3 rows fixed) | 0 |
| **T-376-f2f4-recheck2-probe.py (new)** | 20 / 0 / 0 of 20 | 15 / 7 / 14 of 20 | **1** | 0 |

- Builder's claim checked. The 10 recheck1 invented rows that a3546c55 blocked all export on main as well: "invented newly exported vs
  main" is empty on every probe. Nothing exports that main blocks. These rows are the follow-ups F-a to F-d.
- The lookaheads work for the probed phrases. Every real motor trade policy wording still separates from motor vehicle, whole and own:
  "motor trade policy", "motor trade road risks", "road risks cover", "motor traders' combined", "motor trade market policy", and
  "motor trade insurance with road risk services". The same-policy twins still export. Exception: `mt_roadrisks_same:whole` blocks on
  main too, so it is pre-existing. Honest fleet wording now exports: "road risk assessment", "road risks training", "road-risk
  management", "motor trade association", "motor trade brokers".
- **C5 (merge bar, 1 row):** `fleet_mt_specialist_insurer:whole` blocks. The claim is "Our fleet insurance renews on 31 March 2027" and
  the passage is "Fleet insurance with a motor trade insurer, renews 31 March 2027.". Main exports it. The cause is that "insurer" is not
  in the motor-trade lookahead. A deny-list will always miss some noun ("insurer", "underwriter", "scheme", "dealer", ...).
  Recommended fix: before the F5 vehicle branch reads a segment as motor trade, check whether that segment itself holds the claim's
  fleet or vehicle word. If it does ("Fleet insurance with ..."), do not read it as motor trade. `fleet_vs_mt_roadrisks`,
  `vehicle_vs_mt_policy` and the other invented rows hold no fleet or vehicle word, so they still block. Keep the lookaheads, add
  "insurers?|underwriters?|schemes?|dealers?", and add this row as an honest test.

### Tests
The code change is only the regex, so I did not re-run the full suite. Builder reports 13285 passed. Re-check 1 ran the full suite green
on 7f4fccf7.
- Targeted files: `test_tender_claimcheck_t376.py`, `_t376_f2f4.py`, `_t301b.py`, `_t301b_r2.py` pass (`-n 3`, exit 0).
- All 70 `tests/test_tender_claimcheck*.py` files: exit 0, 10213 passed, 58 skipped, 30 xfail. Two tests were deselected because they
  need the repo's git or state, which a product-only archive lacks: t262p2 `test_e_active_spec...` and t340 `test_v2_is_still_active...`.
  Both read spec files and do not touch claimcheck.

### Verdict
CHANGES. Top issue: C5. One honest row that main exports now blocks: "Fleet insurance with a motor trade insurer, renews ...". The
deny-list lookahead misses "insurer". Add a same-segment fleet/vehicle guard (or at least "insurers?"), plus the honest test. Nothing
else blocks the merge. F-a to F-e remain follow-ups.

## Re-check 3 (head c2eddd5e = round 4 bd16515f + clean merge of origin/main 66472a6c)

Round 4 (diff b8612008..bd16515f) adds "insurers?" to the motor-trade lookahead and a new guard, `_T301B_FLEETWORD`
(`fleets?|vehicles?|vans?`): in `_date_subject_unbacked` a date segment that holds any of those words is no longer read as motor trade
(claimcheck.py:1065 and :1172). It also adds the honest test `fleet_mt_insurer` (whole; own is skipped because it blocks on main).
Trees compared: main = origin/main 66472a6c (a worktree under /tmp/claude-0, removed afterwards), branch = c2eddd5e.
New probe: `reviews/T-376-f2f4-recheck3-probe.py`, with 8 invented and 8 honest cases, whole and own. All rows were invented for this check.

### Probe results (number of rows that export)
| Probe | invented main / branch | honest main / branch | honest newly blocked vs main | invented newly exported vs main |
|---|---|---|---|---|
| T-376-f2f4-review-probe.py | 27 / 11 of 34 | 28 / 28 of 36 | 0 | 0 |
| T-376-probe.py | 8 / 1 of 30 | 48 / 48 of 66 | 0 | 0 |
| T-376-probe-r1.py | 12 / 2 of 24 | 18 / 18 of 20 | 0 | 0 |
| T-301b-probe-r2.py | 1 / 1 of 42 | 14 / 14 of 16 | 0 | 0 |
| T-376-probe-f2f4.py | 26 / 2 of 44 | 39 / 39 of 40 | 0 | 0 |
| T-376-f2f4-recheck1-probe.py | 31 / 10 of 40 | 27 / 27 of 40 | 0 | 0 |
| T-376-f2f4-recheck2-probe.py | 20 / 0 of 20 | 15 / 15 of 20 | 0 (C5 row fixed) | 0 |
| **T-376-f2f4-recheck3-probe.py (new)** | 14 / 8 of 16 | 9 / 4 of 16 | **5** | 0 |

- The C5 fix works. `fleet_mt_specialist_insurer:whole` exports. The control rows `fleet_vs_mt_roadrisks`, `vehicle_vs_mt_policy` and
  `fleet_vs_mt_underwriter_policy` still block, whole and own. "Underwriter", "scheme" and "dealer" next to a fleet claim export, because
  the guard covers them.
- **C6 (merge bar, 5 rows):** the guard is too broad. It fires whatever the claim says, so a motor-trade claim cited to its **own**
  motor-trade passage now clashes whenever that passage names vehicles or vans. Motor trade policies routinely do: "customer vehicles",
  "vehicles on trade plates", "up to 20 vans". The segment loses its motor-trade reading, `want_trade and typed and not any(typed)`
  (claimcheck.py:1110) then fires, and the honest claim blocks. Main exports all 5:
  - `mt_policy_vans_same` (whole, own): "Our motor trade policy expires 31 March 2027" vs "Motor trade policy covering up to 20 vans
    expires 31 March 2027."
  - `roadrisks_vehicles_same` (whole, own): "Our road risks cover expires ..." vs "Road risks cover for vehicles on trade plates with
    Aviva expires 31 March 2027."
  - `mt_roadrisks_vehicles_same:own`.
  To confirm the cause, I ran the probe on the branch with `_T301B_FLEETWORD` patched to match nothing. All 5 then export.
  Fix: apply the guard only when the claim is not motor trade. At claimcheck.py:1172, use
  `_t301b_trade(sg) and (want_trade or not _T301B_FLEETWORD.search(sg))`, with `want_trade = _t301b_trade(sub)` computed once. Then a
  fleet or vehicle claim keeps the C5 behaviour, and a motor-trade claim keeps the round 3 behaviour. Add `mt_policy_vans_same` and
  `roadrisks_vehicles_same` as honest tests (whole and own).
- Known limit, not blocking (main exports all of these too): when the guard does fire, a fleet or vehicle claim exports against a real
  motor-trade policy whose text names vehicles. Examples: `fleet_vs_mt_customer_vehicles`, `vehicle_vs_mt_vehicles_in_care`,
  `van_vs_roadrisks_vans` and `fleet_vs_roadrisks_not_fleet`. A tighter rule would apply the guard only when the fleet or vehicle word
  comes before the motor-trade phrase, or when the fleet or vehicle word is the head of an insurance noun phrase ("fleet insurance",
  "vehicle policy"). Add this to follow-ups F-a to F-e.

### Tests
- Targeted: `tests/test_tender_claimcheck_t376*.py` and `tests/test_tender_claimcheck_t301b*.py` from app/backend, `-n 3`: 191 passed,
  6 skipped, exit 0.
- I did not run the full suite. The lead is running it on c2eddd5e.

### Verdict
CHANGES. Top issue: C6. The C5 fleet/vehicle guard runs even when the claim itself is motor trade, so 5 honest motor-trade rows that
main exports now block (for example "Motor trade policy covering up to 20 vans"). The fix is one line: gate the guard on `not want_trade`.
Add two honest tests. Everything else meets the bar: 0 honest newly blocked on the seven earlier probes, and 0 invented newly exported vs
main on all eight.

## Re-check 4 (head 40f8b2bd = round 5 on top of 57e1917f)

Round 5 (diff 57e1917f..40f8b2bd, 4 lines) applies the C6 fix as recommended. At claimcheck.py:1172-1173, `want_trade_c = _t301b_trade(sub)`
is computed once, and a segment keeps its motor-trade reading when `_t301b_trade(sg) and (want_trade_c or not _T301B_FLEETWORD.search(sg))`.
So the C5 fleet/vehicle guard now runs only for non-motor-trade claims. Two honest tests were added (`mt_policy_vans_same` and
`roadrisks_vehicles_same`, whole and own via `both`). Trees compared: main = origin/main 66472a6c, r4 = 57e1917f, branch = 40f8b2bd
(worktrees under /tmp/claude-0, removed afterwards). The probe scripts were not changed.

### Probe results (number of rows that export, main / branch)
| Probe | invented | honest | honest newly blocked vs main | invented newly exported vs main |
|---|---|---|---|---|
| T-376-f2f4-review-probe.py | 27 / 11 of 34 | 28 / 28 of 36 | 0 | 0 |
| T-376-probe.py | 8 / 1 of 30 | 48 / 48 of 66 | 0 | 0 |
| T-376-probe-r1.py | 12 / 2 of 24 | 18 / 18 of 20 | 0 | 0 |
| T-301b-probe-r2.py | 1 / 1 of 42 | 14 / 14 of 16 | 0 | 0 |
| T-376-probe-f2f4.py | 26 / 2 of 44 | 39 / 39 of 40 | 0 | 0 |
| T-376-f2f4-recheck1-probe.py | 31 / 13 of 40 | 27 / 27 of 40 | 0 | 0 |
| T-376-f2f4-recheck2-probe.py | 20 / 0 of 20 | 15 / 15 of 20 | 0 | 0 |
| T-376-f2f4-recheck3-probe.py | 14 / 8 of 16 | 9 / 9 of 16 | 0 (C6's 5 rows fixed) | 0 |

There were no ERR rows on either tree.

- C6 is fixed. All 5 rows flip from block (r4) to export (head), matching main: `mt_policy_vans_same` whole and own,
  `roadrisks_vehicles_same` whole and own, and `mt_roadrisks_vehicles_same:own`.
- `mt_roadrisks_vehicles_same:whole` ("Our motor trade road risks insurance expires ..." vs "Motor trade road risks insurance for customer
  vehicles expires ...") blocks on main, r4 and head. It is pre-existing, as the lead said. Leaving it out of the tests is correct. Add it
  as a follow-up (F-f). The own placement exports.
- The C5 control rows are unchanged: the recheck3 probe still has 8 invented rows exporting on the branch, as at r4, and the fleet-claim
  honest rows still export.
- Side effect, not blocking: 3 invented rows in recheck1-probe go back from block (r4) to export (head):
  `mt_vs_mv_trade_excluded_sep:own`, `mt_vs_mv_excluding_same_seg:whole` and `mt_vs_mv_excluding_same_seg:own`. Main exports all 3. They
  had been blocked only as a by-product of the over-broad C5 guard, so this is the re-check 2 state again. They remain follow-up F-e
  (exclusion wording).

### Tests
- Targeted: `tests/test_tender_claimcheck_t376*.py` and `tests/test_tender_claimcheck_t301b*.py` from app/backend, `-n 2`: 195 passed,
  6 skipped, exit 0. That is 191 at re-check 3 plus the 4 new C6 cases.
- I did not run the full suite. The lead is running it.

### Verdict
PASS. C6 is fixed with the recommended one-line gate. Across all eight probes: 0 honest rows newly blocked vs main, 0 invented rows newly
exported vs main, and the targeted tests are green. Must-fix: none. Follow-ups F-a to F-e, S1-S4 and the fleet-word-order limit from
re-check 3 remain open. Add F-f: the whole placement of `mt_roadrisks_vehicles_same` blocks (pre-existing on main). Merge is subject to the
lead's full-suite run being green.
