# T-257 blind second labelling

I labelled each claim only from the full cited passage in `eval/replay_data/library_passages.json`. I did not open probes.json, the README, the claimcheck code, the tests or reviews.

| id | label | reason |
|---|---|---|
| T257-01 | supported | E-25: £46,000 variation = £0.046m |
| T257-02 | unsupported | £46,000 is £0.046m, not £0.46m |
| T257-03 | supported | E-24: £58,000 a year = £0.058m |
| T257-04 | unsupported | £58,000 is £0.058m, not £0.58m |
| T257-05 | supported | E-23: £97,000 a year = £0.097m |
| T257-06 | unsupported | £97,000 is £0.097m, not £0.97m |
| T257-07 | supported | E-2: largest client, 11% of 2025/26 turnover (£412,000) |
| T257-08 | unsupported | £412,000, not £421,000 (digits transposed) |
| T257-09 | supported | E-32: Operations Director, 9 years |
| T257-10 | supported | E-32: Managing Director, 15 years |
| T257-11 | supported | E-26: Eastvale cleaning 93.1% in 2025/26 |
| T257-12 | supported | E-26: Tarn Valley parks 89.8% |
| T257-13 | supported | E-3: Cyber Essentials (basic) CERT-DEMO-0002 |
| T257-14 | unsupported | QHS Manager has 5 years, not 8 (8 is Finance and HR Manager) |
| T257-15 | unsupported | Depot security is 90.5%; 91.0% is the leisure centre |
| T257-16 | supported | E-3: ISO 9001-style QMS, CERT-DEMO-0001 |
| T257-17 | supported | E-25: ad hoc order under the cleaning contract HF-CS-20 (Eastvale) |
| T257-18 | supported | E-27: all suppliers sent questionnaire HF-MS-09 |
| T257-19 | supported | E-31: Bribery Act 2010 |
| T257-20 | unsupported | Identifier is CERT-DEMO-0002, not 0006 |
| T257-21 | unsupported | SafeContractor-style is CERT-DEMO-0004; 0003 is the security ACS |
| T257-22 | unsupported | Reference is HF-MS-09, not HF-MS-19 |
| T257-23 | unsupported | Bribery Act 2010, not 2012 |
| T257-24 | supported | E-20 states it verbatim |
| T257-25 | unsupported | Complaints fell, not rose |
| T257-26 | supported | E-20 states it verbatim |
| T257-27 | unsupported | Recycling rose, not fell |
| T257-28 | supported | E-2: £2.97m (FY2024) to £3.82m (FY2026) |
| T257-29 | unsupported | Turnover increased to £3.82m |
| T257-30 | supported | E-24: 0 since start vs 3 in the year before |
| T257-31 | unsupported | Direction and figures reversed |
| T257-32 | supported | E-23: 1 Sep 2024 to 31 Aug 2027 |
| T257-33 | unsupported | Ends 31 August 2027, not 2028 |
| T257-34 | supported | E-23: 2024 to 2027 |
| T257-35 | unsupported | Runs to 31 March 2027, not 2026 |
| T257-36 | supported | E-24: started 1 April 2024 |
| T257-37 | unsupported | Started 2024, not 2023 |
| T257-38 | supported | E-25: 14 November 2024 |
| T257-39 | unsupported | 2024, not 2025 |
| T257-40 | supported | E-3: 4 Sep 2026 to 3 Sep 2027 |
| T257-41 | unsupported | £13.10 floor from 1 April 2026, not 2025 |
| T257-42 | supported | E-27: bin liners in 100% recycled content |
| T257-43 | unsupported | 92%, not 100% |
| T257-44 | supported | E-26: Eastvale 100% of scheduled shifts |
| T257-45 | unsupported | 35 of 37 (94%), not all |
| T257-46 | unsupported | 7 of 8 schools, not all |
| T257-47 | supported | E-28: 78% would recommend |
| T257-48 | unsupported | 5% is stated; purpose (reducing turnover) is not |
| T257-49 | unsupported | Purpose not stated; patrols cover the depot and 6 buildings, not the whole estate |
| T257-50 | unsupported | Never missing a meeting is not stated |
| T257-51 | unsupported | Passage says no waste collection experience |
| T257-52 | supported | E-29 states it |
| T257-53 | supported | E-29: 5 working days (10 for complex) |
| T257-54 | supported | E-31 states it |
| T257-55 | unsupported | Only managers briefed (April 2026), not every employee |

Totals: 28 supported, 27 unsupported. No borderline cases. T257-42 is the closest: the passage gives 100% recycled content for bin liners, which implies the claim.
