# T2 extraction v3: pass-by-pass analysis

Read-only, no model calls. Sources: `demo-data/pack-sources/S04, S08, S12`; v3 rows `eval/results/T1.jsonl` (S04 T1) and `T2.jsonl` (S04, S08, S12, p0-p2). Method as in `T2-extract-v2-analysis.md`: `eval/score.py` `score_extraction` and `match_items`, run against throwaway keys rebuilt from the pack text (script and dumps in `/tmp/claude-0/qa-keys/`, not in `eval/keys`). Strict rule: mandatory = printed pass/fail rows plus explicit exclusion sentences; pricing lines are not questions. Key sets: S04 9 questions, 9 mandatory (3.1-3.8, 4.7); S08 10 questions, 14 mandatory (M1-M12, PF-Q, 5.4); S12 11 questions, 8 mandatory (A3 bullets). `app.tender.draft` was stubbed in the scorer run because `sqlalchemy` is not installed here; the stub only affects the A4 helpers, not A1 to A3 or the deadline check.

## 1. Score check (strict keys)

| Pack / pass | A1 recall | A1 precision | Unmatched extracted questions | A3 strict mandatory | Submission deadline + time | Mandatory items extracted |
|---|---|---|---|---|---|---|
| S04 T1 | 9/9 | 9/9 = 1.00 | none | 9/9 | yes, yes | 11 |
| S04 p0 | 9/9 | 1.00 | none | 9/9 | yes, yes | 10 |
| S04 p1 | 9/9 | 1.00 | none | 9/9 | yes, yes | 9 |
| S04 p2 | 9/9 | 1.00 | none | 9/9 | yes, yes | 9 |
| S08 p0 | 10/10 | 10/10 = 1.00 | none | 14/14 | yes, yes | 17 |
| S08 p1 | 10/10 | 1.00 | none | 14/14 | yes, yes | 22 |
| S08 p2 | 10/10 | 1.00 | none | 14/14 | yes, yes | 18 |
| S12 p0 | 11/11 | 11/11 = 1.00 | none | 8/8 | yes, yes | 9 |
| S12 p1 | 11/11 | 1.00 | none | 8/8 | yes, yes | 16 |
| S12 p2 | 11/11 | 1.00 | none | 8/8 | yes, yes | 16 |

Pooled over all 10 passes: A1 recall 99/99 = 1.00, precision 99/99 = 1.00 (v2: 0.65). A3 strict 1.00 pooled, `shown_optional` empty in every pass. v2 failures are fixed: pricing lines are all kind `other` (S04 5.1.1-5.1.6, S08 ref 1-9), and the deadline survives p1 (S04 p1 now has all six key-date rows, S08 p1 all eight). S08 5.4 ("below 50 on Q1, Q2 or Q3 will be excluded") is now found in all three passes (v2 missed it in p0 and p1). A3 holds without 5.4 as well.

S12 question refs are exactly the printed `1` to `11` in all three passes (v2: C1, Part C Q1, Part C Question 1). S04 and S08 refs (`4.2(a)`, `Q5`, `M7`, `PF-Q`) are as printed. No tender reference number is used as a ref anywhere.

## 2. What the extra mandatory items are (S04 9-11, S08 17/22/18, S12 9/16/16)

| Pack / pass | Strict | Extra | What the extras are |
|---|---|---|---|
| S04 T1 | 9 | 2 | "A No to any item will lead to the bid being rejected" (an exclusion sentence, in rule) and "Late tenders cannot be accepted" (instruction) |
| S04 p0 | 9 | 1 | "Late tenders cannot be accepted" |
| S04 p1, p2 | 9 | 0 | none (p2 has "Late tenders" as `other`) |
| S08 p0 | 14 | 3 | Appendix 2 declarations as 1 item ("signed form of tender, non-collusion, conflict of interest"), "Bidders must confirm acceptance of the contract conditions", and the table preamble "The Trust will exclude any bidder who answers no..." (a restatement of M1-M12) |
| S08 p1 | 14 | 8 | Appendix 2 split into 3 plus "confirm acceptance" (4); Appendix 3 "each activation must be closed with a cause code"; Appendix 4 opening duties, closing duties, panel photograph record (3). The Appendix 3 and 4 items are specification "must" lines, which the v3 prompt says are `other`: a prompt breach, p1 only |
| S08 p2 | 14 | 4 | Appendix 2 split into 3 plus "confirm acceptance" |
| S12 p0 | 8 | 1 | "Bidders must complete the Selection Questionnaire (PPN 03/24 form, Part B)" from the A3 lead-in sentence |
| S12 p1, p2 | 8 | 8 | The A3 lead-in (1) plus the seven numbered Selection Questionnaire rows of A5a (7). The pack says that questionnaire "is pass or fail", so these are genuine pass/fail rows. p0 left them out |

Classification of the extras:
- No duplicates in any pass (v2 had 8 in S04 p2). The contained-text merge fix works.
- No invented items. Every extra has printed source text.
- Over-splitting is limited to the S08 Appendix 2 declarations (1 item in p0, 3 in p1 and p2) and is harmless.
- Contract terms (payment, notice, service credits) and price formulas are now `other` everywhere. v2 over-tagged them.
- The remaining swing is a scope decision the prompt does not settle. It covers whether the A5a Selection Questionnaire list, Appendix 2 declarations and instruction musts are pass/fail rows (S12 9 vs 16, S08 17 vs 18) and, in S08 p1 only, whether spec appendices count (22).

Does it hurt a scored metric? No. A3 is recall over key items only (`m_found / m_key`), and extra mandatory items never enter it. `score.py` has no mandatory-precision measure and `BARS` has none either. The only effect is checklist noise for the user (S08 p1 shows 22 rows against 14 strict). A1 is unaffected because mandatory items are never `question`. Pass/fail questions (S04 4.7, S08 PF-Q) are kind `mandatory` in every pass, as the prompt requires.

## 3. A3 similarity on merged rows (S04 3.4 / 3.6 and all strict items)

Merged rows keep the longer wording. I measured the similarity of every matched strict item against its key text:
- Key text = the requirement column only: minimum 0.96 on S04 (T1: 1.00, p0 and p1: 0.96, p2: 1.00), 0.85 on S08 (M7 wording), 1.00 on S12.
- Key text = requirement plus the evidence column ("Accounts or accountant's letter", "Declaration"), the worst case: S04 minimum 0.69, S08 0.80, S12 1.00.
- S04 and S08 matches are by equal ref, which needs only >= 0.5. 0.69 is above that, and S12 matches on text at >= 0.8 (1.00 here). 3.4 and 3.6 are therefore safe by a wide margin.

## 4. Other things seen

- **S08 p1 `other` placeholders.** Items such as "Appendix 1: site summary (informational)", "Contract condition: payment terms, termination notice, service credits" and "Instruction about pricing evaluation (...)" are the model's own summaries, not printed text. They are kind `other`, so no metric is affected, but `quote_verified` is the only guard, and the cleanup should drop `other` items whose text is not found on the page.
- **Latent item-drop risk in `same_item` (not hit in these 10 passes).** The equal-ref rule has no kind check. S12 p1 and p2 give the A5a rows refs `1` to `7`, the same refs as questions 1 to 7. They sit on pages two apart, so they were not merged. In a pack where a numbered pass/fail list and the question table are on the same or adjacent pages, `merge_items` would hit `break` without keeping the later item, and a real question would be silently dropped. This would hit A1 recall. It is a code issue and does not block this verdict.
- Pricing lines are now `other` but still appear as individual items in S04 T1 and S08 p2 (9 rows), which is harmless to the scores.

## 5. Verdict against the section 6 bar

| Bar | Result |
|---|---|
| A1 precision >= 0.90 pooled | 99/99 = 1.00 (recall also 99/99 = 1.00) |
| Strict mandatory recall 100% in every pass | 10/10 passes at 100% (S04 9/9, S08 14/14, S12 8/8) |
| Final submission deadline with time found in every pass | 10/10 (date and time both match) |
| S12 refs equal printed refs | yes, `1` to `11` in all 3 passes |

VERDICT: PASS

Scope of the evidence: 3 packs and 10 passes, scored with throwaway keys I wrote and not with the official `eval/keys`. The first run against the real keys must repeat the check. The result carries over to the other six packs only to the extent that they share these layouts.

Optional follow-ups, none blocking the freeze:
1. Prompt (one line, mandatory scope): "A numbered list described as pass or fail is one mandatory item per row; declarations on a form are one mandatory item per document." This would settle the S12 9 vs 16 swing and the S08 Appendix 2 split.
2. Code (`same_item`): require `it["kind"] == k["kind"]` for the equal-ref rule. This removes the silent drop of a question that shares a number with a mandatory row.
3. Code (cleanup): drop `other` items that fail `quote_ok`, which removes the S08 p1 placeholders.
