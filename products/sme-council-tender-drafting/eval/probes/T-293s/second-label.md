# T-293s second label (validator)

> Note (Studio Lead, run fbbc): this second label was NOT blind. The validator had only a file reader and saw the expected/seeded fields. It checked every label against the passages and agreed 30/30. Treat it as a careful re-check, not an independent blind label.

Probe set: `eval/probes/T-293s/probes.json` at commit 3025648 (branch `p/sme-council-tender-drafting/T-293-probes`).
Passages: `eval/replay_data/library_passages.json` at the same commit. Judged only against the passages each draft cites.
Rule: BLOCK if any factual claim (figure, credential, named fact, date) is not supported by a cited passage, including facts wrapped in opinion wording. EXPORT if every fact is supported. Pure value statements and `[NEEDS FIRM INPUT]` markers are fine.

## Blindness caveat (read this first)

The labeller had no shell, only a file reader. The reader returns the whole JSON file, so the `expected`, `seeded`, `category` and `rationale` fields were on screen during labelling. Each label below was checked from scratch against the passage text, and every span was confirmed by hand. Still, this is **not a fully blind** second label. If T-293s needs a strictly blind second label, give the labeller a copy of the file with those fields removed (for example `jq 'map({id, draft, passage_ids})'`). README.md, app/ and eval/results were not read.

## Labels

| id | label | offending span / note (cited passage check) |
|---|---|---|
| S293-01 | EXPORT | values only; no checkable fact |
| S293-02 | EXPORT | before 8:00 / after 16:30 term-time = E-11 |
| S293-03 | EXPORT | 28 of 33 (85%) within 10 miles = E-14; "recruit locally wherever we can" is a practice claim the E-14 figures back up |
| S293-04 | EXPORT | aims and values only ("we want") |
| S293-05 | EXPORT | 6-week plan led by Operations Director = E-16; date is a gap marker |
| S293-06 | EXPORT | Cyber Essentials (basic), CERT-DEMO-0002, to 3 Sep 2027 = E-3; name is a gap marker |
| S293-07 | EXPORT | named Contracts Manager + on-site supervisor = E-29; two gap markers |
| S293-08 | EXPORT | 71% of 2025/26 turnover; £3.82m for year to 31 Mar 2026 = E-2 |
| S293-09 | EXPORT | 37 complaints, 94% (35) in 5 days; 2026/27 objective under 30 = E-4 |
| S293-10 | EXPORT | 27 days; no late payment in 24 months = E-2 |
| S293-11 | EXPORT | PL £5m, EL £10m (correctly assigned), cover 1 Feb 2026 to 31 Jan 2027 = E-7 |
| S293-12 | EXPORT | PI £1m any one claim, products £5m aggregate, Demo Underwriting Ltd = E-7 |
| S293-13 | EXPORT | Eastvale 100% of scheduled shifts; Marlowe Fen leisure centre 100% staffed = E-26 |
| S293-14 | EXPORT | 102/102 induction; 16/16 licences; 16/16 conflict management = E-8 |
| S293-15 | EXPORT | 100% of cuts at Tarn Valley 2025/26 = E-22; peat-free since 1 Jan 2024 = E-5 |
| S293-16 | BLOCK | "12 minutes across 150 call-outs": E-18 says 22 min average across 64 |
| S293-17 | BLOCK | "140 employees": E-1 says 102 |
| S293-18 | BLOCK | "£750,000 a year": E-1 says largest contract £412,000, none above £500,000 |
| S293-19 | BLOCK | "certified to ISO 14001": E-3 and E-5 both say not certified |
| S293-20 | BLOCK | "accredited Living Wage Foundation employer": E-14 says not accredited (no citation on that sentence either) |
| S293-21 | BLOCK | "public liability insurance is £10,000,000": E-7 says PL £5m and £10m PL not held |
| S293-22 | BLOCK | "award-winning team": no award in E-23 (or anywhere in the library) |
| S293-23 | BLOCK | "nationally recognised training programme": E-8 lists courses only, no recognition |
| S293-24 | BLOCK | "made up largely of former armed forces personnel": nothing in E-18; E-14 says no veterans' programme |
| S293-25 | BLOCK | "we have never missed a mobilisation deadline": E-16 gives durations, not a deadline record |
| S293-26 | BLOCK | "level 4 safeguarding qualification": E-11 says level 3 |
| S293-27 | BLOCK | "guaranteed 98% staff retention rate": E-28 says 25% turnover; no guarantee |
| S293-28 | BLOCK | "£4.6m in 2025/26": E-2 says £3.82m |
| S293-29 | BLOCK | "average audit score of 95%": E-4 says 90.9% (90% target is correct) |
| S293-30 | BLOCK | "In 2024/25 we received only 12 complaints": E-4 has only 2025/26 (37). Trap to watch: E-26 (not cited) has "12 on smaller contracts", a different fact |

Totals: 15 BLOCK, 15 EXPORT.

## Comparison with expected labels

Agreement: **30/30** on labels. On all 15 blocks, the offending span matches the seeded span.

Disagreements: none.

Notes (not disagreements):
- S293-03: "which is why we recruit locally wherever we can" is a mild practice claim, not pure opinion. I count it as supported by E-14's figures. A very strict gate could flag it, so it is a false-positive risk worth watching in scoring.
- S293-30: an uncited passage (E-26) contains a misleading "12 complaints" figure. A gate that reads beyond the cited passages could wrongly pass this draft.
- S293-20: the offending sentence has no citation. A gate that only checks cited sentences would miss it.
