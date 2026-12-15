# NEXT for T-490 (slice 1 on p/sme-council-tender-drafting/T-490, head e86b336d)

Built: B-488-5 (plain export/sign-off 409 message, new `codes` field), B-488-6 (never-checked wording), e2e U7-U10 (tender_limits 151/150, tender_signed_lockout two-tab + lockout). See reviews/T-490-build.md.

Not yet done before merge:
1. Full backend pytest suite on this exact tree (was cut off by time; 505 related tests pass).
2. Full e2e run after the tender_limits race fix (e0ad0304); tender_limits alone passes.
3. Reviewer gate (reviews/T-490-review.md). Check that no client reads the old `message` prefixes.
Left for a later slice: B-488-3 and B-488-4 (claim checker spellings).
