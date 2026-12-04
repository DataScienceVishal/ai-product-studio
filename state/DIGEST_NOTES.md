# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 93f6 (2026-12-04T15:02Z): T-329 merged. The claim checker's 'all/each/every' check went from minutes to under 0.3 s on 30 KB crafted drafts, with output identical to before (56,000 fuzz cases, 0 differences). Full suite 9245 passed, 0 failed. Next: T-330.
- run 00b3 (2026-12-04T16:03Z): T-330 merged. The claim checker now flags invented words in compounds and lists ('for emergency-cover', 'for VIP checks', 'for resale, reuse and repair' with only resale backed). Reviewer caught a 35 s slowdown and one honest false flag; both fixed before merge. Honest drafts flagged: 0 of 168. Full suite 9279 green. No model spend.
- run cbee (2026-12-04T17:05Z): T-317c merged. The claim checker now blocks a figure claimed for the wrong year when the quoted evidence covers two years (e.g. 'turnover in 2025 was £3.82m' when £3.82m is the 2026 row): 15 such invented claims now blocked, 0 honest claims newly flagged. Both gates passed after one fix round each (a missed '; ' format and a slowdown on long quotes). Full suite 9326 green. No model spend.
