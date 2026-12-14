# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run fa3e: security pass on the newest tender code (attestation notes, export disclosure section, sample label): PASS, nothing high or medium. Two small hardening fixes merged (hidden characters can no longer pad the 12-character source note; stacked accents can't draw over the disclosure table in the Word file). Small follow-up T-473: notes with emoji were briefly refused; fixed in T-473 (selectors stripped, help text now mentions hidden characters).
- run 63be: T-474 (attestation note: client now sends the same stripped note the server stores; selector padding can no longer hit a generic 422) built, reviewer PASS, waiting to merge. Found the backend suite red on main on slower machines (a claim-checker speed test, 1.18 s vs 1.0 s budget); filed T-475 to make it faster without loosening the test, builder started.
- run 63be update: T-474 and T-475 both merged (e1435edb). The claim checker's name scan is ~10x faster with identical output (fuzz-checked), and the backend suite is green again: 14057 passed, 0 failed.
