# T-386 brief self-check (teacher, maker's own check; not a gate PASS)

Brief: `products/sme-council-tender-drafting/BRIEF.md`. Standard: `playbooks/comprehension-brief.md` plus the studio rules (diagram first, small example, then depth; plain English; terms defined; every claim sourced). A separate checker must still confirm; makers do not approve their own work (`CLAUDE.md` section 4).

| Requirement (comprehension-brief.md) | Where met in BRIEF.md | Status |
|---|---|---|
| Audience: picture first, small example, then depth | Order is section 1 diagram, 3 worked example, 4 depth; a second small diagram for the sample-data start sits in section 1 | Met |
| Plain English, define each term at first use | Intro paragraph defines claim, evidence passage, gate, tenant, scripted stand-in; other terms (attest, gap marker, recall) are explained where used. Some jargon (BM25, Responses API, composite foreign keys) is named without a plain definition | Partly met |
| 1. One-picture overview: user, app, AI, data, arrows labelled with what flows | Section 1 ASCII diagram, every arrow labelled; second diagram for `POST /api/sample-data` | Met |
| 2. 60-second story: problem, who, what, why AI is essential | Section 2 (five bullets, plus honest status) | Met |
| 3. One small example, end to end, with each step's input and output | Section 3 table (three-sentence cleaning-firm draft; evidence, draft, check, rules, gate, export) | Met |
| 4. Each component: what it does, key code paths, decisions and trade-offs (link ADRs), failure modes and what the user sees | Sections 4.1 to 4.8, plus 4.9 defence. ADRs linked: `ADR/0002-signer-attestation.md` (4.3, 4.6), starter ADR in Q8. Failure lines present in 4.1, 4.2, 4.6, 4.8; thinner for 4.3 (silent miss) and 4.4. `ADR/0001-demo-architecture.md` is not linked | Mostly met |
| 5. Buyer Q&A, fifteen, honest: price, data security, accuracy, wrong AI, setup time, integrations, UK GDPR and DPDP, support | Section 5, fifteen items: price Q5, security Q8 to Q10, accuracy Q1, Q3, wrong AI Q2, setup time Q12, integrations and support Q15, UK GDPR and DPDP Q15 | Met (setup time is "not measured"; DPDP answer is the data doc's "basics, needs legal review") |
| 6. Demo map: each demo step mapped to the system part | Section 6 table, including the new sample-data start | Met (demo script itself has not yet been updated for sample data) |
| 7. Limits and roadmap: what it can't do, what's next | Section 7, with a stage table (G4 not passed; main gaps deploy, CI, landing page) | Met |
| 8. Self-check quiz: ten questions, answers at the bottom | Section 8, ten questions, answers listed | Met |
| Every factual claim sourced from a file | File paths cited per claim. Line numbers removed where code may have moved; `state/DECISIONS.md` line 1267 and `state/QUESTIONS.md` line 204 kept (not re-verified after edits) | Mostly met |
| Do not invent numbers | Numbers come from `EVAL.md`, `eval/results/t341/v2.jsonl`, `DOD.md`, `recorded_s04.json` (3 checked_ok and 2 blocked counted from the file). Not re-run | Met |
| Honest current stage (G4 not passed) | Opening "Where the product stands" paragraph and section 7 table | Met |
| T-381 and DOD.md reflected | Section 4.8, section 1 second diagram, Q12 and Q15, quiz Q9 and Q10 | Met |
| Links resolve from the product root | Brief uses backticked paths only, no markdown links; paths already relative to the product root or prefixed `app/`, `state/`, `playbooks/`, `products/_starter/`. Pointer `app/BRIEF.md` links `../BRIEF.md` | Met |

## Requirements not fully met or not verified

1. Jargon without plain-English definitions (BM25, Responses API, composite foreign keys): the first is explained only as "re-rank", not defined.
2. I did not re-run any test or the live model; the brief says so.
3. The Q&A states some answers from documents (`gtm/SALES-SHEET.md`, `DESIGN.md`, `EVAL.md`) that I carried over from the earlier brief and did not re-open this session (for example the 34 of 45 flagged drafts, 40 of 40 planted facts, the competitor 99 GBP price); `DOD.md` and the earlier refresh corroborate the competitor price only.
4. `gtm/DEMO-SCRIPT.md` and `gtm/SALES-SHEET.md` still refer to `app/BRIEF.md` (the pointer keeps these resolving) and the demo script still treats Q-25 as open. I did not edit them (outside this task).
5. Board state (T-382, T-383) changes hourly; the stage table is dated by wording only.
