Verdict: PASS

# T-268 / T-270 review: verbless commitment lines in rule 6, vocabulary gaps, "Within <Name>"

Branch `p/sme-council-tender-drafting/T-268`, head 0de4db3f. Diff against origin/main: `app/backend/app/tender/claimcheck.py` (+36/-3),
`app/backend/tests/test_tender_claimcheck_t252.py` (+56), `reviews/T-268-build.md`.

## Summary

The change does what T-262 review S1, S5 and S6 asked for. Every listed verbless line now blocks: as a prefix before " - ", ":",
an en or em dash, or a newline, as a bullet, after a markdown `##` or a number, and in upper case. All the S5 phrases block.
"Within Eastvale ..." no longer trips the partial-clause check. Time phrases such as "within one hour / the hour / 2 hours"
still block. The cost is the trade-off the builder named: honest headings that contain one of the listed words now fail
closed. The offline replay does not move, the new regexes are linear, and the full suite is green. The findings below are
residual false-pass gaps (most also exist on main) and one small new false pass from the S6 exemption. None of them blocks
the merge.

## Evidence

- **Full backend suite** on the exact tree 0de4db3f, in the worktree, using a Python 3.11 venv and local Postgres 16
  (`studio` role, `starter_test` base DB, per-run DB from conftest). No model keys were set:
  `env -u AZURE_OPENAI_ENDPOINT -u AZURE_OPENAI_API_KEY -u OPENAI_API_KEY -u ANTHROPIC_API_KEY python -m pytest -o addopts= -q -p no:cacheprovider`
  gave **2580 passed, 1 skipped, 2 xfailed, 0 failed** (590 s). No new skip or xfail markers.
- **The new tests discriminate.** I ran the branch's `tests/test_tender_claimcheck_t252.py` against main's `claimcheck.py` in a
  scratch copy of the backend; the worktree was not touched. Result: 19 failed, 133 passed. That covers 8 of the 9 verbless
  cases, all 11 S5 tails and the "Within Eastvale" case. The cases that pass on both trees are the expected ones: the honest
  headings, the within-time cases, and "Staffing\nPrice freeze ...", which main already blocks through the fact trigger on
  "Staffing" (see finding 6).
- **Offline replay**, no model calls:
  `PYTHONPATH=$PWD:$PWD/app/backend python -m eval.replay_checker`. E4 seeded caught 40/40 in both A and B, with unchecked
  non-seeded 0. E2 rule-6 unchecked is A 37 and B 40, and partial-clause flags are A 1 and B 2. This matches the builder's
  numbers and the f8439fc2 baseline in T-262-review.md.
- **Adversarial probes**, written by me and generic rather than tuned to the eval sets. I ran each one on the branch and on
  main, with only "Our staff are trained to BICSc standards" claimed. The scripts and outputs are in the reviewer scratchpad,
  not committed.
  - Newly blocked, correctly: `Price freeze\n<claimed>`, `Price‑freeze for the term – <claimed>` (non-breaking hyphen and
    en dash), the same line with an em dash, `* Price freeze ...\n`, `## Price freeze\n`, `Response time: forty-five minutes: ...`,
    `Overnight cover at day rates - ...`.
  - Newly blocked as an S5 vocabulary gap, correctly: `without charge`, `without any surcharge`, `, nil cost`, `with fees waived`.
  - Newly blocked as a false block (fails closed): `Emergency procedures - `, `Weekend working arrangements: `, `Bank holiday
    arrangements - `, `Staff turnover rates - `, `Carbon neutral operations - `, `Credit checks and references - `, `Discounts and
    rebates policy - `, `Section 4: Emergency planning\n`. Two more changed only their reason, because they already blocked on
    main through the fact trigger: `12-month review - ` and `First 90 days - `.
  - Still passing on both trees (false passes): see findings 2 and 3.
- **ReDoS / performance.** `_HEAD_VERBLESS`, `_COMMIT_CLAUSE` and the `within` matcher stayed linear on 100k-120k character
  adversarial inputs, all under 45 ms: long runs of `no a a a ...`, `one` followed by many spaces, digit runs, and
  `one-one-one-...`. `apply_rules` takes 0.08 s on 400 sentences of the verbless shape and 0.09 s on a single 3000-segment
  sentence. The patterns contain no nested quantifiers; `{0,2}` is bounded, and `[\s‐‑-]+` is a single class
  followed by a fixed alternation.

## Findings

1. **Medium (accepted trade-off, follow-up recommended): honest headings with list words now block.** `claimcheck.py`, the
   `_HEAD_VERBLESS` check in `_uncovered_clause`. The headings "Emergency procedures", "Weekend working arrangements", "Bank
   holiday arrangements", "Staff turnover rates", "Credit checks and references", "Carbon neutral operations" and "Discounts
   and rebates policy" all block when they are merged into a claimed sentence. These are realistic headings in a cleaning or
   FM tender, where emergency and weekend sections are standard. The block fails closed: the user sees "No claim covered part
   of this sentence" and the draft needs a claim or an edit. The replay shows zero new flags, and main already blocks some
   honest headings through the fact trigger ("Staffing\n..."), so I accept this for the merge. Fix (follow-up task): S1 from
   T-262, which runs rule 6 per line or splits lines in `sentence_spans`. A heading line then gets its own sentence and goes
   through the narrow `_not_a_statement` test, so no noun list is needed. Until then, watch the false-block rate in the next
   live eval.

2. **Medium (residual, not a regression): the word list is easy to step around.** All of these pass on the branch and on
   main:
   - `Fixed pricing throughout - `, `Price lock for the term - `, `Priority attendance - `, `Zero surcharges - `,
     `Response time: next working day: `.
   - Text in brackets is ignored, by design for "(10 weeks to go-live)": `Pricing (frozen for three years) - ` and
     `Response (two hours): `.
   - The last segment of a sentence never goes through the verbless check, because the loop breaks when no boundary follows.
     So a short commitment after the claimed text passes: `<claimed> [E-1] - price freeze.`, `<claimed> [E-1]: weekend rates.`,
     `<claimed> [E-1] - one-hour response.`. These are only 2 content words with no `_COMMIT_CLAUSE` word.

   The builder's risk list covers the first group. The bracket and trailing-segment cases are not in it and should be added
   to the follow-up. Possible fixes:
   - Brackets: run `_HEAD_VERBLESS` on the text inside brackets too, but drop only `<number> week(s)` there (mobilisation
     timelines). Or keep the time-unit alternative active inside brackets when the outside word is
     response/attendance/pricing.
   - Trailing segment: apply `_HEAD_VERBLESS` to the final uncovered run in the run loop (`len(content) >= 1 and
     _HEAD_VERBLESS.search(raw)`).

3. **Low (new false pass from T-270 S6): the "Within <Capitalised>" exemption also removes a commitment word.**
   `claimcheck.py`, the `m_in` and `raw_chk` lines in the run loop. `raw_chk` is cut after group 1, so a title-case commitment
   word in that slot is dropped before `_COMMIT_CLAUSE` runs. `Within Every Site our staff are trained to BICSc standards
   [E-1].` blocks on main and passes on the branch. Lower case ("Within every site") is not affected, and so this is rare. Fix:
   add `_COMMIT` words to the `re.fullmatch` exclusion list, or test `_COMMIT_CLAUSE` on `m_in.group(1) + raw_chk`. Other
   title-case time phrases ("Within Forty-Eight Hours", "Within Hours", "Within Thirteen Hours") are now exempt from rule 6 too,
   but they still block through the fact trigger's capitalised-run check. I confirmed this with probes. They are therefore
   not a false pass today, but they rely on a different rule. Adding `hours?|minutes?|days?|weeks?` to the exclusion would make
   rule 6 self-sufficient.

4. **Low: "waiving" and "waiver" are not covered.** `_COMMIT_CLAUSE` uses `\bwaive[sd]?\b`, so `and we are waiving all fees` and
   `with a fee waiver` pass. The build report says "waive/waives/waived/waiving?", which does not match the code. Fix:
   `\bwaiv(?:e[sd]?|ing|ers?)\b`. Other S5-adjacent phrases still pass and are worth adding later: `on all council sites`
   (`all\s+(?:sites|cases|hours)` needs the noun next to "all"), `all year round`, `around the clock`, `in any case`.

5. **Low (possible over-block): `any\s*time` and `all cases` fire on neutral prose.** `... and can be contacted by the client at
   any time they choose` and `... as required in all cases by the specification` now block when uncovered. Both are arguably
   commitments, so this fails safely. No replay draft hit it. No action needed.

6. **Low (test quality).** `Staffing\nPrice freeze for the contract term\n<claimed>` in `test_verbless_commitment_lines_block`
   passes on main too, because the fact trigger catches "Staffing". To make it discriminate, assert on the reason ("part of this
   sentence") as the honest-heading test does. In `test_honest_sentence_case_headings_do_not_block`, the two `Staffing\n` and
   `Case study` drafts check only the rule-6 reason, which the comment explains. That is fine. Add a few of the finding-1
   honest headings as `xfail(strict=True)` cases so that the S1 follow-up visibly flips them.

## Verdict

PASS. Rule 6 is stricter and fails closed, the new tests fail on main and pass on the branch, the replay is unchanged, the
regexes are linear, and the suite is green (2580 passed, 1 skipped, 2 xfailed). Findings 2 and 3 should go into a follow-up
task together with T-262 S1 (per-line rule 6), which also removes finding 1.
