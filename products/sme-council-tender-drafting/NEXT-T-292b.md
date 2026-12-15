# NEXT: T-292 slice 2 (branch p/sme-council-tender-drafting/T-292b)

State (run e4aa, 2026-12-15T06:56Z): built (code 4412d082, full backend suite 15265 pass / 0 fail), reviewer CHANGES (reviews/T-292b-review.md, cef43dad). Not merged.

Done and PASSed by reviewer: S1 second opinion-cap pass counts distinct spans (never looser than pass 1, 18 cap probes); S2 boundary tests fail on main, pass on branch.

To fix before merge (reviews/T-292b-review.md):
1. Medium-High: `_CRED_CLAUSE` (claimcheck.py ~4464) leaks: word forms ('accreditations', 'insurers'), 'DBS-checked' (`checked` is in OPINION_NEVER), 'authorised', 'compliant', 'chartered', 'bonded', 'own vans', look-alike/zero-width 'insured'. Match on `_fold_text(raw)`; complete the word forms or, better, reuse OPINION_NEVER / an allowlist approach. Add every reviewer probe as a must-block test; keep the honest twins exporting.
2. Low: slice-1 nit 4 still open; cross-tenant coverage test duplicates an existing 404 check and its docstring over-claims: make it test something new or trim the docstring.
Then: full backend suite on the exact tree, reviewer re-check, merge.
Left for a later slice (T-292): signer ticks each opinion sentence at sign-off; Word export shows opinions; DISTINCT ON for the draft query (skipped as risky).
