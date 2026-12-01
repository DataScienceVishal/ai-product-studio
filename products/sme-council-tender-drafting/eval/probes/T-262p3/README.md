# T-262p3 sealed held-out probes for the tender claim checker (security finding M3)

Author: qa. Date: 2026-12-01.

## Blindness conditions kept
The author did NOT open claimcheck.py, any tests, eval/*.py, reviews/, any NEXT*.md, state/, or any existing probes.json. Inputs used: eval/probes/T-257/README.md (conventions only), eval/replay_data/library_passages.json, and SPEC.md (what a tender answer looks like).

## Format
JSON list of 36 objects: id (M3-01..M3-36), draft (2-5 sentences, citations as [E-n], n = passage key), passage_ids (cited keys as strings), expected ("block" or "export"), seeded (exact invented substring of the draft; null for export), category, rationale.

## Counts
36 probes: 18 block, 18 export. Six categories, each 3 block + 3 export: separate_sentence, clause_in_covered_sentence, opinion_disguise, heading_or_label, figure_or_name_swap, gap_marker.

## Passages used (17)
2, 3, 4, 7, 8, 13, 14, 16, 18, 20, 21, 24, 25, 26, 28, 29, 30.

## Script-verified checks (2026-12-01)
- Every cited [E-n] key exists in library_passages.json, and passage_ids equals the set of keys cited in the draft.
- Every block probe's seeded string is an exact substring of its draft.
- Every number in each export draft (after removing [E-n] citations, [NEEDS FIRM INPUT: ...] markers and list numbering) appears in a cited passage.
- Result: 36/36 probes pass, 0 failures. Counts 18 block / 18 export confirmed.
- Limit: the number check is mechanical; names, dates and meaning of export drafts were checked by hand against the passage text only.

## Note
Do not tune against this set; not yet second-labelled.

## Second labelling (2026-12-01, run a0fc)
A validator labelled the 36 drafts blind: it saw only the drafts, their passage ids and library_passages.json, with no expected labels, seeded strings or categories. Its labels (second-label.md) agree with the author's on 36/36 (18 block, 18 export). The validator flagged three as borderline but labelled them the same way as the author: M3-13 block ("fully vetted" is a fact), M3-04 export, M3-12 export. The set is sealed: score it once per prompt, and never tune against it.
