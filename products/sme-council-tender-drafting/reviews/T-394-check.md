# T-394 check: demo script sample-data start, brief term definitions

Checker: reviewer. Branch `p/sme-council-tender-drafting/T-394`, head checked 5f725c71 (plus the checker's fix commit). Docs-only diff: `gtm/DEMO-SCRIPT.md`, `BRIEF.md`.

## Verdict: PASS (after small factual fixes made by the checker)

## Evidence checked

| Claim in script / brief | Source | Result |
|---|---|---|
| Button "Try with sample data", owner only, only while library empty | `tender.tsx` `EvidencePage` lines 577-589 (`data.documents.length === 0` and `me.user.role === "owner"`) | OK |
| 409 on second load, owner dependency | `routes/tender.py` `/sample-data` lines 76-87 (`Depends(owner)`, 409 on `sample_data_exists`); `demo_seed.py` `has_evidence` | OK |
| Lands on pack page | `tender.tsx` `loadSample` `navigate("/pack?id=...")` | OK |
| Banner text and on Pack, Checklist, Draft, Coverage | `SAMPLE_BANNER` line 60; `SampleBanner` used at 291, 464, 688, 945 | OK, verbatim |
| 32 evidence files, 12 requirements, 5 drafts | `ls app/backend/app/tender/sample/evidence` = 32; `recorded_s04.json` 12 requirements; tests assert 32/12/5 | OK |
| 3 clean, 2 blocked by one unsupported claim each | `recorded_s04.json`: 4.1, 4.2(b), 4.4(a) `checked_ok`; 4.2(a), 4.3 `blocked`, one `unsupported` each | OK |
| 4 questions undrafted | 4.4(b), 4.5, 4.6, 4.8 (test line 109) | OK (3 mandatory items also have no draft, which is normal) |
| Quoted unsupported sentences 4.2(a) [E-17] and 4.3 [E-1], and reasons | `recorded_s04.json` claim `span`, `reason` | OK, verbatim |
| Pack file `S04-cleaning-halls-and-toilets.docx` | `app/backend/app/tender/sample/`; `demo-data/SOURCES.md` line 30 | OK |
| S08 / S12 in D1, not loaded | `demo-data/SOURCES.md` lines 34, 38; seed loads only S04 | OK |
| Card / button names: Tender documents, Questions, Confirm the checklist, In your library, Add evidence, Source passages, Draft the answers, Check the claims, Claims, Sentences the check could not support, Attest this sentence, What is answered, Sign off this pack, Export Word document | `tender.tsx` lines 299, 322-323, 333, 480, 562, 577, 718, 723, 741, 845, 859, 949, 994, 1025 | OK |
| `/help` linked as "Help" in header, works signed out, FAQ topics | `App.tsx` lines 10, 66, 127; `App.test.tsx` "serves /help signed out"; `app.tsx` `Help` covers all 9 topics listed | OK |
| Q-25 answered A, line 204 | `state/QUESTIONS.md` line 204 | OK |
| 5-minute timing, Known-limits beat mandatory | Beats 0:00 to 5:00 contiguous; 3:50-4:20 Known limits retained; spoken disclosure unchanged | OK |
| No prices | Only "$0.0669" eval cost; cost objection answers "Not set and not offered" | OK |
| Sample results labelled scripted | Opening line, step 3 banner, lean-in "recorded and scripted, say so", rule paragraph | OK |
| BM25 definition | `tender/evidence.py` `_bm25` (idf-weighted, saturating tf, length-normalised) | Fixed wording (see below) |
| Responses API definition | `app/ai.py` docstring: v1 Responses `POST {endpoint}/openai/v1/responses` vs chat completions | OK |
| Composite foreign key definition | `DESIGN.md` line 60 `(tenant_id, parent_id) -> parent(tenant_id, id)` | OK |

Tests: `pytest -q tests/test_tender_demo_seed.py` 13 passed (the seed and endpoint the script relies on).

## Fixes made by the checker (small, factual)

1. Pack title is "S04 Cleaning of halls and toilets (sample)" (`recorded_s04.json` `pack.title`), not without "S04".
2. Walkability: the seeded demo owner (`python -m app.tender.demo_seed`) already has the sample loaded (`seed_demo` loads it), so the button never shows for that account. The script told the presenter to click it anyway. Now says: skip the click and open the pack from Tender packs.
3. Header link is "Evidence" (`App.tsx` line 122); the page title is "Evidence library". Clarified, and that the button sits in the "In your library" card.
4. The `scripted-demo (offline, not a live AI run)` model label is in the data (`MODEL_LABEL`, returned by the API) but is not rendered anywhere in `tender.tsx`. Script said the drafts "are labelled" with it; now says the banner is the on-screen label.
5. Lean-in beat Click column said "Check the claims". On the sample that is a live AI call, against the script's own "do not rely on a live run". Now: Open answer on 4.2(a), Claims card already populated, do not click Check the claims. The link label "Open answer" is used for the draft beat too.
6. Sign-off/Export beat: on the sample, sign-off is blocked (4 undrafted questions, 2 blocked drafts), so "Sign off this pack" stays disabled and "Export Word document" only renders after sign-off (`tender.tsx` 994 vs 1025). Script implied clicking both. Now: point at "Sign-off is not possible yet" and describe the Word file.
7. BRIEF BM25: "how many of the question's rare words they contain" understated it; now "the question's words they contain, giving more weight to rarer words, less extra credit for each repeat, and adjusting for passage length".

## Suggestions (non-blocking)

- If the demo must show a real export, it needs a sample where every question is answered and the owner attests the two flagged sentences; today the sample cannot reach export without live drafting. Consider a follow-up: either draft the 4 remaining questions in `recorded_s04.json`, or state in `gtm/LIMITS.md` that the sample stops at sign-off.
- Show the draft's `model` value on the Draft page for sample drafts, so the "scripted" label is visible per answer, not only in the banner.
