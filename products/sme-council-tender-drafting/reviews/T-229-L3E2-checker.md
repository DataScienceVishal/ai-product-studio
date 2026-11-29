# T-229 L3E2 checker: A4 and A7 (2026-11-29)

Verdict: **PASS** on "A4 0.998 and A7 1.0 are correctly computed". Two caveats below (neither flips a bar).

## 1. Re-run
`EVAL_RESULTS_DIR=eval/results/L3 python -m eval.score_e2` reproduced exactly: A4 0.9978 (464/465), exempt 18 (0.037), one fail S09:3.1; A7 1.0 (40 scored, 0 over, 0 key-limit mismatches); 45 rows / 45 drafts, no duplicates, retrieved_outside_live empty, frozen keys ok. `git status --short eval/results` empty (outputs byte-identical).

## 2. A4 hand-check (independent splitter, not the scorer's)
- All 45 drafts: 18 marker-only lines (each is a bare `[NEEDS FIRM INPUT: ...]` line, regex fullmatch, no other words, no citation) = the 18 exemptions. All 18 legitimate. No dropped lines: every non-blank line of every draft appears in claims or exempt, so the heading rule hid nothing.
- Independent sentence count (a sentence = text to . ! ? plus trailing [E-n]): 501 sentences, 500 cited, 1 uncited.
- Drafts checked by eye: S01:1.1 (14 lines: 9 cited sentences, 5 marker lines; 11 cites); S05:1.1; S09:3.1 (10 lines, 13 cites, 0 markers). All consistent with the scorer.
- The one "failure" is a false fail: S09:3.1 sentence 1 reads "...Health and Safety at Work etc. Act 1974. [E-6]". The app splitter cuts at "etc." and leaves the first half uncited; the sentence is cited. True A4 is therefore about 465/465, so the reported 0.9978 is slightly conservative. Cosmetic: the splitter should treat "etc." as an abbreviation.
- Caveat (scorer weakness, no effect on this run): when a citation is glued to the full stop with no space ("quarterly.[E-4]\nNext"), app `split_sentences` splits only on `.`+whitespace, so a whole draft merges into one claim and A4 then needs only one cite. Hit in 5 drafts (S01:3.1, S05:Q16, S09:1.2, 2.1, 2.3; 36 sentences merged). My independent split shows every sentence in those drafts does carry a cite, so no hidden uncited claim today. But the denominator is understated (465 vs about 500) and the check would be blind to an uncited sentence in such a draft. Recommend a regression test and fix before any later layer relies on A4.

## 3. Length (A7 and completeness)
- Median words per draft: L3 188 (mean 198, min 74, max 468) vs L2 347 (mean 344, max 691). Per-draft median ratio L3/L2 = 0.58, which confirms the freeze note (about 40 to 60% shorter).
- Against word limits (40 drafts with a limit; 5 have none): L3 median 0.49 of limit (min 0.24, max 0.94, 2 drafts under 0.3) vs L2 median 0.85 (max 0.97). So A7 passes with wide margin, and for most drafts trivially (the generator is not near any limit). It is a valid computation, but it is weak evidence of limit discipline.
- Completeness risk (A5/A6c, not judged here): fewer words, with sentence counts about equal to L2 (about 500 vs 511 claims), means shorter sentences or fewer elaborations; the 18 marker-only gap lines show the drafts are declining to pad. A5 (judged on cited claims) is not obviously hurt, but answers using under 30% of the limit (S05:Q4, S05:Q2, S01:2.1) should be read for missing required content by the human reviewer. Noted, not scored.
