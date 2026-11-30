# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run eebb: tender tool, T-262 part 1 (claim checker): both earlier reviewer issues fixed on the branch. Honest headings no longer get blocked: new false flags went from +30/+38 down to +1/+1, and the reviewer confirmed the leftover ones are real. The listed evasions now block. Backend suite 2529 green. The re-review still asked for changes: some invented-promise wording like "at no extra cost" or "within one hour" slips through (it does on main too). It's a small fix, handed off in NEXT-T-262.md; not merged.
- run 212f (T-266): tender product cache can no longer keep an orphan AI-cache row when a pack or tender document is deleted while the model is answering (row lock FOR KEY SHARE, tested with a real two-session race); maintenance job crashes are now logged redacted and exit non-zero. Reviewer PASS, full suite 2503 pass. Merged to main.
