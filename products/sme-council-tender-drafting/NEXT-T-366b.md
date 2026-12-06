# T-366b: what is done and what remains

Done (branch p/sme-council-tender-drafting/T-366b):
1. Low: 'by a factor of 4.0' keeps the strict 2% band; the 6% band needs an integer written without a decimal point (Decimal exponent >= 0). Test in tests/test_tender_claimcheck_t366.py.
2. Subject-to-row binding in app/backend/app/tender/trendclaims.py, structural (head-noun grammar, no phrase lists):
   - claim subject = head noun(s) of the words before the multiplier phrase: last content word of the first and last segment, segments cut at commas, prepositions, conjunctions; brackets stripped. Covers no-comma adjuncts and bracketed words.
   - non-verb multipliers ('twice as many', 'N times') use the text before the phrase, else the noun phrase after it (not the whole sentence).
   - row label compared on its head part (before the first preposition or bracket): 'Budget £k for staff' is a budget row.
   - empty subject ('Totals doubled') stands only on a lone row whose own label is generic ('Total'); otherwise fails closed.
   - tests/test_tender_claimcheck_t366b.py: 13 invented cases x raw/flat, each must-block with an honest twin.

Behaviour change to review: 'Staff costs doubled' no longer matches a row labelled just 'Staff' (head 'cost' not in the label); 'Staff in the depots doubled' matches on first or last head only. Fail closed.
Flat (whitespace-collapsed) multi-row tables are still not read (as on main), so honest multi-row twins are skipped in flat form.

Tests: -k "trend or claimcheck or t357 or t350 or t366" ran to 100% with no F or E (the pytest summary line was cut off by the timeout wrapper, so no exact count); t350+t357+t366+t366b alone: 360 dots, 9 flat-multirow skips, 0 failures. Re-run for exact counts.

Next: reviewer gate with fresh probes, T-351 harness main vs branch, full suite on the exact tree, then merge.
