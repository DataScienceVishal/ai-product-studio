# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run be88 (T-220, done): fixed the tender-extraction bug found by the first live run. The AI can now only label an item as question, mandatory, deadline or other, so real questions and must-meet requirements no longer vanish into 'other'. A word limit shared across several questions is no longer copied onto each one. Reviewer found the shared-limit check was too loose, it was tightened, then PASS; 1444 tests pass. Next: re-run the T1 live calibration (about $0.28 worst case, inside the approved $6) and carry on to the configuration freeze.
