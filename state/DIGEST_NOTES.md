# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
  Later in run 845b: reviewer re-checks 3, 4 and 5 found four more narrow ways an invented insurance or headcount claim could slip through (a "cancelled" or "lapsed" note elsewhere in the passage, a third party holding the cover, symbols, a dash meaning nil cover). Each was fixed fail-closed by switching to an allowlist. Branch at a4d9fa28, suite 5607 pass, 0 fail. Still not merged: re-check 6 is next.
- Run 597d (T-293b): reviewer re-check 6 confirmed the dash/nil-cover hole is closed and honest table rows still export. It found one more narrow gap: an empty table cell ("| |") made the checker ignore part of the passage, so an invented insurance claim could export. Fixed fail-closed at 342a2b90 with 13 new tests; suite 5620 pass, 0 fail. Still not merged: re-check 7 is next. The live measure fits the money already left in its budget, so no budget change is needed.
