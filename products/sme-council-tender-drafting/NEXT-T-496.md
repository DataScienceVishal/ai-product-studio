# NEXT: T-496 (branch p/sme-council-tender-drafting/T-496, head after f5eef352)

State: builder round 1 (C-1/C-2/S-1 fixes) pushed 60b664cd, full suite 15,991 passed 0 failed.
Reviewer re-check 1 (reviews/T-496-review.md): CHANGES, one issue only.

R1-1 (must fix before merge): the C-1 `_scale_at` refusal `re.match(r"\s*&|\.\s*[A-Z]", ...)` applies to
every spaced scale word, so honest identical text '£5 million. Employers' liability cover is £10 million.'
blocks (main exports). Restrict the refusal to single-letter scales (ideally capital M/K only), never
million/thousand/bn/billion/mn/mln/mio. Add must-export rows: '£5 million. The...', '£5 bn. The...',
'£5 thousand. Staff...', '£5 million & rising' (identical claim/evidence), keep the C-1 must-block rows.

Then: t496/t495/t493/t492/t490c files, full backend suite on the exact tree, reviewer re-check 2,
merge to main on PASS (fast-forward), board T-496 done, follow-ups (review lows: '£\n5 bln',
'£5 / bln', '£5%' evidence, direction words) into a new task.
