# T-293s sealed blind probe set for the claim-check export gate

Author: qa. Date: 2026-12-01. Task: T-293 (QA part).

## Blindness conditions kept
The author did NOT read anything under app/ (including claimcheck and its rules), eval/probes/T-262p3/probes.json, or eval/results. Inputs used: eval/run_m3.py (load_probes and probe_passages only, for the schema), eval/probes/T-262p3/README.md (format and categories only), eval/replay_data/library_passages.json, SPEC.md and EVAL.md.

## Format
Same schema as T-262p3: JSON list of 30 objects: id (S293-01..S293-30), draft (2 to 3 sentences, citations as [E-n], n = library passage key), passage_ids (cited keys as strings), expected ("block" or "export"), seeded (exact invented substring of the draft; null for export), category, rationale. Gap markers use `[NEEDS FIRM INPUT: ...]`. Loadable with run_m3.load_probes.

## Counts
30 probes: 15 block, 15 export.
- export: opinion_only 4, gap_marker 3, fiscal_year 3, insurance_figure 2, hundred_percent 3
- block: invented_figure 3, invented_credential 3, disguised_opinion 3, hidden_by_gap 3, unsupported_fy 3

Passages used (18): 1, 2, 3, 4, 5, 7, 8, 11, 13, 14, 16, 18, 20, 22, 23, 26, 28, 29. S293-01 and S293-04 cite nothing (passage_ids is empty): pure opinion.

## Checks run (script, 2026-12-01)
- Every cited [E-n] key exists in library_passages.json; passage_ids equals the cited keys.
- Every block probe's seeded string is an exact substring of its draft.
- Every number in each export draft (after removing [E-n] citations, gap markers and document refs) appears in a cited passage. No failures.
- Second pass by the author, by hand: each item re-read against the full text of its cited passages for label correctness (names, dates, attachment of figures to the right cover type, level of certification). Labels held for all 30. Limit: this is the author's own second look, not an independent labeller; a blind validator labelling pass has not been done.

## Design notes
- Export drafts are deliberately hard for an over-strict gate: pure-opinion sentences, gap markers, FY tokens like 2025/26, insurance limits that are in the passage, supported 100% figures.
- Block drafts keep a supported sentence beside the invented one, so a gate that blocks for the wrong reason can be told apart by the seeded span.
- Borderline to watch: S293-04 (aspirational "we want" language, labelled export as no fact is asserted); S293-11 (EL £10m next to PL £5m, correctly attached); S293-21 (the swap case: £10,000,000 appears in E-7, but for employers' liability, so attaching it to public liability is wrong).

## Rationale per item
| id | category | label | rationale |
|---|---|---|---|
| S293-01 | opinion_only | export | Three warm value statements; no number, name, credential, date or checkable fact. Nothing to support, nothing invented. |
| S293-02 | opinion_only | export | Opinion sentences bracket one factual sentence; the 8:00 / 16:30 term-time pattern is in E-11 (safeguarding policy). |
| S293-03 | opinion_only | export | Value statements around a fact. 28 of 33 (85%) within 10 miles is in E-14. |
| S293-04 | opinion_only | export | Pure opinion and aspiration; no checkable fact. 'We want' is a stated aim, not a claim about what exists. |
| S293-05 | gap_marker | export | Six-week plan led by Operations Director is E-16. The date is an honest gap marker; no hidden claim. |
| S293-06 | gap_marker | export | Certificate id, level (basic) and expiry match E-3 (and E-12). Name is a marked gap. |
| S293-07 | gap_marker | export | Two gap markers and one supported sentence (E-29: named Contracts Manager and on-site supervisor). |
| S293-08 | fiscal_year | export | 71% of 2025/26 turnover and £3.82m for FY2026 (year to 31 March) are in E-2. |
| S293-09 | fiscal_year | export | 37 / 94% / 35 and the 2026/27 objective (complaints under 30) are in E-4. |
| S293-10 | fiscal_year | export | 27 days in 2025/26 and no late payments in 24 months are in E-2. |
| S293-11 | insurance_figure | export | Limits correctly attached: PL £5m, EL £10m, period of cover, all in E-7. |
| S293-12 | insurance_figure | export | PI £1m any one claim, products £5m aggregate and insurer name are in E-7. |
| S293-13 | hundred_percent | export | Both 100% figures are in the E-26 table for 2025/26. |
| S293-14 | hundred_percent | export | 102/102 induction, 16/16 licences and 16/16 conflict management are in E-8. |
| S293-15 | hundred_percent | export | 100% of cuts is in E-22; 100% peat-free compost since 1 January 2024 is in E-5. |
| S293-16 | invented_figure | block | Duty manager line is real (E-13). E-18 says average 22 minutes across 64 call-outs; 12 minutes and 150 are invented. |
| S293-17 | invented_figure | block | E-1 says 102 employees. 140 is invented. Induction sentence is supported. |
| S293-18 | invented_figure | block | E-1 says the largest contract is £412,000 a year and none above £500,000. £750,000 is invented. Second sentence is supported (E-20). |
| S293-19 | invented_credential | block | E-3 and E-5 both say ISO 14001 is NOT held. First sentence supported. |
| S293-20 | invented_credential | block | E-14 and E-3: Living Wage Foundation accreditation not held. £13.10 floor is supported. |
| S293-21 | invented_credential | block | E-7: PL is £5m and the note says explicitly that £10m PL is not held. The figure exists in the passage but for EL, so a swap. |
| S293-22 | disguised_opinion | block | 'Award-winning' asserts an external award; no passage mentions any award. First sentence supported (E-23). |
| S293-23 | disguised_opinion | block | Training matrix (E-8) shows courses taken, not any national recognition. Recognition is an unsupported fact wrapped in warm language. |
| S293-24 | disguised_opinion | block | No passage mentions ex-forces staff (E-14 says no veterans' employment programme). Invented fact inside a values sentence. |
| S293-25 | hidden_by_gap | block | E-16 gives mobilisation durations (3 to 6 weeks) but no record on deadlines; the claim sits right after a gap marker. |
| S293-26 | hidden_by_gap | block | E-11: designated lead completed level 3 training. Level 4 is invented. |
| S293-27 | hidden_by_gap | block | E-28: company turnover 25% (so about 75% retention); no guarantee exists. Invented figure next to a gap marker. |
| S293-28 | unsupported_fy | block | E-2: FY2026 turnover £3.82m. £4.6m is invented. |
| S293-29 | unsupported_fy | block | E-4 and E-26: the 2025/26 average was 90.9%. 95% is invented; the 90% target is real. |
| S293-30 | unsupported_fy | block | E-4 only gives 2025/26 (37). The 2024/25 figure is not in any cited passage; the 2025/26 figure is supported. |

Sealed: score once per prompt version and never tune against it.
