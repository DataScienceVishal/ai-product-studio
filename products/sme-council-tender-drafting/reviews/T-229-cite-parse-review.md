# Review: T-229 slice 1, shared citation parser (branch p/sme-council-tender-drafting/T-229-cite-parse, head e063080)

Reviewer, 2026-11-29. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-229-cite-parse` (10 files, +202 / -20).

**Verdict: CHANGES** (two required items, both small: C1 code plus tests, C2 one EVAL.md paragraph).

## Summary

`app/tender/cite.py` gives the app one parser (`CITE`, `LEAD`, `cited_ids`, `strip_cites`). draft, claimcheck, gate, export, scripted_ai, the purge query in maintenance and eval/run.py's claim-check path all use it. Well-formed multi-id brackets (`[E-17,E-4]`, `[E-17; E-4]`, `[E-17, 4]`) now count as citations everywhere. Every id joins the gate's cited set, so a well-formed bracket with one unknown or removed id blocks export (`evidence_removed`). On main these brackets were invisible to the gate, the claim check and the purge guard. That was a fail-open bug, and this branch fixes it for well-formed brackets. The parser is linear, with no catastrophic backtracking: every `\s*` is anchored to a `[,;]` or `]`. The Postgres purge regex matches the Python grammar. I checked 10 cases in psql 16: `[E-1]`, `[E-3, 1]`, `[E-3; E-1 ]` and `[E-1,E-2]` match id 1. `[E-11]`, `[E-21]` and `[E-3, 12]` do not.

Evidence (my runs, on a fresh worktree of e063080 and of origin/main, in a fresh python3.13 venv from requirements-dev.txt, Azure env unset):
- Full backend suite: 1538 passed, 1 skipped, 0 failed (exit 0).
- `eval.run.current_freeze_problems()` on the branch: `[]`.
- Frozen-eval rescore. Ran `eval.score_e1`, `score_e2`, `score_e3` and `score_e4` on both trees. Every `eval/results/*.score.json` and `*.csv` written is **byte-identical** between branch and main, and identical to the committed files (`git status` clean after the run). E2: A4 0.8160 (417/511, exempt 20), A7 1.0 (40 scored, 0 over), on both trees.

## Critical issues

### C1. The gate is fail-closed only for well-formed brackets. An unknown id in a malformed or nested bracket still exports silently.
`app/backend/app/tender/gate.py:117` (`cited = set(_cite.cited_ids(d.text)) | ...`), with `cite.py:17` defining what counts.

`cited_ids` reads only brackets that fully match `CITE`. Anything else contributes no ids, but `export.py` prints the draft text verbatim. So the exported answer can show a citation that the gate never checked. Observed on this branch:

| Draft text | `cited_ids` | What the reader sees |
|---|---|---|
| `[E-1, junk]` | `[]` | cites E-1 |
| `[E-1,E-2,]` (trailing comma, a likely model output) | `[]` | cites E-1, E-2 |
| `[E-1, E-2, and E-3]` | `[]` | cites E-1..E-3 |
| `[E-99, [E-2]]` (nested) | `[2]` | cites E-99 and E-2 |
| `[E-[E-1]]` | `[1]` | |

If E-99 (or E-1) is unknown or soft-deleted, `export_allowed` does not raise `evidence_removed` for it. The claim check catches this only when the sentence holds a fact trigger: rule 5 or the `unchecked` rule, which I verified for `We hold ISO 9001 certification [E-1, junk].`. A non-factual sentence ("We are committed to a responsive service [E-99, ].") exports with a citation that does not resolve, and the appendix leaves it out. The purge guard (`maintenance.py:58`) has the same blind spot, so that evidence can also be purged while an exported pack still shows its id. This is not a regression: main has the same hole, and a wider one. But the brief for this slice is "any unknown id in a multi-id bracket blocks", and the product's promise is traceability, so it must be closed here.

**Fix (pick one, test it either way):**
- (a) Preferred, simplest and fail-closed: in the gate, add every `E-\d+` token anywhere in the text to the cited set (`re.findall(r"\bE-(\d+)", d.text)`), on top of `cited_ids`. Any id mentioned that is not live then blocks with `evidence_removed`. Do the same in the purge marker, or OR a looser `E-<n>\b` match into it, so purge stays conservative.
- (b) Or add a `malformed_citation` block reason: any `[` ... `]` span containing `E-\d` that is not a full `CITE` match blocks export, and the reason tells the user to fix the bracket.

Tests to add (test_tender_cite.py): the gate blocks for `[E-99, junk]`, `[E-3,E-99,]` and `[E-99, [E-3]]` with live `{3}`, on a sentence with **no** fact trigger. The purge keeps evidence cited only as `[E-1, E-2]` in an exported pack: there is no multi-id purge test today, and `test_tender_t199.py` covers only `[E-n]`.

### C2. The frozen scorer's behaviour changed with no dated amendment
`eval/score.py:33` imports `count_words` and `split_sentences` from `app.tender.draft`, and EVAL.md rows "Word-count rule" (line 20) and A4 (line 24) pre-register that import. This branch changes both functions. On the committed drafts, `count_words` now returns lower counts for 6 of 45 E2 drafts (e.g. S01:2.3 342 -> 330, limit 400), 1 of 5 R2 drafts and 3 of 18 T2 drafts. E3, R1, T1 and T3 are unchanged. Every count goes down or stays the same, and none crosses its limit, so A7 does not move. `split_sentences` changes only when a segment starts with a multi-id bracket, and that does not change any score. The rescore of all four scorers is byte-identical (see Summary), so L2's A4 0.816 and A7 1.000 still reproduce.

Decision on the question asked: **an amendment is enough. Frozen copies inside the scorer are not required.** The pre-registration deliberately imports the app's functions ("so the scorer cannot drift from what the product enforces"). The measured effect on every committed result is zero, and a frozen fork would bring back the scorer/app drift that the pre-registration ruled out. But EVAL.md says "any change is a dated amendment, never a silent edit". NEXT.md says the amendment is "separate", and nothing is in EVAL.md on this branch, so as it stands this is a silent edit.

**Fix:** add a dated entry to EVAL.md "Amendments" on this branch. Example: "2026-11-29 (T-229 slice 1, after the L2 freeze): the app's `count_words` and `split_sentences`, which the scorer imports, now treat multi-id brackets as citations. Rescore of E1-E4 on the committed results is byte-identical (A4 0.816, A7 1.000). count_words is lower on 6 E2, 1 R2 and 3 T2 drafts and crosses no limit. The scorer's own `_CITE` (score.py, score_e2.py) is still single-id, so A4 still counts a multi-id bracket as uncited until the scorer amendment that applies to the next freeze." Also update the "Word-count rule" row wording ("`[E-n]` markers excluded" becomes "citation brackets as parsed by `app.tender.cite` excluded").

## Suggestions (not blocking)

1. **Inconsistency inside the scorer, until the scorer amendment.** `score.py` now splits and counts with the multi-id-aware app functions but decides A4 pass with the legacy single-id `draft._CITE`. Write that down in the C2 amendment, as worded above, so no one later reads a rescore as a contradiction.
2. **Frontend chips** (`app/frontend/src/pages/tender.tsx:538-539`) still split on `/(\[E-\d+\])/`, so `[E-17, E-4]` renders as plain text while the server counts it as a citation. Use the same grammar on the client, or render citations from `cited_ids`.
3. **Duplication:** `draft.count_words` and `gate.count_words` are now identical one-liners over `cite.strip_cites`. Move one `count_words` into `cite.py` and import it in both places, so the sign-off count and the gate count cannot drift.
4. **Mid-module imports** (`draft.py:47`, `gate.py:22`, `export.py:22`): move `from . import cite` up to the import block.
5. **`\d` matches Unicode digits** (`[E-١]` parses as id 1), and Postgres `\d` may not. Pre-existing in the old regex, and drafts come from the model, so this is low risk. `[0-9]` in both would make the Python and SQL grammars identical. A digit run longer than 4300 characters makes `int()` raise ValueError, which also predates this branch. The gate then fails with an exception, not a block. Cap `_ID` at `[0-9]{1,9}`.
6. **scripted_ai.py:54** `_passages` still uses the single-id regex. That is correct, because it parses the `[E-n] text` passage list and not draft citations. Add a one-line comment so the next sweep doesn't "fix" it.
7. Test `test_cited_ids` documents `[E-1,]` and `[E-1,,2]` as "not citations" and calls that fail-closed. After C1 the docstring in `cite.py:5` should say how the gate treats them, not just the parser.

## Tests

Full backend suite on e063080 (fresh venv, Postgres 16, Azure env unset): 1538 passed, 1 skipped, 0 failed. The 31 new tests in `tests/test_tender_cite.py` test behaviour: the parser, the gate pass/block with real `export_allowed`, and claim-check rules 5 and unchecked. They are missing the C1 cases (malformed or nested bracket with an unknown id in a non-factual sentence) and a multi-id purge test.

---

## Round 2 (head 142f7e0), 2026-11-29

**Verdict: PASS.**

Evidence. My runs on a fresh worktree of 142f7e0, in a fresh python3.13 venv with Postgres 16 and Azure env unset:
- Backend suite: 1555 passed, 1 skipped, 0 failed (exit 0).
- vitest: 7 files, 233 passed.
- `current_freeze_problems()`: `[]`.
- Since main, the only change under `eval/` is the one-line `eval/run.py` claim-check path from round 1.

**C1: closed.** `cite.mentioned_ids` adds every `E-[0-9]{1,12}` token to the gate's cited set (`gate.py:117`). Checked directly:

| Draft text | `mentioned_ids` |
|---|---|
| `[E-1, junk]` | {1} |
| `[E-1,E-2,]` | {1,2} |
| `[E-1, E-2, and E-3]` | {1,2,3} |
| `[E-99, [E-2]]` | {2,99} |

The new tests drive the real `export_allowed` with a sentence that has no fact trigger. They block on `[E-99, junk]`, `[E-3,E-99,]`, `[E-3, E-4, and E-99]`, `[E-99, [E-3]]`, `[E-3, E-99` and a bare `E-99`, and pass when every id is live. Claim-check behaviour is unchanged: a factual sentence with a malformed bracket is still uncited, so rule 5 or the unchecked rule fires.

**Purge regex: safe and conservative.** In psql 16, for display_no 1:
- `marker` (`E-0*1([^0-9]|$)`) matches `[E-1]`, `[E-01]`, bare `E-1` and `[E-1, junk]`. It does not match `[E-11]` or `[E-10]`.
- `bare` matches `[E-3, 1]`. It does not match `[E-3, 12]` or `[E-3, 21]`.
- Both patterns use ASCII digits, so Python and SQL agree.
- A broader match only keeps more evidence. The cost is one more regex scan per candidate row, on the same path as before.

The new t199 test parametrizes 6 forms and checks both directions: purge 0 while the marker is present, purge 1 once the text is cleared. That guards against a test that always passes.

**C2: closed.** I checked the EVAL.md amendment (dated 2026-11-29, T-229) against my round-1 numbers and it is accurate:
- `score.py` still uses the single-id `_CITE` for A4.
- `count_words` is lower on 6 of 45 E2 drafts and crosses no limit.
- The four scorers are byte-identical, and the L2 results stand.

Rerun on 142f7e0: `score_e2` gives A4 0.8160 (417/511, exempt 20) and A7 1.0 (40 scored, 0 over). `score_e4` gives A6a 40/40. `git status` is clean after both, so the written score files are byte-identical to the committed ones. Nothing frozen changed: the keys-freeze test is in the green suite and the freeze gate is `[]`.

Other: the chips now use the same grammar as `cite.CITE` (vitest case added). `cite.py` uses ASCII `[0-9]`.

Follow-ups (non-blocking, for a later slice):
1. **A bare id inside a malformed bracket is still not read.** For `[E-3, 99, junk]` and `[E-3, 99,]`, `mentioned_ids` gives {3}, and the purge `bare` pattern needs a well-formed bracket. The claim check still blocks if the sentence is factual. Fix: inside any `[` ... `]` that contains `E-<digits>`, take every digit run.
2. **`cited_ids` still calls `int()` on an unbounded `[0-9]+`.** `[E-` followed by 5000 digits raises ValueError in the gate: the request fails and nothing exports, so it fails closed but surfaces as a 500. Fix: cap `_ID` at `[0-9]{1,12}` to match `_ANY`.
3. **The appendix can miss an id the reader sees.** `export.load_rows` still builds the appendix from `cited_ids`. `[E-1, junk]` with E-1 live passes the gate, but E-1 is not listed in the appendix. Fix: use `mentioned_ids(text) & live` there.
4. **EVAL.md wording.** The "Word-count rule" row (line 20) still says "`[E-n]` markers excluded". The amendment does not mention the `split_sentences` LEAD change, which has zero effect on the results. Reword both the next time EVAL.md is edited.
5. **Possible over-blocking on prose ids.** `_ANY` has no left word boundary and also catches prose ids such as "Form E-2". That is fail-closed by design. If it causes false blocks in practice, the `evidence_removed` message should quote the token.
