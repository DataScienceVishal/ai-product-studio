# NEXT: T-317 (run 6985 hand-off, 2026-12-03)

Branch p/sme-council-tender-drafting/T-317 is NOT mergeable. Reviewer CHANGES (reviews/T-317-review.md, 11 invented flips on reviews/T-317-attack.py) and security CHANGES (reviews/T-317-security.md, reviews/T-317-security-probe.py).
Builder suite at dc1afe61: 8889 passed / 0 failed, but no existing test covers the leaks below.

## Decision for the next attempt (run 6985, recommended path)
Split the three fixes; land each only with its own gate PASS. Add every reviewer/security leak row as a must-block test first.
1. S315-04 (column exemption, `_full_count_completion`): lowest risk. Keep, but refuse the exemption when the claim has a negation (not/never/no/yet to/failed) near the verb, when it carries a figure from another column of the same row ("in 2 years"), and when claim nouns beside the figure only match the row by chance (security F4: "security licence" vs conflict management row; require the row's label cell words to appear in the claim). Land this first.
2. S315-01 (day blanking): redesign. Blank a day only when (a) the full date is in the quote or the quoted table's own header, never from metadata lines (`Date:`, `Version:`, document header), and (b) every non-year claim figure sits in a quote row whose year/FY equals the claim date's year. Better: fix the pre-existing F1 (figure tied to its own FY row) first, then the blanking is safe on top.
3. S315-08 (newline as ellipsis): narrow to lines that are consecutive-with-gap in ONE passage, not table rows, starting on a token boundary (no "1 days" inside "11 days"); fragments must not skip a negation. Export/UI should render the joined quote with a visible "…" (export.py:212). If this cannot be made tight, prefer the prompt-side fix (ask the model to use "..." between non-adjacent pieces) and leave the rule strict.

Reuse: eval/replay_t317.py for the T-315 replay, the venv recipe in T-318-build.md.
