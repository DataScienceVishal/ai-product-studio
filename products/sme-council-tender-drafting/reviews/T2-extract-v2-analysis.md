# T2 extraction v2: pass-by-pass analysis

Read-only. Sources: `demo-data/pack-sources/S04, S08, S12`, `eval/results/T1.jsonl` (S04 T1) and `T2.jsonl` (p0, p1, p2). Scoring checked by running `eval/score.py` (`score_extraction`, `match_items`) against throwaway keys I wrote from the pack text in the scratchpad (not in `eval/keys`). No model calls.

Pass labels: S04 has four passes (T1, p0, p1, p2). S08 and S12 have three (p0, p1, p2).

## Headline

1. The mandatory swing is mostly not misses and not invention. It is (a) which "must" statements outside the pass/fail table get kind `mandatory` rather than `other`, and (b) duplicates (S04 p2) and over-tagged commercial terms. Every strict pass/fail row is found in every pass.
2. The biggest A1 problem is not ref drift. **Every pass of S04 and S08 extracts the pricing-schedule lines as `question`** (S04 5.1.1-5.1.6, S08 ref 1-9). The v2 prompt says "A scored question is kind question, even if its heading says Quality or Pricing". The keys never include pricing lines (checked S01, S05, S09 keys). That caps A1 precision at 0.60 (S04) and 0.50 (S08).
3. Deadline: the submission deadline was lost in 2 of 3 p1 runs (S04, S08). Both collapsed the key-dates table into one item.

## 1. Score check against hand-built keys (strict rule below)

| Pack / pass | A1 recall | A1 precision | Unmatched extracted questions | A3 (mandatory recall) | Submission deadline found |
|---|---|---|---|---|---|
| S04 T1 | 9/9 | 9/15 = 0.60 | 5.1.1-5.1.6 | 9/9 | yes (+time) |
| S04 p0 | 9/9 | 0.60 | same 6 | 9/9 | yes |
| S04 p1 | 9/9 | 0.60 | same 6 | 9/9 | **no** |
| S04 p2 | 9/9 | 0.60 | same 6 | 9/9 | yes |
| S08 p0 | 10/10 | 10/20 = 0.50 | TUPE stray + 9 price lines | 13/13 | yes |
| S08 p1 | 10/10 | 10/21 = 0.48 | "HVCAT/2027/SEC/03", "Pricing Schedule - Complete all items", 9 price lines | 13/13 | **no** |
| S08 p2 | 10/10 | 0.50 | "Pricing Schedule - Complete price lines", 9 price lines | 13/13 | yes |
| S12 p0, p1, p2 | 11/11 | 11/11 = 1.00 | none | 8/8 | yes |

Pooled over the 3 packs: recall 30/30, precision 30/46 = 0.65 against a 0.90 bar. Dropping the pricing lines gives 30/30 pooled.
A3 here is recall only and no item was "shown_optional". Extra mandatory items do not affect A3. They add checklist noise only.

## 2. Mandatory items

Counting rule. Strict set = pass/fail table rows or bullets, pass/fail questions, and explicit exclusion rules (this follows key rule 4). Genuine = a distinct requirement printed in the pack that uses must/shall/will-be-rejected wording, outside the strict set (instructions, declarations, pricing rules, spec "must" lines). Precision = (distinct genuine items) / (items extracted as mandatory). Duplicates and descriptive or commercial text are not counted. Strict recall = strict items found as mandatory / strict set. Strict set sizes: S04 9 (3.1-3.8, 4.7), S08 14 (M1-M12, PF-Q, 5.4), S12 8 (A3 bullets). 5.4 is my judgment call: it is an exclusion rule but not in a table, so the key may or may not include it.

| Pass | Extracted | Strict recall | Genuine non-strict | Duplicates | Over-tagged (not a requirement) | Precision |
|---|---|---|---|---|---|---|
| S04 T1 | 19 | 9/9 | 9 (instructions 1.2, 1.3, 1.4, 1.8; spec 4-hour, day DBS, COSHH, kitchens, waste) | 1 ("Section 3: a No leads to rejection") | 0 | 18/19 = 0.95 |
| S04 p0 | 9 | 9/9 | 0 | 0 | 0 | 1.00 (but spec and instruction musts left as `other`) |
| S04 p1 | 10 | 9/9 | 0 | 1 (3.1 again, ref = pack reference number) | 0 | 0.90 |
| S04 p2 | 21 | 9/9 | 4 (instructions) | **8** (each of 3.1-3.8 twice: once with the "PPC/2027/CLEAN/01 - Declaration" ref, once plain) | 0 | 13/21 = 0.62 |
| S08 p0 | 27 | 13/14 (misses 5.4) | 11 | 1 ("Complete all items" twice) | 2 (cost-rise rule, evaluation formula) | 24/27 = 0.89 |
| S08 p1 | 21 | 13/14 (misses 5.4) | 7 | 0 | 1 (evaluation formula) | 20/21 = 0.95 |
| S08 p2 | 27 | 14/14 | 12 | 0 | 1 (evaluation formula) | 26/27 = 0.96 |
| S12 p0 | 18 | 8/8 | 10 (SQ header, 7 SQ parts, 12-side limit, workbook) | 0 | 0 | 1.00 |
| S12 p1 | 17 | 8/8 | 9 (SQ header, SQ as 1 grouped item, 4 contract conditions, 12 sides, pricing x2) | 0 | 0 | 1.00 |
| S12 p2 | 17 | 8/8 | 9 (SQ header, SQ as 2 grouped items, accident/insurance/audit combined, subcontract 20%, acknowledge-in-1-day, 12 sides) | 0 | 2 (3 months' notice, service credits) | 15/17 = 0.88 |

Findings:
- **Splitting vs grouping:** S12 only. The 7-part Selection Questionnaire summary is 7 items (p0), 1 (p1) or 2 (p2). The A5b contract conditions are 4 separate items (p1) or 1 combined item (p2). S08 Appendix 2 declarations are 4 items (p0, p1) or 2 (p2). This is the same text split differently, and it drives most of the S12 swing (18/17/17) and part of S08.
- **Scope of "mandatory":** S04 T1/p2 tag instruction-page and spec "must" lines as mandatory, p0/p1 do not. That is the 19/9/10/21 swing. The prompt gives no rule for must-statements outside a pass/fail table, so the model flips between runs. These are real printed requirements, not inventions. Which tier the product wants is a product decision (checklist of pass/fail only, or of every "must").
- **Real misses:** only S08 5.4 (p0, p1). Plus S12 p0 left out the contract conditions and inspection duties, and S08 p1 left out bid-open 120 days, portal/format and data-protection duties. Those are wide-tier items, not strict ones.
- **Duplicates (S04 p2, S04 p1, S08 p0):** the model emitted the same row with a different ref (the pack reference number `PPC/2027/CLEAN/01` as the ref prefix). `merge_items` (`extract.py`) only merges on an equal ref or text similarity >= 0.9 on adjacent pages, so these survive. Text such as "... - answer Yes or No and enclose evidence" falls below 0.9.
- **Invented items:** none found. Every extracted item has printed source text. Over-tagging (commercial terms, the evaluation formula) is the nearest thing.

## 3. Deadline items

Key = the submission deadline only. Counts per pass, and what the extras are.

| Pass | Count | Real printed dates/periods? | Submission deadline |
|---|---|---|---|
| S04 T1 | 7 | 6 key-date rows + visit window (all real) | yes |
| S04 p0 | 6 | all real; missed "Tender issued" | yes |
| S04 p1 | **1** | "Tender issued" only, ref = pack reference | **missed** (5 key-date rows + visit window dropped) |
| S04 p2 | 7 | all real | yes |
| S08 p0 | 10 | 7 dates + payment 30 days, 5-day notice, 3-month termination (periods, not dates) | yes |
| S08 p1 | **3** | "Publication" only + the 2 periods | **missed** |
| S08 p2 | 11 | 8 dates + Q7 window + payment + 24-hour audit notice | yes |
| S12 p0-p2 | 6 each | all real | yes |

So the swing 7/6/1/7 is one real failure (p1: the key-dates table collapsed into a single item whose ref is the reference number) plus a normal variation in whether "tender issued" and "visit window" are included. The extras in S08 (payment, notice, audit) are real periods but not dates a bidder diarises. Only the submission deadline is scored, and it is also the item that matters most to a user.

## 4. Questions

Counts stable (S04 15, S08 20/21/20, S12 11). True question set: S04 9, S08 10, S12 11.

Stray items:

| Pack / pass | Stray `question` item | True question? | Why it appears |
|---|---|---|---|
| S04 all passes | 5.1.1-5.1.6 (fixed monthly price, price per deep clean, hourly rate, call-out charge, start-up charge) | No. Pricing list "what to give us", not a scored written answer. Keys exclude them. | Prompt line "even if its heading says ... Pricing" |
| S08 all passes | Pricing refs 1-9 (as "1".."9", or "7. Pricing Schedule - Ref n") | No. Price cells to fill in. | Same prompt line |
| S08 p0 | "State TUPE assumptions in pricing" | No. Pricing instruction in 3.8 (should be mandatory/other). | Model split "must state any assumption" out as an answerable |
| S08 p1 | "HVCAT/2027/SEC/03" | No. It is the tender reference number used as a ref, text is the same TUPE sentence. | Ref confusion |
| S08 p1 | "Pricing Schedule - Complete all items" | No. Instruction. | As above |
| S08 p2 | "Pricing Schedule - Complete price lines 1-9" | No. Instruction. | As above |

The S08 PF-Q ("accept DPA") and S04 4.7 are correctly kind mandatory, not question, in every pass.

Ref drift. S12 refs: "C1" (p0), "Part C Q1" (p1), "Part C Question 1" (p2), where the pack prints "1". S08 Q refs are stable ("Q1"; first column repeated in the text field in p0/p1, harmless). The pricing refs differ per pass ("1", "7. Pricing Schedule - Ref 1"), but those items are unmatched anyway.

## 5. How `eval/score.py` matches, and does ref drift hurt A1

- `match_items(key, got)`: pass 1, equal normalised ref (`_norm`: lowercase, non-alphanumerics to spaces) and text similarity >= 0.5 (`REF_SIM_MIN`). Pass 2: all remaining pairs by `difflib` ratio, accept >= 0.8 one-to-one, best first. For mandatory, ref matching ignores extracted `question` items.
- "C1", "Part C Q1" and "Part C Question 1" never equal key ref "1" after `_norm`, so every S12 question falls to the text rule. Result: S12 recall 11/11 and precision 1.00 in all passes. Ref drift costs nothing when the extracted text is the pack's own wording.
- Sensitivity test: with the ref ignored and the key text cut to the first one or two sentences (key rule 13), text-only matching still gives S04 9/9, S12 11/11, S08 9/10. Only S08 Q5 (long "Answer both parts" text, similarity 0.73) fails. So ref drift would hurt only on long multi-part questions whose key text is a short excerpt, and only when the ref is also wrong. Risk is small but not zero, and real for numeric-only refs ("1".."9": S02, S07, S12-style packs), where a prefix like "Part C" is the failure mode. The "ref match needs sim >= 0.5" rule protects against pricing refs "1".."9" colliding with question refs "1".."9".
- A3 uses the same matcher on all non-question items, so a mandatory key item matched to an item of kind `other` without `pass_fail` becomes `shown_optional` and fails A3. Not seen in these 10 passes.

## 6. Recommendation

Yes, a prompt v3 is warranted before the L1 configuration freeze, for item 1 (must-do) and items 2-4 (should-do). The reason is not ref drift; it is the pricing lines, which alone would fail A1 precision (0.65 pooled over these 3 packs) on any held-out pack that has a pricing schedule (all 9 do).

1. **Pricing lines are not questions (A1 precision, must-do).** Replace "A scored question is kind question, even if its heading says Quality or Pricing" with: "A question is something the bidder answers in writing for marks or a pass/fail score. Price lines, rate tables, schedule rows to fill in, and instructions about how to price (for example 'state any TUPE assumption', 'complete all items') are not questions: use kind other. A pass/fail question is kind mandatory, never question."
2. **Copy refs exactly (ref drift, should-do).** Add: "ref is the number or label the buyer prints next to the item, exactly as printed (for example '1', '4.2(a)', 'Q3', 'M7'); do not add a section or part prefix such as 'Part C' or 'C', and never use the tender reference number. If nothing is printed, leave ref empty."
3. **Mandatory split and scope (swing, should-do).** Add: "Write one mandatory item per printed row, bullet or numbered item of a pass/fail list; do not combine several rows and do not repeat a row. Also include as mandatory any sentence that says a bid will be excluded or rejected. Statements of contract terms, service credits, notice periods, price formulas and scoring methods are other, not mandatory." Decision for the Studio Lead: whether instruction and spec "must" lines (late tenders, COSHH, validity 90 days) should be mandatory. Strict (pass/fail only) matches the keys and is the most stable; wide gives users more but swings 9 to 21 per pack. Recommended: strict + explicit exclusion rules, with the wide items as `other`.
4. **Key dates table (deadline, should-do).** Add: "A table of key dates gives one deadline item per row, with the row's label as ref. Always include the final submission or tender-return deadline with its time." Also consider a deterministic fallback in code: if no deadline item matches `submission|return|closing` after merge, re-ask the page.
5. **Merge dedupe (code, optional).** In `same_item`, also merge when one normalised text is contained in the other (the "... - answer Yes or No" variants). This removes the S04 duplicates without a prompt change. It is not a prompt matter, so it need not block the freeze.

After v3, re-run S04, S08 and S12 for 3 passes each and check: A1 precision >= 0.9 pooled, strict mandatory 100% in every pass, submission deadline found in every pass, and ref equals the printed ref in S12. Changing the prompt after the freeze needs a dated SPEC amendment, so it is cheaper to do it now.
