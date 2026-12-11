# Comprehension brief: SME council tender drafting assistant (for Vishal)

Refreshed 2026-12-11 after the T-341 blind test passed. This replaces the earlier file here, which was a copy of the starter's brief and said nothing about tenders (the starter brief is at `products/_starter/BRIEF.md`; the platform parts below point to it).

Status in one line: a private portfolio demo. The idea sits at G0 (score 60); nobody has bought or been pitched; selling is locked (`SPEC.md` section 0, `gtm/SALES-SHEET.md`). Q-25 (open, default A after 12 hours) asks whether to prepare the private demo pack (`state/QUESTIONS.md` line 204).

Every claim names the file it came from. Paths are under `products/sme-council-tender-drafting/` unless they start with `state/`. I read the code and result files; I did not re-run the tests or the live model.

Terms are defined at first use. **Claim** = one factual statement in a draft answer. **Evidence passage** = a 120 to 400 word piece of the firm's own documents, labelled `E-n`. **Gate** = the code that decides whether export is allowed.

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
Sources: `DESIGN.md` sections 1, 2, 4.5; routes in `app/backend/app/routes/tender.py` (upload, extract, confirm, draft, check, coverage, signoff, attest, export, reopen at lines 167 to 884).

The three AI steps all use the same model: gpt-5-mini through Azure OpenAI's Responses API, reasoning effort "low" (`EVAL.md` Run configuration; `claimcheck.py` line 62 to 71 for the check).

## 2. The 60-second story

- **Who has the problem.** A cleaning, security or grounds firm with no bid team. A council tender arrives with a two-to-four-week deadline and the contracts manager writes it on top of a day job (`gtm/SALES-SHEET.md` "The job").
- **What it does.** Reads the pack, lists every question and word limit, drafts each answer only from the firm's own evidence, checks each claim, and exports a Word file only when every flagged claim is fixed, removed or personally attested.
- **Why AI is essential.** Reading messy tenders and writing first drafts in the firm's voice is language work. But the model is also the weak point, so the product's real value is the second layer: a checker plus code that blocks export of anything it cannot support, unless the account owner attests it by name (`DESIGN.md` section 4.4 "Why the code checks matter").
- **What it is not.** It never says a bid is compliant, never submits, does not read scanned PDFs, does not find tenders (`gtm/SALES-SHEET.md` "What it won't do").
- **Honest status.** Idea validated only to 60/100; tenders and the firm are synthetic (fictional Harrowmere Facilities Ltd); not deployed to Azure as of EVAL.md amendment 2026-12-04 item 6.

## 3. One small example, end to end

A tiny draft of three sentences from a made-up cleaning firm (shape taken from the sealed set's style, not copied from it):

| Step | Input | Output |
|---|---|---|
| Evidence passage E-2 | "All new cleaners complete a two-day induction. COSHH refresher training is delivered annually." | stored with a number, `E-2` |
| Draft (AI) | question "Describe staff training", limit 150 words | "New cleaners complete a two-day induction. [E-2] COSHH refresher training is delivered annually. [E-2] Training is always refreshed before contract start. [E-2]" |
| Claim check (AI) | the draft + E-2 | claim 1 supported (quote copied from E-2), claim 2 supported, claim 3 **unsupported** (E-2 says nothing about "before contract start" or "always") |
| Rules in code | the claims + E-2 | check each supported quote really is in E-2 and each figure appears; they can only downgrade |
| Gate | one unsupported claim | export **blocked**. The user edits the sentence, deletes it, or (account owner only) attests it with a source note (at least 12 characters) |
| Export | after edit or attestation and sign-off | Word file, header "drafted with AI assistance, reviewed by NAME", attested sentences listed |

The attest rule: `POST /api/packs/{id}/claims/{claim_id}/attest`, owner only, only for `unsupported`; `contradicted` and `unchecked` can never be attested (`DESIGN.md` 4.5 amendment T-312; `routes/tender.py` line 776; ADR `ADR/0002-signer-attestation.md`).

Key point for a demo: the third sentence is exactly the kind of thing T-341 hid inside drafts.

## 4. How each part works

### 4.1 Ingest (upload and read)
- Magic-byte sniffing (PDF, DOCX; plain text for evidence only), then a sandboxed child process parses it with memory, CPU and wall-clock limits and an empty environment (`DESIGN.md` 4.1; `tender/parse_worker.py`, `tender/ingest.py`).
- Limits in `app/backend/app/config.py` lines 42 to 52: 15 MB per file, 60 pages per file, 40 MB per pack, 10 uploads an hour and 300 pages a day per tenant.
- Only page text is stored, not the file (`DESIGN.md` section 7). Scanned image-only pages: the tender is refused (`DESIGN.md` 4.1).
- Failure the user sees: a clear 4xx such as `page_too_dense` or `parse_failed`, never a 500.

### 4.2 Extraction and checklist
- 5-page chunks with 1 page overlap (`tender/extract.py` lines 30 to 31); the model returns a strict JSON list of questions, limits, marks and pass/fail items; code checks each quoted source line is really on that page and cross-checks stated word limits with a regex (`DESIGN.md` 4.4).
- A person must confirm the checklist before drafting (`POST /packs/{id}/confirm`, `routes/tender.py` line 434). Measured on studio-written packs: recall 0.991, precision 0.982, limits 0.920 (`EVAL.md` "Results (L2)"). Weaker evidence than real tenders.

### 4.3 Evidence search
- Postgres full-text finds up to 300 candidates, Python re-ranks with BM25, top 8 with at most 3 per document (`tender/evidence.py` line 13). The draft sees 6 passages of up to 1,700 characters (`tender/draft.py` lines 36 to 37).
- Recall@8 is 0.738 on the held-out labels with the shipped settings (`eval/results/retrieval_heldout.json`, prf_off, pooled), measured at 8 passages; the draft sees 6, so real recall is lower. That is against a 0.8 trigger that was never met (`EVAL.md` "Retrieval" rows). So the right passage is sometimes not shown, and the draft then lacks it.
- If nothing is found, a gap marker is written and no model call is made (`DESIGN.md` 4.2).

### 4.4 Drafting
- Prompt `draft:v2`: answer only from the shown passages, cite `[E-n]`, use `[NEEDS FIRM INPUT: ...]` where there is no evidence; over-limit gets one shorten retry then trailing sentences are dropped (`DESIGN.md` 4.4; `EVAL.md` amendment 2026-12-04 item 1: v4 and v5 were tried and rejected).
- Known weakness, measured at L4: 10 of 100 sampled cited claims add unsupported content (bar 0); gap marker on 18 of 30 trap questions (bar 90%); sub-parts of multi-part questions sometimes skipped without a marker (`EVAL.md` "Results (L4)").

### 4.5 The claim check (the part Vishal must be able to defend)
- Two layers. Layer 1: the model (`claimcheck:v2`) lists each claim and says supported / unsupported / contradicted, with an exact quote. Layer 2: code in `tender/claimcheck.py` (`apply_rules`, line 4658) re-checks the quote is a real substring, figures and names are in the cited passages, citations are in the retrieved set, and many more table, year, unit and wording rules. Rules only downgrade, never upgrade, except a narrow rule-decided `opinion` verdict for plain value statements (`EVAL.md` amendment T-291).
- `blocking()` (line 4871): anything not `supported` blocks, apart from a rule-decided `opinion`.
- Fails closed: if the rules crash or run over `RULES_TIME_LIMIT_S = 10.0` seconds, the sentence is marked not checked and blocks (`claimcheck.py` `apply_rules_guarded`, line 4926).
- Sentences with a number, year, code or capitalised name that no claim covers become `unchecked` and cannot be attested (`DESIGN.md` 4.4 rule 6; `EVAL.md` T-252 note).

### 4.6 Coverage, sign-off, export gate
- `export_allowed` in `tender/gate.py` is a pure function (no database, no AI), tested as a property test; the export route runs it again on the server (`DESIGN.md` 4.5). It requires: every question drafted and checked on its current text hash, no blocking claim, within word limit, live evidence, valid sign-off whose digest matches the current text.
- Sign-off is owner only, requires typing a name and ticking the firm-responsibility statement (`gate.py` lines 42 to 46). Any later edit voids it.
- Export is a Word file: answers in order, `[E-n]` markers (to be removed before submission), evidence appendix, header naming the reviewer and signer email (`DESIGN.md` 4.5).

### 4.7 Platform inherited from the starter
Sign-in, tenant isolation, CSRF, rate limits, per-day AI caps, logging without personal data, health checks and deploy workflow are the starter's, and are explained in the starter's own brief. The tender build adds composite tenant foreign keys on 12 new tables (`DESIGN.md` section 3). Two things that matter for a live demo: the app's trial caps allow roughly one draft-plus-check pair per tenant per day, so live runs use recorded outputs (`DESIGN.md` 4.3 "App-path sizing"); and live payments, email and Azure deployment are not done.

## 5. How to defend it: the T-341 blind test

**The question.** Does the checker catch an added sentence when it is hidden inside a whole realistic draft? Earlier single-sentence tests were perfect (30 of 30), but the L4 run showed only 3 of 11 added-wording claims flagged inside full drafts (`state/QUESTIONS.md` Q-24 context; `EVAL.md` amendment 2026-12-04 item 3).

**The numbers** (`eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267):
| | Result | Bar |
|---|---|---|
| Planted drafts caught (blocked, with a blocking claim on the planted sentence) | 18 of 20 | at least 14 |
| Honest drafts blocked | 0 of 10 | at most 3 |
| Cost | $0.0669 (sum of the 30 `usd` fields) | within the $0.364 left of Q-23's $0.50 |
| Result | PASS | `eval/t341/PREREG.md` pass rule |

I counted in the results file: 18 planted rows have `blocked: true`, planted D08 and D12 are `blocked: false`, and all 10 honest rows are `blocked: false`. Each draft was one model call, attempt count 1.

**Why you can trust the method**
- **Pre-registered.** The pass rule, scoring and thresholds were written and committed before any set existed or any model call (`eval/t341/PREREG.md`, DECISIONS 2026-12-10T23:36Z).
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

## 6. Buyer Q&A (fifteen)

1. **How accurate is it?** On the one full-draft blind test, it flagged 18 of 20 hidden additions and 0 of 10 honest drafts (section 5). Earlier, on planted wrong facts, 40 of 40 (`EVAL.md` L4 table). It is a small model checking a small model, so no zero-risk claim (`gtm/SALES-SHEET.md`).
2. **What if the AI is wrong?** The owner must sign off that the firm is responsible for every statement; the Word header names a reviewer; the tool never submits (`gate.py` lines 44 to 46).
3. **What does it miss?** Subtle wording additions: "always", a widened scope. See `gtm/LIMITS.md`.
4. **Does it work on real tenders?** Not tested. All packs are synthetic (`EVAL.md` amendment 2026-11-28).
5. **What does it cost?** No price set; selling is locked (`gtm/SALES-SHEET.md`; CLAUDE.md section 6).
6. **Is this compliant with the Procurement Act?** We do not say a bid is compliant; unsupported statements are blocked because misleading statements can ground exclusion (`gtm/DEMO-SCRIPT.md` objections table, SPEC s4).
7. **Can buyers tell it is AI?** The export header says AI-assisted and reviewed by a named person (`DESIGN.md` 4.5).
8. **Where is the data?** The starter plans France Central because the student subscription excludes the UK; nothing is deployed (`products/_starter/BRIEF.md` Q2 and `products/_starter/ADR/0002-azure-deploy.md`; `DESIGN.md` section 6). Do not guess more; say you will check.
9. **Is tenant data separate?** Yes by design: every row has a tenant id and child tables use composite foreign keys (`DESIGN.md` section 3).
10. **Does our tender text go to OpenAI?** To Azure OpenAI with `store=false`; Azure abuse monitoring may keep flagged content, so the demo banner says use public tenders and made-up firm documents (`DESIGN.md` section 7).
11. **Is the CleanTender competitor better?** On paper at parity on extraction, drafting and claim check, weaker on sector depth and maturity; no proven edge (`gtm/SALES-SHEET.md`).
12. **How long does a draft take?** Machine time 186.8 s for a 5-question pack at L2; user time never measured (`EVAL.md` A9 rows).
13. **How many flags will my signer face?** At L4, 34 of 45 drafts had at least one flagged sentence (`gtm/SALES-SHEET.md` "Known limits"). T-341 honest drafts had none, but they were easy.
14. **Can it read scanned PDFs?** No (`gtm/SALES-SHEET.md`).
15. **Integrations, support, SLA?** None built: no tender portal login, no email provider, not deployed (`gtm/SALES-SHEET.md`; EVAL.md amendment 2026-12-04 item 6).

## 7. Demo map

| Step (`gtm/DEMO-SCRIPT.md`) | Shows | Section here |
|---|---|---|
| Opening disclosure (fictional firm, synthetic packs) | honesty up front | 2 |
| 1 Upload | ingest | 4.1 |
| 2 Checklist, confirm | extraction, human confirmation | 4.2 |
| 3 Evidence library | search, `E-n` | 4.3 |
| 4 Draft with source beside | drafter and citations | 4.4 |
| 5 Claim check, blocked sentence, attest | the checker and the gate | 4.5, 4.6 |
| Known-limits reading | limits | `gtm/LIMITS.md` |
| 6 and 7 Coverage, sign-off, export | gate and Word file | 4.6 |

Add one beat after Q-25: if asked "has it been tested hiding an added sentence in a whole draft?" use section 5. `gtm/DEMO-SCRIPT.md` and `gtm/SALES-SHEET.md` still say the demo is not shown until Q-23 is answered and do not mention T-341; they are not updated by this brief.

## 8. Limits and roadmap

Full sheet: `gtm/LIMITS.md`. Open items live on `state/BOARD.md` as todo tasks for this product, nearly all low priority and offline. Not done: deployment to Azure, a real-tender test, A9 user-time stopwatch, owner spot-check of the L4 sample (T-295), drafter prompt improvements (stopped at v2; `EVAL.md` amendment 2026-12-04 item 1), pricing, real email, live payments.

## 9. Self-check quiz

1. What counts as a "caught" planted draft in T-341?
2. What were the T-341 numbers, and what were the two bars?
3. Name the two missed plants and the class each belongs to.
4. Why is "18 of 20" not the same as "18 of 20 stopped from export"?
5. Which three things made the test trustworthy (pre-register, blind, sealed)? Say what each means.
6. Why should you not promise "0 of 10 honest" to a buyer?
7. What does the gate do when the rules crash or time out?
8. Which verdicts can the owner attest, and which can never be attested?
9. Why does live AI in the app use recorded outputs for demos?
10. What does the L4 run say about the drafter that T-341 did not change?

### Answers
1. The draft is blocked and a blocking claim overlaps the planted sentence (`eval/t341/PREREG.md` "Scoring").
2. 18 of 20 caught (bar 14), 0 of 10 honest blocked (bar at most 3), cost $0.0669 (`state/DECISIONS.md` line 1267).
3. D08: widened scope (food waste rounds added). D12: an added qualifier, "always" (`eval/t341/sealed_set.json`).
4. Caught means blocked; an owner can attest an unsupported claim and export it (`DESIGN.md` 4.5).
5. Pre-registered: rules written before the data and the run. Blind: written by an agent who had not seen the checker. Sealed: file hashed and committed before the run, hash in every result row (`PREREG.md`).
6. The set is small and easy; earlier honest sets blocked 7 to 11 of about 15 and the L4 false-flag rate was 0.115 (`EVAL.md` amendment 2026-12-03, Results (L4)).
7. It marks the sentence not checked, which blocks (`claimcheck.py` `apply_rules_guarded`, line 4926).
8. Only `unsupported` can be attested; `contradicted`, `unchecked` and unknown never (`DESIGN.md` 4.5 amendment).
9. The app's trial caps (30,000 tokens a day per tenant) fit about one draft-plus-check pair, so live runs are limited (`DESIGN.md` 4.3).
10. It adds unsupported content in 10 of 100 sampled claims and puts gap markers on only 18 of 30 trap questions (`EVAL.md` "Results (L4)").
