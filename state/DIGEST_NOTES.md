# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 2196 (19:19-19:50Z): T-462 (tender name checker) re-check 3 confirmed the last hole is closed but found its mirror image: an invisible mark placed just before ™ ('Tom™kins' with a hidden character) let an invented name through. Fixed (d333231d), full suite green (13881 passed / 0 failed). Waiting for re-check 4, then merge.
- run 17ea (20:19-21:00Z): T-462 (tender name checker: hidden characters and ™/² marks can no longer split an invented name so it slips through) passed its 4th review and is merged to main (0bed388e); full suite green on the merged tree (13881 passed / 0 failed). Leftover edge cases are low and parked as T-463.
- run cc52 (2026-12-13T21:36Z): tender demo polish merged (T-393 slice 1): sample packs flagged by a real database column, "Try with sample data" now also on the empty Packs page, each draft shows which model wrote it (sample drafts say they are not live AI), LIMITS.md notes the sample can't reach export without live drafting. Reviewer PASS, all tests green.
- run cc52: T-393 slice 2 merged: offline drafts are now labelled honestly (recorded sample vs offline stand-in vs live model).
- run cde1 (22:19-22:47Z): T-393 test hygiene merged: the database migration test now runs without superuser rights (it would have failed on a normal hosted database), and a frontend test no longer leaks a setting into later tests. Reviewer PASS, full suite green (13900 passed / 0 failed). Remaining T-393 items need an approved AI spend cap.
- run 3ce4: scout round 21 (T-464) checked 15 new ideas; none survived (each had a cheap or free incumbent, e.g. FRS 102 leases from ~£20/mo, umbrella checks free). Nothing to rank. Details: state/ideas/T-464-scout.md.
- run 3ce4: T-360 merged (tighter near-linear timing test at 64 KB, closed-group eval test, ledger hook documented). Suite 13886 pass.

- run ff84 (2026-12-14T00:44Z): tender claim checker speed fix merged (T-371 F1). A huge pathological claim now checks in 0.12 s instead of 3.2 s; same verdicts on 60,720 test cases. Full suite green (13,890 pass).

- run 63b0 (01:19-02:20Z): tender claim checker: invented claims that quote the wrong year from a "2021 / 2022" style block now get blocked (T-371b, merged 3b261cc6). An attempted fix for one honest false block was dropped after review found it let invented claims through twice; that honest case stays blocked (safe side). Full suite green (13,954 pass / 0 fail).
- run 07b8 (02:19-03:13Z): tried T-371 F4 (one honest tender sentence falsely blocked when units sit between label rows). Three fix attempts, each caught by the reviewer letting invented claims through; dropped, the checker stays strict. Lesson: label/value recall fixes keep leaking, so the studio is moving off checker lows.

- run 0ed0 (03:55Z): tender attestation screens tidied (T-314 done, merged 7d4eec54). Errors on attest/withdraw no longer vanish after a reload; Redraft warns how many attestations need redoing; the help text and privacy notice draft now say exactly what cancels an attestation and what the exported file shows. 13954 backend + 467 frontend tests green.
- run bd97 (04:19-04:50Z): tender attestations finished (T-313 done, merged 52fdf7fe). The Word export header now shows one line per signer, and the attested sentences and notes sit in a disclosure table in the body, so long notes no longer fill every page. Attestations replaced by a re-check or a new draft are now recorded as "superseded", not just left orphaned, so the audit trail separates them from ones a person withdrew. Short notes in Thai and similar scripts are accepted again. Full suite green (13976 passed).
