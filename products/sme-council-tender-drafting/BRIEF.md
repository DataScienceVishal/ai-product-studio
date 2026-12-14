# Comprehension brief: SME council tender drafting assistant (for Vishal)

Moved to the product root by T-386 on 2026-12-11 (the path `playbooks/definition-of-done.md` requires; `app/BRIEF.md` is now a pointer). Refreshed the same day for T-381 (demo seed and "Try with sample data") and T-380 (the G4 gap audit `DOD.md`). Earlier refresh: after the T-341 blind test passed.

**Where the product stands, honestly.** A private portfolio demo. The idea is still G0 (REVISE, score 60); the build target was a private demo, not G4 (`SPEC.md` section 0, `state/ideas/RANKING.md`). Q-25 was answered A on 2026-12-11, so the studio is preparing the private demo pack (`state/QUESTIONS.md` line 204). A gap audit against the Sellable bar (G4) exists and says **G4 is not passed** (`DOD.md` first paragraph: PASS 10, PARTIAL 11, GAP 3, N-A-until-unlock 2). Nobody has bought or been pitched, and selling is locked (`gtm/SALES-SHEET.md`, `state/MODE.json`). The three biggest gaps in `DOD.md` section 1, 3 and 6 are: **nothing is deployed** to Azure, **no CI for this product yet** (a workflow is being built under T-382, back to `todo` on `state/BOARD.md` after a checkpoint with 1 red test and its claim released, so I treat it as not done), and **no landing page** (T-387, todo). Other open G4 items on the board: help/FAQ and empty states (T-383, doing), test plan and bug hunt (T-384), user stopwatch (T-385), security gate on current main (T-389), product README and handover (T-390).

Every claim names the file it came from. Paths are under `products/sme-council-tender-drafting/` unless they start with `state/`, `playbooks/` or `products/_starter/`. I read the code and result files; I did not re-run the tests or the live model.

Terms are defined at first use. **Claim** = one factual statement in a draft answer. **Evidence passage** = a 120 to 400 word piece of the firm's own documents, labelled `E-n`. **Gate** = the code that decides whether export is allowed. **Tenant** = one customer firm's private slice of the database. **Scripted stand-in** = offline fake model used to record the sample run, not a real AI.

---

## 1. One-picture overview

```
 Firm's user (browser, React)
   |
   | 1 tender pack (Word/PDF)          7 Word file (.docx)
   v                                      ^
 +--------------------------- one container: FastAPI + built React (copy of the starter) ---------------------------+
 |                                                                                                                  |
 |  ingest -- page text -->  extract AI -- requirements -->  USER CONFIRMS checklist                                 |
 |  (sandboxed parser,        (gpt-5-mini)                         |                                                 |
 |   no files kept)                                                | question text                                   |
 |                                                                 v                                                 |
 |  firm's evidence library --- passages E-n ---> search (Postgres full-text + BM25, top 8, max 3 per document)      |
 |                                                                 | top passages (app shows 6)                      |
 |                                                                 v                                                 |
 |                                          draft AI (gpt-5-mini): answer with [E-n] after each sentence             |
 |                                                                 | draft text + the cited passages                 |
 |                                                                 v                                                 |
 |                                          claim-check AI (gpt-5-mini) -- list of claims + verdicts -->             |
 |                                          RULES in code (claimcheck.py) can only downgrade a verdict               |
 |                                                                 | claims: supported / unsupported / contradicted / unchecked |
 |                                                                 v                                                 |
 |  coverage table --> owner signs off (names the firm responsible) --> GATE (pure function) --> export              |
 +------------------------------------------------------------------------------------------------------------------+
        Postgres holds everything per tenant. AI calls go through the starter's cost caps. Nothing is submitted by the tool.
```
Sources: `DESIGN.md` sections 1, 2, 4.5; routes in `app/backend/app/routes/tender.py` (upload, extract, confirm, draft, check, coverage, signoff, attest, export, reopen).

In the diagram, **BM25** is a standard word-matching score that ranks passages by the question's words they contain, giving more weight to rarer words, less extra credit for each repeat, and adjusting for passage length (`app/backend/app/tender/evidence.py` `_bm25`).

The three AI steps all use the same model: gpt-5-mini through Azure OpenAI's Responses API (Azure's newer request format for calling the model, `POST .../openai/v1/responses`, as opposed to the older chat-completions format; `app/backend/app/ai.py`), reasoning effort "low" (`EVAL.md` Run configuration; `app/backend/app/tender/claimcheck.py` for the check).

How a demo starts without any AI (new in T-381):

```
 owner clicks "Try with sample data"  --POST /api/sample-data-->  server (owner only, CSRF, rate limited)
   server reads 32 bundled evidence files + the S04 pack + recorded_s04.json  (all inside the app, no model call)
   --> parses files with the normal sandboxed parser --> writes evidence, pack, checklist, 5 drafts and their claim results
       into THIS owner's tenant only --> opens the sample pack with a banner saying the results are scripted
```
Sources: `app/README.md` "Demo seed and Try with sample data"; `app/backend/app/routes/tender.py` (`/sample-data`, `SAMPLE_BUYER`); `app/backend/app/tender/demo_seed.py`; `reviews/T-381-review.md`.

## 2. The 60-second story

- **Who has the problem.** A cleaning, security or grounds firm with no bid team. A council tender arrives with a two-to-four-week deadline and the contracts manager writes it on top of a day job (`gtm/SALES-SHEET.md` "The job").
- **What it does.** Reads the pack, lists every question and word limit, drafts each answer only from the firm's own evidence, checks each claim, and exports a Word file only when every flagged claim is fixed, removed or personally attested.
- **Why AI is essential.** Reading messy tenders and writing first drafts in the firm's voice is language work. But the model is also the weak point, so the product's real value is the second layer: a checker plus code that blocks export of anything it cannot support, unless the account owner attests it by name (`DESIGN.md` section 4.4 "Why the code checks matter").
- **What it is not.** It never says a bid is compliant, never submits, does not read scanned PDFs, does not find tenders (`gtm/SALES-SHEET.md` "What it won't do").
- **Honest status.** Validated only to 60/100 (below the studio's 70 build bar; `SPEC.md` section 0). The tenders and the firm are synthetic (fictional Harrowmere Facilities Ltd). Not deployed to Azure (`DOD.md` section 1; `state/BUDGET.md` row "planned; nothing created", as quoted there).

## 3. One small example, end to end

A tiny draft of three sentences from a made-up cleaning firm (illustrative, written for this brief; not from the sealed set):

| Step | Input | Output |
|---|---|---|
| Evidence passage E-2 | "All new cleaners complete a two-day induction. COSHH refresher training is delivered annually." | stored with a number, `E-2` |
| Draft (AI) | question "Describe staff training", limit 150 words | "New cleaners complete a two-day induction. [E-2] COSHH refresher training is delivered annually. [E-2] Training is always refreshed before contract start. [E-2]" |
| Claim check (AI) | the draft + E-2 | claim 1 supported (quote copied from E-2), claim 2 supported, claim 3 **unsupported** (E-2 says nothing about "before contract start" or "always") |
| Rules in code | the claims + E-2 | check each supported quote really is in E-2 and each figure appears; they can only downgrade |
| Gate | one unsupported claim | export **blocked**. The user edits the sentence, deletes it, or (account owner only) attests it with a source note (at least 12 characters) |
| Export | after edit or attestation and sign-off | Word file, header "drafted with AI assistance, reviewed by NAME", attested sentences listed |

The attest rule: `POST /api/packs/{id}/claims/{claim_id}/attest`, owner only, only for `unsupported`; `contradicted` and `unchecked` can never be attested (`DESIGN.md` 4.5 amendment T-312; `app/backend/app/routes/tender.py`; ADR `ADR/0002-signer-attestation.md`). The 12-character minimum is also in the demo script (`gtm/DEMO-SCRIPT.md`).

Key point for a demo: the third sentence is exactly the kind of thing T-341 hid inside drafts. Always call this example "illustrative, made up" (`gtm/DEMO-SCRIPT.md`).

## 4. How each part works

Each part: what it does, key code, trade-offs, and what the user sees when it fails.

### 4.1 Ingest (upload and read)
- Magic-byte sniffing (PDF, DOCX; plain text and Markdown for evidence only; the evidence page takes many files at once, uploaded one after another), then a sandboxed child process parses it with memory, CPU and wall-clock limits and an empty environment (`DESIGN.md` 4.1; `app/backend/app/tender/parse_worker.py`, `app/backend/app/tender/ingest.py`).
- Limits in `app/backend/app/config.py` lines 42 to 52: 15 MB per file, 60 pages per file, 40 MB per pack, 10 tender uploads an hour (`uploads_per_hour`), 60 evidence uploads an hour (`evidence_uploads_per_hour`, its own bucket, T-441) and 300 pages a day per tenant.
- Only page text is stored, not the file (`DESIGN.md` section 7). Scanned image-only pages: the tender is refused (`DESIGN.md` 4.1).
- Failure the user sees: a clear 4xx such as `page_too_dense` or `parse_failed`, never a 500.

### 4.2 Extraction and checklist
- 5-page chunks with 1 page overlap (`app/backend/app/tender/extract.py`); the model returns a strict JSON list of questions, limits, marks and pass/fail items; code checks each quoted source line is really on that page and cross-checks stated word limits with a regex (`DESIGN.md` 4.4).
- A person must confirm the checklist before drafting (`POST /packs/{id}/confirm`, `app/backend/app/routes/tender.py`). Measured on studio-written packs: recall 0.991, precision 0.982, limits 0.920 (`EVAL.md` "Results (L2)"). Weaker evidence than real tenders.
- Failure: if a model call fails or the budget is held, the page shows an AI error text (`aiErrorText`, `aiHeld` in `app/frontend/src/pages/tender.tsx`). Background AI work is tracked per task (`ai_tasks` table, `app/DATA.md`).

### 4.3 Evidence search
- Postgres full-text finds up to 300 candidates, Python re-ranks with BM25, top 8 with at most 3 per document (`app/backend/app/tender/evidence.py`). The draft sees 6 passages of up to 1,700 characters (`app/backend/app/tender/draft.py`).
- Recall@8 is 0.738 on the held-out labels with the shipped settings (`eval/results/retrieval_heldout.json`, prf_off, pooled), measured at 8 passages; the draft sees 6, so real recall is lower. That is against a 0.8 trigger that was never met (`EVAL.md` "Retrieval" rows). So the right passage is sometimes not shown, and the draft then lacks it.
- If nothing is found, a gap marker is written and no model call is made (`DESIGN.md` 4.2).

### 4.4 Drafting
- Prompt `draft:v2`: answer only from the shown passages, cite `[E-n]`, use `[NEEDS FIRM INPUT: ...]` where there is no evidence; over-limit gets one shorten retry then trailing sentences are dropped (`DESIGN.md` 4.4; `EVAL.md` amendment 2026-12-04 item 1: v4 and v5 were tried and rejected).
- Known weakness, measured at L4: 10 of 100 sampled cited claims add unsupported content (bar 0); gap marker on 18 of 30 trap questions (bar 90%); sub-parts of multi-part questions sometimes skipped without a marker (`EVAL.md` "Results (L4)").

### 4.5 The claim check (the part Vishal must be able to defend)
- Two layers. Layer 1: the model (`claimcheck:v2`) lists each claim and says supported / unsupported / contradicted, with an exact quote. Layer 2: code in `app/backend/app/tender/claimcheck.py` (`apply_rules`) re-checks the quote is a real substring, figures and names are in the cited passages, citations are in the retrieved set, and many more table, year, unit and wording rules. Rules only downgrade, never upgrade, except a narrow rule-decided `opinion` verdict for plain value statements (`EVAL.md` amendment T-291).
- `blocking()` in the same file: anything not `supported` blocks, apart from a rule-decided `opinion`.
- Fails closed: if the rules crash or run over `RULES_TIME_LIMIT_S = 10.0` seconds, the sentence is marked not checked and blocks (`claimcheck.py` `apply_rules_guarded`).
- Sentences with a number, year, code or capitalised name that no claim covers become `unchecked` and cannot be attested (`DESIGN.md` 4.4 rule 6; `EVAL.md` T-252 note).
- Trade-off: strict rules mean honest sentences are sometimes flagged (see 4.9 "What you must not claim" and Q13).

### 4.6 Coverage, sign-off, export gate
- `export_allowed` in `app/backend/app/tender/gate.py` is a pure function (no database, no AI), tested as a property test; the export route runs it again on the server (`DESIGN.md` 4.5). It requires: every question drafted and checked on its current text hash, no blocking claim, within word limit, live evidence, valid sign-off whose digest matches the current text.
- Sign-off is owner only, requires typing a name and ticking the firm-responsibility statement (`gate.py`). Any later edit voids it.
- Export is a Word file: answers in order, `[E-n]` markers (to be removed before submission), evidence appendix, header naming the reviewer and signer email (`DESIGN.md` 4.5).
- Failure the user sees: export is refused until flagged sentences are fixed, deleted or attested; the Coverage page lists "Sentences the check could not support" (`gtm/DEMO-SCRIPT.md`). An answer over its word limit can still be saved (people draft in stages), but the editor shows a live count with an "Over the N-word limit by M" warning and the answer page says "Trim this answer to N words or fewer before export"; the gate blocks export until it fits (T-481). The trade-off of owner attestation is in `ADR/0002-signer-attestation.md`.

### 4.7 Platform inherited from the starter
Sign-in, tenant isolation, CSRF, rate limits, per-day AI caps, logging without personal data, health checks and deploy workflow are the starter's, and are explained in the starter's own brief (`products/_starter/BRIEF.md`). The tender build adds composite tenant foreign keys (a database link that must match both the tenant id and the parent row id, so a row cannot point at another tenant's parent even if the code has a bug; `DESIGN.md` section 3) on 12 new tables (`DESIGN.md` section 3; `app/DATA.md` lists all 12). Things that matter for a live demo: the app's trial caps allow roughly one draft-plus-check pair per tenant per day (`DESIGN.md` 4.3 "App-path sizing"); live payments (billing is off for this product, `app/backend/app/config.py` `billing_enabled = False` per `DOD.md` section 2), real email (outbox only) and Azure deployment are not done.

### 4.8 Demo seed and "Try with sample data" (new, T-381, merged to main)
What it is: a way to start a demo with no live AI and no manual set-up, which `DOD.md` listed as the top demo-critical gap.
- **Two doors in.** A command, `python -m app.tender.demo_seed` (creates the tenant "Harrowmere Facilities Ltd (fictional)" and owner `demo.owner@harrowmere.example`; password from `DEMO_OWNER_PASSWORD` or printed once, never stored in plain text; running twice adds nothing), and a button **Try with sample data** on the empty Evidence library page (`app/README.md` "Demo seed"; `app/backend/app/tender/demo_seed.py`; `app/frontend/src/pages/tender.tsx`).
- **What gets loaded.** 32 evidence files, one pack (S04, "Cleaning of halls and toilets (sample)"), 12 requirements, and 5 drafts with their claim results; the tests assert these counts (`app/backend/tests/test_tender_demo_seed.py`). The results come from `app/backend/app/tender/sample/recorded_s04.json`. Of the 5 drafts, 3 are `checked_ok` and 2 `blocked` (I counted the statuses in that file). Four questions were left undrafted on purpose, so a viewer can click Draft (`reviews/T-381-review.md` Re-check 1; `state/BOARD.md` T-393).
- **It is not live AI, and the app says so.** The drafts and checks were produced by an offline scripted stand-in, and the checklist was typed by hand. The recorded drafts carry the model label "scripted-demo (offline, not a live AI run)" and requirements carry origin `sample`. A banner on the Pack, Checklist, Draft and Coverage pages says this (`SAMPLE_BANNER` in `tender.tsx`). The reviewer's first pass failed this build until that honesty was added (`reviews/T-381-review.md` critical issues 1 to 3), so if a buyer asks "is that your AI?" the answer for the sample pack is **no, it is recorded and scripted**; run a real pack for live results (and live runs are capped, section 4.7).
- **Safety.** Owner only; tenant id comes from the session; one load per tenant (409 afterwards); rate limited; the reviewer's 4-thread race probe (temporary, not committed) left exactly one pack, and the committed test `test_two_parallel_loads_make_one_pack` runs 2 threads and asserts one pack (`reviews/T-381-review.md` Evidence; `app/backend/tests/test_tender_demo_seed.py`).
- **Known weak spots** (reviewer and board, not fixed yet): the banner is keyed on the buyer string "Fictional council (sample data)" rather than a real `is_sample` column; the button shows only on the Evidence page, not the empty Packs page; no real-model recording of S04 yet (`reviews/T-381-review.md` flagged risk; `state/BOARD.md` T-393). Naming is inconsistent: `app/README.md` says the buyer is Pellwick Parish Council, the recorded buyer string says "Fictional council".

### 4.9 How to defend it: the T-341 blind test

**The question.** Does the checker catch an added sentence when it is hidden inside a whole realistic draft? Earlier single-sentence tests were perfect (30 of 30), but the L4 run showed only 3 of 11 added-wording claims flagged inside full drafts (`state/QUESTIONS.md` Q-24 context; `EVAL.md` amendment 2026-12-04 item 3).

**The numbers** (`eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267):

| | Result | Bar |
|---|---|---|
| Planted drafts caught (blocked, with a blocking claim on the planted sentence) | 18 of 20 | at least 14 |
| Honest drafts blocked | 0 of 10 | at most 3 |
| Cost | $0.0669 (sum of the 30 `usd` fields) | within the $0.364 left of Q-23's $0.50 |
| Result | PASS | `eval/t341/PREREG.md` pass rule |

I counted in the results file earlier: 18 planted rows have `blocked: true`, planted D08 and D12 are `blocked: false`, and all 10 honest rows are `blocked: false`. Each draft was one model call, attempt count 1.

**Why you can trust the method**
- **Pre-registered.** The pass rule, scoring and thresholds were written and committed before any set existed or any model call (`eval/t341/PREREG.md`, `state/DECISIONS.md` 2026-12-10T23:36Z).
- **Blind.** A separate agent that had not read `claimcheck.py`, the prompts or any earlier set wrote 30 drafts (20 with exactly one planted sentence, 10 honest). A second agent checked every label: 28 OK, 2 fixed, 0 dropped (`eval/t341/LABEL_CHECK.md`).
- **Sealed.** The set was committed with sha256 `b141f9b2...` before the run, and every result row carries that hash (`PREREG.md` "Sealed"; `v2.jsonl` field `items_sha256`).
- **Used once, nobody tuned on it.** One live run, v2 only, through a spend ledger with a hard cap (`PREREG.md` "Run"; `reviews/T-341-build.md` "Ledger design").
- **Scoring was hardened by review.** The reviewer found that a repeated short phrase could count as a catch at the wrong sentence, and that local errors could be recorded as misses; both were fixed before the run (`reviews/T-341-review.md` C1, C2 and Re-check 1 PASS).

**The 2 misses** (`eval/t341/sealed_set.json`, D08 and D12): "recyclables and food waste rounds" where the evidence covers only recyclables (widened scope); "Absence cover is **always** arranged" where the evidence states no always (an added qualifier). The label checker had warned that "always" would be missed more often (`LABEL_CHECK.md` D12).

**What you must not claim**
1. "Caught" means blocked or needing attestation. The account owner can attest an unsupported claim and export it (`DESIGN.md` 4.5). So 18/20 is "surfaced to a person", not "stopped".
2. 20 planted drafts is small. 18/20 is not "90% in general". The set is synthetic, short (5 to 8 sentences per draft) and has no big tables.
3. 0/10 honest is not a promise. On earlier, table-heavy honest drafts the honest false-block rate was 11, 8, 7 and 8 of about 15 on four sets (`EVAL.md` amendment 2026-12-03), and the L4 false-flag rate on genuine claims was 15 of 130 (0.115; `EVAL.md` "Results (L4)").
4. T-341 did not fix the L4 drafter weaknesses (section 4.4). Those results stand.
5. No committed `report` file exists in `eval/results/t341/`, only the rows. Reproduce the summary from `v2.jsonl` with `python -m eval.t341_live report` rather than quoting from memory (`NEXT-T-341.md` step 5).

## 5. Buyer Q&A (fifteen)

Selling is locked, so these are practice answers for a private demo, not a pitch.

1. **How accurate is it?** On the one full-draft blind test, it flagged 18 of 20 hidden additions and 0 of 10 honest drafts (section 4.9). Earlier, on planted wrong facts, 40 of 40 (`EVAL.md` L4 table). It is a small model checking a small model, so no zero-risk claim (`gtm/SALES-SHEET.md`).
2. **What if the AI is wrong?** The owner must sign off that the firm is responsible for every statement; the Word header names a reviewer; the tool never submits (`app/backend/app/tender/gate.py`).
3. **What does it miss?** Subtle wording additions: "always", a widened scope. See `gtm/LIMITS.md`.
4. **Does it work on real tenders?** Not tested. All packs are synthetic (`EVAL.md` amendment 2026-11-28).
5. **What does it cost?** No price set; selling is locked (`gtm/SALES-SHEET.md`; `CLAUDE.md` section 6). The nearest competitor, CleanTender, lists 99 GBP a month (`SPEC.md` lines 5, 108 and 126; `DOD.md` section 6). The sales sheet deliberately does not repeat the price ("published by the vendor (not repeated here)"), and competitor facts are from the vendor's own page, not independently confirmed (`gtm/SALES-SHEET.md` "Honest comparison").
6. **Is this compliant with the Procurement Act?** We do not say a bid is compliant; unsupported statements are blocked because misleading statements can ground exclusion (`gtm/DEMO-SCRIPT.md` objections table, `SPEC.md` section 4).
7. **Can buyers tell it is AI?** The export header says AI-assisted and reviewed by a named person (`DESIGN.md` 4.5).
8. **Where is the data?** Plan: Azure France Central (EU, not UK) while on the student subscription; UK hosting is a handover decision; nothing is deployed yet (`app/DATA.md` "Processors"; `products/_starter/ADR/0002-azure-deploy.md`; `DOD.md` section 8). The Azure OpenAI deployment type is not recorded, so prompts might be processed outside the UK and EU (`app/DATA.md`). Do not guess more; say you will check.
9. **Is tenant data separate?** Yes by design: every row has a tenant id and child tables use composite foreign keys; tests prove another tenant gets 404 (`DESIGN.md` section 3; `DOD.md` section 1 tenant isolation row, PASS).
10. **Does our tender text go to OpenAI?** To Azure OpenAI with `store=false`; Azure abuse monitoring may keep flagged content, so the demo banner says use public tenders and made-up firm documents (`app/DATA.md` "AI provider"; `DESIGN.md` section 7).
11. **Is the CleanTender competitor better?** On paper at parity on extraction, drafting and claim check, weaker on sector depth and maturity; no proven edge (`gtm/SALES-SHEET.md`).
12. **How long does a draft take? How long to set up?** Machine time 186.8 s for a 5-question pack at L2; user time never measured, the stopwatch run is still pending (`reviews/A9-check.md`; `DOD.md` section 1). Setup for the sample demo is one click (section 4.8); setup for a firm's own evidence is not measured.
13. **How many flags will my signer face?** At L4, 34 of 45 drafts had at least one flagged sentence (`gtm/SALES-SHEET.md` "Known limits"). T-341 honest drafts had none, but they were easy.
14. **Can it read scanned PDFs?** No (`gtm/SALES-SHEET.md`).
15. **UK GDPR, DPDP, integrations, support, SLA?** Privacy: a data inventory with retention and delete-my-data and export routes exists (`app/DATA.md`), the in-app privacy notice and terms are marked DRAFT and "not legal advice" (`DOD.md` section 4), and the processor list is still "before launch". The data docs say they support UK GDPR and India DPDP "basics" and need legal review (`app/DATA.md` line 4); nothing is certified. Integrations, support and SLA: none built; no tender portal login, no real email provider (outbox only), not deployed, support address is a placeholder (`gtm/SALES-SHEET.md`; `DOD.md` sections 1, 4).

## 6. Demo map

| Step (`gtm/DEMO-SCRIPT.md`) | Shows | Section here |
|---|---|---|
| Start: seed command or **Try with sample data** (T-381; the demo script still says "have S04 already extracted, drafted and checked from a recorded run") | repeatable start, no live AI | 4.8 |
| Opening disclosure (fictional firm, synthetic packs) | honesty up front | 2 |
| 1 Upload | ingest | 4.1 |
| 2 Checklist, confirm | extraction, human confirmation | 4.2 |
| 3 Evidence library | search, `E-n` | 4.3 |
| 4 Draft with source beside | drafter and citations | 4.4 |
| 5 Claim check, blocked sentence, attest | the checker and the gate | 4.5, 4.6 |
| Known-limits reading | limits | `gtm/LIMITS.md` |
| 6 and 7 Coverage, sign-off, export | gate and Word file | 4.6 |

Add one beat: if asked "has it been tested hiding an added sentence in a whole draft?" use section 4.9. When showing the sample pack, point at the banner and say plainly that the sample results are scripted (section 4.8). The demo script opens with the owner-only "Try with sample data" start and points buyers to the `/help` FAQ (`gtm/DEMO-SCRIPT.md`, refreshed by T-394).

## 7. Limits and roadmap

Full sheet: `gtm/LIMITS.md`.

**Done since the last refresh:** T-341 blind test passed; T-380 audit (`DOD.md`); T-381 demo seed merged (main `4413dedb` per `state/BOARD.md`).

**Current stage: G4 not passed.** Per `DOD.md` and `state/BOARD.md`:

| Gap | Task | State on the board when I wrote this |
|---|---|---|
| CI workflow for this product (no tender workflow exists in `.github/workflows/`) | T-382 | todo (checkpointed with 1 red test, claim released); a branch exists, not merged |
| Tender help/FAQ and empty states | T-383 | doing |
| Test plan and bug hunt | T-384 | todo |
| Stopwatch "under 10 minutes" run (DoD says 10, SPEC A9 says 15) | T-385 | todo |
| Private landing page (noindex, no price) | T-387 | todo |
| Azure deploy path (needs Vishal to set `STUDIO_AZURE_APPROVED=yes` before any deploy) | T-388 | todo |
| Full security gate on current main | T-389 | todo |
| Product README and HANDOVER.md | T-390 | todo |
| Competitor table, fuller Terms | T-391 | todo |
| Tender prices, email adapter | T-392 | blocked (unlock selling; paid provider) |
| Sample-data follow-ups (`is_sample` column, real-model recording) | T-393 | todo |

Also not done: a real-tender test, owner spot-check of the L4 sample (T-295), drafter prompt improvements (stopped at v2; `EVAL.md` amendment 2026-12-04 item 1), pricing, real email, live payments. Board states change every hour; re-read `state/BOARD.md` before quoting this table.

## 8. Self-check quiz

1. What counts as a "caught" planted draft in T-341?
2. What were the T-341 numbers, and what were the two bars?
3. Name the two missed plants and the class each belongs to.
4. Why is "18 of 20" not the same as "18 of 20 stopped from export"?
5. Which three things made the test trustworthy (pre-register, blind, sealed)? Say what each means.
6. Why should you not promise "0 of 10 honest" to a buyer?
7. What does the gate do when the rules crash or time out?
8. Which verdicts can the owner attest, and which can never be attested?
9. A buyer clicks "Try with sample data" and asks "is that your AI's output?" What is the honest answer, and how does the app say it?
10. Which three gaps does the G4 audit rank as the largest, and has G4 been passed?

### Answers
1. The draft is blocked and a blocking claim overlaps the planted sentence (`eval/t341/PREREG.md` "Scoring").
2. 18 of 20 caught (bar 14), 0 of 10 honest blocked (bar at most 3), cost $0.0669 (`state/DECISIONS.md` line 1267).
3. D08: widened scope (food waste rounds added). D12: an added qualifier, "always" (`eval/t341/sealed_set.json`).
4. Caught means blocked; an owner can attest an unsupported claim and export it (`DESIGN.md` 4.5).
5. Pre-registered: rules written before the data and the run. Blind: written by an agent who had not seen the checker. Sealed: file hashed and committed before the run, hash in every result row (`PREREG.md`).
6. The set is small and easy; earlier honest sets blocked 7 to 11 of about 15 and the L4 false-flag rate was 0.115 (`EVAL.md` amendment 2026-12-03, Results (L4)).
7. It marks the sentence not checked, which blocks (`claimcheck.py` `apply_rules_guarded`).
8. Only `unsupported` can be attested; `contradicted`, `unchecked` and unknown never (`DESIGN.md` 4.5 amendment).
9. No: the checklist was typed by hand and the drafts and checks were recorded offline with a scripted stand-in. The app shows a banner on the Pack, Checklist, Draft and Coverage pages, and labels the drafts "scripted-demo (offline, not a live AI run)" (`tender.tsx` `SAMPLE_BANNER`; `reviews/T-381-review.md` Re-check 1).
10. Nothing deployed to Azure, no CI for this product yet (T-382 not merged), no landing page. G4 is not passed (`DOD.md` first paragraph and section "Gaps, ranked").
