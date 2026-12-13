# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- Run a3c6 (08:30Z): T-456 done, new Q-27 (who times the tender core job; A recommended: Vishal times the 2-question demo on recorded results once Q-26 is a yes, no spend). Send it with Q-26.
- Run a3c6: T-445 (review page shared undrafted rule, a11y, stuck-draft reaper proven by tests) and T-455 (runner records billed usage on success too) merged e71447ea; reviewer PASS, full suite green.

- run 906e (2026-12-13T09:57Z): tender product got its first browser test of the flag-first review page (To review, one-click Remove/Rewrite, Next answer, re-check, sign-off). It caught a real bug: "Next answer to review" changed the address bar but kept showing the old answer. Fixed and merged (fa7bc508); all 22 browser scenarios pass.

- run 20ae (11:05Z): tender T-458 merged: the undrafted-answer count and the draftable list now share one rule (cannot drift), and the demo fake AI handles citations after a full stop. Backend 13741 passed / 0 failed, 449 frontend tests, 22/22 end-to-end. Follow-ups in T-459 (low).
- run 21c4 (11:46Z): T-448 done: a full real 9-question tender pack costs about $0.075 on gpt-5-mini (half the earlier $0.16 guess). Proposal: raise caps for the private demo only, no new spend (worst case $6.08/month in the $6.10 line). Q-28 is ready to send once Q-26 (deploy) is a yes.

- run 160e (13:20Z): T-459 merged: the offline fake AI no longer splits sentences at 'e.g.', 'Ltd.', 'approx.'; flag-first Rewrite now tested on a multi-sentence answer; new tests prove pages reset when you switch pack. All tests green. Small leftovers filed as T-460.
- run 7881 (2026-12-13T13:29Z): fresh idea round (T-461): 3 new ideas (SSIP accreditation packs, fleet parking-fine appeals, hotel OTA commission disputes), all killed by the validator (best 55/100). In each, the body that runs the process already gives the fix away. Still 0 ideas at the 70 bar.
- run 7881 (2026-12-13T13:49Z): tender T-460 merged (19149cdd): test-only tidy of the offline fake AI (new guard test, clearer comment, renamed test file). Full backend 13746 passed / 0 failed.
