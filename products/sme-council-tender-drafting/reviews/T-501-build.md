# T-501 build: location nouns in honest leads (F-A, F-B)

- F-B: `sites site estate office offices premises schools buildings` added to `SCAFFOLD_WORDS` (no OPINION_NEVER/credential word; import-time guard passes). The same set (`_LOCATION_NOUNS`) is also accepted inside a leading proper-noun lead in `_uncovered_clause`, because the allowlist alone did not help: "DWP", "NHS" are not allowlist words, so "At DWP sites," still blocked. `depot`/`depots` left out: T-494 pins them as fleet words.
- Honest now exporting: "At DWP sites,", "In the NHS and HMRC estate,", "Across NHS and DWP sites," (evidence must name the bodies).
- F-A: comment added by `_CAP_RUN_CLAIMISH`. "At ISO-certified sites," and "At the DBS office," still block by the acronym rule; not asserted in tests.
- Leak tests (`tests/test_tender_claimcheck_t501.py`): "we run 40 sites", "we have 12 depots", "we own our premises", "across our 30 schools", etc. as lead and tail all block.
- Targeted run (t501, t500, t494*, t292b): 0 failed. Full suite not run.
