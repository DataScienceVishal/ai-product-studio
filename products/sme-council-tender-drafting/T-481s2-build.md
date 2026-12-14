# T-481 slice 2 build (frontend only)

Branch: p/sme-council-tender-drafting/T-481-s2

Changed (app/frontend/src):
- pages/tender.tsx: `countWords` mirrors backend gate.count_words (drops [E-n] markers using the same regex, counts whitespace tokens holding a letter or digit). New `EditCount` under the draft editor: live "N words of L" in a role="status" element, tied to the textarea by aria-describedby; over the limit it adds "Over the L-word limit by M. You can save, but the pack cannot be exported until this answer is within the limit." Exactly count > limit.
- View mode: `data-testid="over-limit-hint"` "Trim this answer to L words or fewer before export." next to the Over the limit badge.
- StatusError Retry: busy/disabled while in flight, ignores a second click (ref guard), no state update after unmount.
- ui.tsx: Field gets optional `describedBy` for multiline.
- pages/tender.t481s2.test.tsx: 7 new tests (count parity, live update, 150 vs 151, hint on/off, Retry single request and disabled).

Commands (in app/frontend): `npx vitest run` (16 files, 508 tests, all pass), `npx tsc --noEmit` (clean), `npm run build` (ok).
Backend untouched. Note: server counts via Python str.split/isalnum; JS uses \s and \p{L}\p{N}, near-identical but not proven for exotic Unicode whitespace.
