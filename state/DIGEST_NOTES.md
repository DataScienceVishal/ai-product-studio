# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.

- run 90be (T-262 part 2): merged an inactive claim-check prompt v3 that asks the model to list opinion sentences, plus the dated EVAL note covering every checker change since T-246 for the next freeze. A first try that let "opinion" sentences pass was caught by the reviewer (34 of 43 invented facts labelled opinion would have exported) and was removed. Honest opinion sentences still block export: new task T-291. Next: sealed set, freeze and scored rerun inside the $6 cap.
- run ec17 (T-291): honest opinion sentences such as "We care about quality." no longer block tender export. They get a new "opinion, not checked" label that the signer sees on the coverage page. Invented facts dressed as opinions still block: all 43 earlier test sentences, plus star symbols and look-alike letters. It went through one reviewer CHANGES round, then PASS, and the full suite passed (5060 passed). Small follow-ups are in T-292.
