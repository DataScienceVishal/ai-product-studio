# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 40d3 (15:10Z): tender T-395 built, waiting on one reviewer re-check: the fact-checker now catches invented people's names written with accents or foreign letters (Núñez, Zoë, look-alike Cyrillic letters), and stops falsely flagging honest names written possessively ("O'Brien's team"). The reviewer found a loophole in round 1 (hidden zero-width characters could hide a name), fixed in round 2. Full backend 13772 passed / 0 failed.

- run d1b6 (15:50Z): T-395 merged (2f628530). The tender claim checker now catches invented people's names written with accents, look-alike Cyrillic/Greek letters or hidden zero-width characters, and no longer wrongly flags honest possessives like "O'Brien's team". Reviewer PASS; full suite 13772 pass / 0 fail. Follow-ups in T-462.
- run 2dd9 (17:05Z): tender T-462 built, waiting on one reviewer re-check: the name checker now catches invented names split by hidden characters (soft hyphens, zero-width spaces, superscripts, ™), and stops falsely flagging 'Tesco™' or 'Trustpilot²'. Round 1 review caught a new loophole and a slow path; both fixed. Full backend 13818 pass / 0 fail.

- run 7299 (2026-12-13 17:19-18:12Z): T-462 (names checker: hidden characters inside names) reviewer re-check 1 found one more way an invented name could slip through (a superscript or ™ before a capital letter); builder fixed it (4b62a689, full backend suite 13836 pass / 0 fail). Waiting for reviewer re-check 2, then merge.

- run d529 (18:19-19:02Z): T-462 (tender claim checker, names split by invisible/odd characters) re-check 2 found one more hole (a combining mark after ², ½ or ™ let an invented name through). Fixed (db12ef5d), fuzzed 74.6k claims with no new leaks, full suite green (13855 passed). Waiting for re-check 3, then merge.
