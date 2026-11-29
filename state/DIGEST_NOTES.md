# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 0f46 (T-230): tender demo's claim checker fixed so it stops flagging good answers so often (it had been cutting each source passage at 1,000 characters and matching quotes too literally). Offline estimate: false alarms on genuine claims down from 44% to about 23-38%, while it still catches 40 of 40 planted false claims. Reviewed (one round of changes, then PASS) and merged, 1592 tests green, no spend. Trade-off: the drafter now sees 6 longer sources instead of 8 shorter ones; the next prompt-tuning step compares both. Demo recordings need a re-record after the next freeze (~$0.48, inside the approved budget).

- (run f4be) Tender drafting: new drafting prompt v2 tested on demo data only ($0.35): unsupported sentences dropped from 27% to 0%, the 'needs your input' marker used on 9 of 10 trap questions (was 6), false checker flags 39% -> 4%. Scorer fix (counts [E-1,E-2] citations) in review. Next: review, freeze, one scored re-run (~$0.7 inside the approved cap).
