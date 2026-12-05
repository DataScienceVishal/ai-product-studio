# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 37e0 (14:19-15:13Z): T-351 tender checker. Cited tables used to be flattened to one line, so the new trend parser could only use one-row tables. They now keep their line breaks for that parser only. The model's input is unchanged. The first review found a trick with rare Unicode line breaks that let a made-up claim through; that is fixed (such text now falls back to today's flat form). 10,681 tests pass, 0 fail; across 2,475 old attack cases and the sealed test set nothing changed for the worse. In fresh tests, 4 honest claims based on multi-row tables now pass that were blocked before. Waiting on a quick reviewer re-check before merge.
