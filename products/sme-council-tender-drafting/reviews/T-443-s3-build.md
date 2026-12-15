# T-443 slice 3: reuse earlier source notes (build note)

Changed (frontend only): `app/frontend/src/pages/tender.tsx` adds `reusableNotes()` and, in the attest form, up to 3 "Use: <note>" buttons (distinct, newest first, only notes passing `attestNoteProblem`; label truncated visually, full note in title and aria-label). A click only fills the note field. The signer still clicks "Attest this sentence" as before. No buttons when the pack has no attestations. No backend, gate or API change. No preset reasons: only notes a signer in this pack already wrote (any signer of the pack).

Tests: new `tender.t443s3.test.tsx` (5 tests). Full vitest 554 passed (18 files), tsc clean, build OK.

Estimated saving vs T-385 step 8 (~9 min central): a repeat note drops from roughly 30-40 s of typing to about 3 s (one click). If about half of the flagged sentences share a source, that is roughly 1.5-2.5 min saved per pack. Estimate, not measured.
