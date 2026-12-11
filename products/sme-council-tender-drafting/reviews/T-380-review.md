PASS

# T-380 review: DOD.md (Sellable gap audit), sme-council-tender-drafting

Reviewer, 2026-12-11, read-only. Checked `DOD.md` against `playbooks/definition-of-done.md` at main `75024bed` (the audit cites `609cd427`; the cited files have not changed in ways that affect the rows). I did not re-run pytest: the local Postgres could not be started under the session's sandbox permissions (initdb as `postgres` cannot reach the scratch dir). Instead I confirmed that every cited test function exists in the cited file (35 of 35 found) and read the cited code lines.

The audit is accurate. Every status is right except one, and the ranking is sensible. The changes below are small text corrections. They matter because a DOD's evidence must be exact, and one row says tests were "run" when they were not.

## Coverage

Complete. All 23 checklist bullets are present. Section 6 bullet 2 is split into two rows (demo script, sales sheet), and two selling-locked rows are added, which gives 26. The counts (10 PASS / 10 PARTIAL / 4 GAP / 2 N-A) match the table.

## PASS rows verified

- Sign-up/sign-in: argon2id `app/backend/app/security.py:19`; `session_days=7` `config.py:63`; expiry set at `routes/auth.py:84-85`; all 6 cited tests exist in `tests/test_auth.py`. OK.
- Tenant isolation: the 8 cited tests exist. OK on status. Evidence wording is wrong (see R1).
- Mock adapter contract tests: `billing.py:102` Protocol, `:160` MockBilling, `:248` StripeBilling; the contract tests exist in `test_billing.py`. OK.
- Never live mode: OK, and stronger than cited. `billing.py:255-256` raises on any key that is not `sk_test_`/`rk_test_`, and `tests/test_cookies_and_limits.py:116` checks it. See R3.
- Logs: `logs.py:21` `request_id_var`, `:47` `JsonFormatter`; the 3 cited tests exist. OK.
- Health, rate limit, AI cap: `health.py:17/24`; all cited tests exist. OK. One test, `test_tender_ai.py::...daily_cap`, was not in runs A or B (R1).
- Data inventory/delete: `app/DATA.md` (66 lines); `routes/account.py:29,56,81`; `maintenance.py:74`; the tests exist. OK. `test_tender_ai.py::test_purge...` was not run (R1).
- Privacy/terms DRAFT: `legal.tsx:7,14,43`; routes in `App.tsx:10,66`. OK on status. The "Missing" text is wrong (R2).
- Demo script and sales sheet: OK. `reviews/demo-check-20261211.md` starts with CHANGES, but its re-check at line 49 is PASS (commit `1c2067df`). The audit says "not read in depth"; it should cite the re-check PASS.

## Rows to correct

- **R1 (evidence wrong, status stays): Tenant isolation, health/caps, data inventory rows.** The tenancy row says `tests/test_tender_ai.py::test_the_cache_is_per_tenant` was "in runs A and B, green". `test_tender_ai.py` is in neither run A nor run B (see the run lists in "Tests I ran"). The same applies to `test_app_budget_writes_ai_usage_and_refuses_over_the_daily_cap` and `test_purge_removes_only_ai_cache_rows_older_than_90_days`, which are cited as "all green". Fix: either run `tests/test_tender_ai.py` and add it to the run log, or mark those three as "exists, not re-run". The statuses still hold on the tests that were run.
- **R2 (stale Missing text): Privacy and terms row, and ranked gap 12.** The row says the text is "the starter's generic wording" and asks to "check it mentions tender documents, staff names in evidence, and Azure OpenAI". `legal.tsx:12-39` already covers all of these. It names tender and evidence documents ("these may name your staff"), Azure OpenAI as a processor, the France Central region, signer emails in exports, and 90-day evidence and AI-cache retention. What is really left is narrow: the Terms are two sentences, there is still a placeholder support address ("the support address each product lists here"), and the Azure OpenAI deployment type is unstated. Rewrite gap 12 to cover those items only.
- **R3 (stale Missing text): Never live mode row.** "R17 ... I did not verify it was closed." The test the row cites, `test_hardening.py:984 test_stripe_test_mode_plans_get_trial_limits_until_selling_unlocks`, is the R17 fix (`LIMITED_PROVIDERS` includes `stripe`, `billing.py:58-61`). Say R17 is closed by that test.
- **R4 (status GAP -> PARTIAL): Hosting-move plan row.** The evidence says grep "finds nothing relevant", but `app/infra/README.md:347-359` has an "At handover" section: deploy `shared.bicep` then `main.bicep` into the business's own subscription, the Entra admin parameters, and private networking/Key Vault before real data. It is starter-level and incomplete. It has no data export/import, no region choice, no DNS, and no mention that the Students credit ending switches the subscription off. So PARTIAL fits better than GAP. Gap 10 should say "extend `app/infra/README.md` At handover into a HANDOVER.md", not "write one from scratch". Counts become PASS 10 / PARTIAL 11 / GAP 3.

## GAP/PARTIAL rows sampled and confirmed real

- No tender CI: `.github/workflows/` = `_starter-ci.yml`, `_starter-deploy.yml`, `azure-spend.yml`, `workflow-lint.yml`; `grep -il tender` finds none. Confirmed.
- Deploy still the starter's: `app/infra/main.bicepparam:9` `param appName = 'starter'`, image default `.../starter:not-set`. Confirmed.
- No seed: `app/scripts/` = `check_built_html.py`, `e2e.sh`; there is no "Harrowmere" in `frontend/src`. The only backend hit is a comment at `tender/claimcheck.py:2155`. Confirmed.
- No sample-data start: grep for "sample" in `pages/*.tsx` and `backend/app/routes` returns nothing. Confirmed.
- No root `BRIEF.md`, `README.md`, `TESTPLAN.md`, `HANDOVER.md`; `app/README.md` line 1 is "# Product starter"; the brief is at `app/BRIEF.md` (194 lines). Confirmed.
- Under 10 minutes: `reviews/A9-check.md` line 3 says PENDING, machine part 186.8 s; SPEC uses 15 minutes. Confirmed.
- Billing: `PLANS` still holds the starter placeholders 2900/7900 (`billing.py:49-54`); `billing_enabled=False` (`config.py:132`). Confirmed.
- Landing page: `gtm/` has only DEMO-SCRIPT, LIMITS, SALES-SHEET. Confirmed.

PARTIAL on Help/FAQ is conservative: the line only asks for "a help page or FAQ", and `/help` exists. It is acceptable because the 3 questions are generic and say nothing tender-specific.

## Gaps ranking

The order is sensible for a private demo: the seed first, then CI, Help/empty states, test plan, stopwatch, brief move, landing. Two suggestions, neither blocking:
- Azure deploy approval is on the ask-first list and has a lead time. Queue the Q to Vishal now, in parallel with gap 1, rather than leaving it at 8. A demo to a UK business owner will most likely need a stable URL, not a screen-share of localhost.
- Gap 12 should shrink as described in R2, and gap 10 should build on the existing At-handover section as described in R4.

## Missing gaps

None material. One small addition: the support/contact address placeholder in the privacy notice (`legal.tsx`, "Questions and complaints") needs a real address before any demo goes online. Fold it into gap 12.

## Re-check 1 (2026-12-11, working-tree diff of DOD.md against HEAD)

Verdict: **CHANGES** (two small text fixes left; R1-R3 are fixed).

- **R1 fixed.** The tenancy row now says the `test_tender_ai.py` test "exists but was not re-run". The health/caps row and the data-inventory row mark their `test_tender_ai.py` tests "exists, not re-run in this audit" and say the rest are green. Statuses are unchanged, which is correct.
- **R2 fixed.** The privacy row's Missing text now says the notice already covers tender documents, staff names, Azure OpenAI and France Central (`legal.tsx:12-39`). It lists what is left: thin Terms, the placeholder support address, and the unstated deployment type. Gap 12 has been rewritten to match.
- **R3 fixed.** The never-live row says R17 is closed by `test_hardening.py:984`, and the live-key refusal is at `billing.py:255`.
- **R4 partly fixed.**
  - Done correctly: the hosting row is PARTIAL and cites `app/infra/README.md:347-359` (verified: "## At handover" is there). The summary line (DOD.md:5) and the Counts GAP list now read PARTIAL 11 / GAP 3.
  - **R5 (open): the Counts line still has the wrong label.** DOD.md:94 still says `**PARTIAL 10**:` but now lists 11 items, so it contradicts the summary on line 5. Fix: change it to `**PARTIAL 11**:`.
  - **R6 (open): gap 10 not updated as R4 asked.** DOD.md:112 still reads as if HANDOVER.md is written from scratch. The hosting row's Missing column (line 90) has the same problem. Fix: say "extend the `app/infra/README.md` At handover section into a HANDOVER.md", adding data export/import, region choice, DNS, and the Students-credit note.

Nothing else broke. The diff touches only the rows above, plus a trailing "Reviewer check" note that points to this file. Before committing, that note should say R1-R3 are applied and R4 is partial, until R5 and R6 are fixed.

## Re-check 2 (2026-12-11, working-tree diff of DOD.md against HEAD)

Verdict: **PASS**.

- **R5 fixed.** The Counts line, DOD.md:94, now reads `**PARTIAL 11**:` with 11 items, which matches the summary on line 5 (PASS 10 / PARTIAL 11 / GAP 3 / N-A 2). "PARTIAL 10" no longer appears anywhere in DOD.md.
- **R6 fixed.** Gap 10 (line 112) and the hosting row's Missing column (line 90) now both say to extend the existing "At handover" section in `app/infra/README.md:347-359` rather than start from scratch.
- The closing note now records R1-R4 plus re-check 1 R5-R6 as applied. R1-R4 remain as confirmed in Re-check 1, and the diff introduced no other changes.
