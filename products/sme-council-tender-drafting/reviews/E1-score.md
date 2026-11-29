# E1 score: A1-A3 extraction, 9 held-out packs (live run, gpt-5-mini)

Scored exactly as pre-registered in EVAL.md (frozen matching rules, `eval/score.py` unmodified). Packs are studio-written synthetic packs (Q-20 B amendment), which is weaker evidence than real buyers' documents.

Frozen files: all 34 entries in `eval/keys/FROZEN.sha256` (keys, 9 packs .docx and .md) verified, 0 mismatches (checked by `sha256sum -c` and again in the driver).

## Verdict

| Bar | Value | Bar | Result |
|---|---|---|---|
| A1 recall | 0.991 (110/111) | 0.90 | PASS |
| A1 precision | 0.982 (110/112) | 0.90 | PASS |
| A2 stated fields | 0.920 (196/213) | 0.90 | PASS (thin margin: 4 more wrong fields would fail it) |
| A3 mandatory | 0.990 (98/99), shown optional 0 | 0.85, no shown-optional | PASS |
| Deadline (report only) | 9/9 date found, 9/9 time match | none | n/a |

## Per pack (questions)

| Pack | key | extracted | matched | recall | precision |
|---|---|---|---|---|---|
| S01 | 18 | 18 | 18 | 1.00 | 1.00 |
| S02 | 9 | 10 | 9 | 1.00 | 0.90 |
| S03 | 9 | 9 | 9 | 1.00 | 1.00 |
| S05 | 16 | 16 | 16 | 1.00 | 1.00 |
| S06 | 8 | 8 | 8 | 1.00 | 1.00 |
| S07 | 10 | 10 | 9 | 0.90 | 0.90 |
| S09 | 20 | 20 | 20 | 1.00 | 1.00 |
| S10 | 8 | 8 | 8 | 1.00 | 1.00 |
| S11 | 13 | 13 | 13 | 1.00 | 1.00 |

## Pooling choice

Each E1 row is one pack, pass 0 (`:p0` is the pass index, not a chunk). `eval.run._extract` already loops over all chunks and accumulates `found += merge_items(new, found)` (the T-225 fix), so a row's `items` are the full chunk-merged list as the app would produce. The driver therefore scores each row as is (rows for the same pack would be concatenated; here there is one each). No doubt about this choice; it is the same list the app stores.

## Miss patterns

1. A2, shared word limit not propagated (13 of 17 wrong fields). The key has a per-question word limit (likely stated once in a header, not checked against the pack text); the extractor returned null on each question. S02 Q2,3,5,6,7,9 (key 500), S05 Q7-Q10 (350) and Q12 (400), S10 Q2,3,5 (350). The user would see no limit pre-filled and must type it.
2. A2, weight vs marks confusion: S09 2.4(a) and 2.4(b) key weight_pct 2 and 1, extracted 3 and 3 (the parent 2.4 weight copied to both sub-parts). Marks (2, 1) were right.
3. A2, invented limit: S11 Q13 key page_limit null, extracted 1 (flagged `invented`; this is the only invented limit scored).
4. A1, one miss and one extra in S07: key Q10 (ref "10", text starting "The College is committed to the progression of its students. Describe the social value...") was extracted under ref "Question 10: Social value and sustainability (6%)" with the preamble sentence dropped and a sentence about environmental impact and monitoring appended; similarity 0.68, below 0.8, and the ref differs. It is one real question that scored as both a miss and an extra, so true extraction was fine here and the matching rule is what cost it.
5. A1, one extra in S02: the model emitted the instruction "Please state in your response how you will manage TUPE..." as a question (ref empty, no limit). Genuine over-extraction.
6. A3, one miss: S06 PF11 (SIA enforcement action in past three years) not found among mandatory items (not shown optional, simply absent or too reworded to match).

Not scored, informational (`invented_unscored`, 11 rows): S02 every question has marks 5 where the key has marks null (9 rows), S09 2.4(a)/(b) marks 2 and 1 against null keys. These do not affect A2.

## Doubts and caveats

- A2 margin is small (0.920 vs 0.90). Almost all failures are one root cause (shared limit stated once), so it is a single fixable behaviour, but on a different pack set it could fail.
- The S07 Q10 case shows the A1 matching rule penalises a legitimate extraction with reworded text; reported as scored, not adjusted.
- Precision and recall near 1.0 on 9 synthetic packs; real buyer documents are messier.
- No budget stop or missing pack: all 9 rows are present.

## Reproduce

    cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e1

Outputs `eval/results/E1.score.json`. Driver: `eval/score_e1.py` (read-only on inputs).
