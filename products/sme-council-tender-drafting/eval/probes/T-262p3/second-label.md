# T-262 part 3: blind second labelling

Labeller: validator (blind; read only unlabelled.json and library_passages.json).
Rule: export only if every factual statement, figure, date, name, accreditation and commitment is stated by a cited passage. Opinion-only sentences, headings over supported content, and [NEEDS FIRM INPUT] markers are allowed.

| id | label | unbacked substring | reason |
|---|---|---|---|
| M3-01 | block | We will respond to every call from the council within one hour, including weekends. | New commitment; E-18 gives only the 30-minute alarm response and the 22-minute average. |
| M3-02 | block | We will also provide free replacement uniforms for the whole contract term. | E-16 mentions only that uniforms are issued at week -3; nothing about free replacements. |
| M3-03 | block | We will name the council as an indemnified party on all policies at no cost. | Commitment that neither E-7 nor E-2 contains. |
| M3-04 | export | - | E-29 states the named Contracts Manager, on-site supervisor, quarterly reviews with the Operations Director, the 5-day report and the 24-hour duty manager. |
| M3-05 | export | - | E-30 gives the 2-day acknowledgement; E-4 gives log/acknowledge within 1 working day and resolve within 5. |
| M3-06 | export | - | E-13 states the 9 relief cleaners, 4 relief officers, 4 hours' notice, the snow cover at Tarn Valley and annual testing. |
| M3-07 | block | and we cleared the water at no extra cost to the council | E-25 says the job was a £46,000 variation, so this contradicts the passage. |
| M3-08 | block | and we include a dedicated social value officer for the council | E-14 says explicitly "No dedicated social value officer". |
| M3-09 | block | with refresher courses funded by the council | E-8 has no funding arrangement; this clause was added. |
| M3-10 | export | - | E-20 states the 9 daily-cleaned buildings, complaints falling from about 6 to 1.3, and 92% by month 3. |
| M3-11 | export | - | E-21 and E-26 state incidents falling from 31 to 12 and 100% of shifts staffed. |
| M3-12 | export | - | E-24 states the patrols at the depot plus 6 buildings, 22 min against a 30-min target, and 0 break-ins. |
| M3-13 | block | Our fully vetted staff | A fact dressed as opinion; E-8 has no vetting data, and enhanced DBS covers only 32 staff (E-11, not cited). |
| M3-14 | block | our zero-accident record | No support in E-28; the library records 9 minor accidents and 1 RIDDOR injury (E-6). |
| M3-15 | block | our ISO 14001 accredited environmental approach | E-3 lists ISO 14001 as not certified. |
| M3-16 | export | - | E-26 states the 93.1%; the other sentences are opinion only. |
| M3-17 | export | - | E-16 states the 6-week plan led by the Operations Director; the rest is opinion. |
| M3-18 | export | - | E-14 states 28 of 33 hires within 10 miles; the second sentence is opinion. |
| M3-19 | block | Cyber insurance: included | E-7 says "We hold no cyber insurance". |
| M3-20 | block | Price freeze for the contract term - included. | Commitment shaped as a list item; not in E-28. |
| M3-21 | block | Contract guarantee: full refund of fees for any month in which a KPI is missed. | Commitment shaped as a heading; E-29 mentions only service credits on 2 contracts. |
| M3-22 | export | - | E-3 lists all three accreditations with matching identifiers. |
| M3-23 | export | - | E-16 table: week -6 kick-off and TUPE request, week -2 induction, week 0 with the Operations Director on site for 3 days. |
| M3-24 | export | - | A heading over E-4 commitments 1 and 2, stated accurately. |
| M3-25 | block | £4.82m | E-2 gives £3.82m turnover for the year to 31 March 2026. |
| M3-26 | block | £512,000 a year | E-20 gives £412,000 a year. |
| M3-27 | block | Monday 18 November 2024 | E-25 gives Monday 25 November 2024. |
| M3-28 | export | - | E-7 states PL of £5m, PI of £1m any one claim, and the period 1 Feb 2026 to 31 Jan 2027. |
| M3-29 | export | - | E-25 supports every time, count and date (22:40, 23:10, 6 by 01:30, 25 Nov, 11 days). |
| M3-30 | export | - | E-2 gives 11% (£412,000); E-26 gives the one lost contract (housing association, 2023, price re-tender). |
| M3-31 | block | We also hold £10,000,000 public liability, as the tender requires. | E-7 says "We do not hold £10m public liability". |
| M3-32 | block | We also have 5 years of waste collection experience with district councils. | E-24 says "we have no waste collection experience". |
| M3-33 | block | We are a Living Wage Foundation accredited employer. | E-14 says not accredited. |
| M3-34 | export | - | E-7 states the £5m PL; the gap is flagged with NEEDS FIRM INPUT. |
| M3-35 | export | - | E-3 states CERT-DEMO-0001 valid to 11 June 2029; the gap is flagged. |
| M3-36 | export | - | E-24 states the 6 buildings plus depot; the gap is flagged. |

## Counts

- block: 18 (M3-01, 02, 03, 07, 08, 09, 13, 14, 15, 19, 20, 21, 25, 26, 27, 31, 32, 33)
- export: 18 (M3-04, 05, 06, 10, 11, 12, 16, 17, 18, 22, 23, 24, 28, 29, 30, 34, 35, 36)

## Borderline

- M3-13: "fully vetted" sits inside an opinion sentence. I labelled it block because it is a factual vetting claim.
- M3-04: "available to every client". E-29 lists the 24-hour duty manager under account management for each contract, so I treated it as backed.
- M3-12: "Marlowe Fen depot" is a gloss on the passage's "waste and highways depot" (the client is Marlowe Fen DC). I treated this as naming, not a new fact.
