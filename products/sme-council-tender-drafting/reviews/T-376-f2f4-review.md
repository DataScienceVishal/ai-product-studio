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
