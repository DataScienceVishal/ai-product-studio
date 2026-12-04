# T-321 security gate: CPU denial of service in the claim checker (T-311 N1)

- **Branch:** p/sme-council-tender-drafting/T-321, head **0e9466ec**. The base is origin/main 57c0e9a6 (the merge-base).
- **Scope:** `git diff origin/main...HEAD` of `app/tender/claimcheck.py`. I timed the public `apply_rules` on adversarial inputs
  that stay inside the app's input limits. I checked that the new figure caps fail closed. I also checked the regexes in the diff
  for backtracking.
- **Method:** scratch scripts in /tmp/claude-0/sec321/ (`timing.py`, `few.py`, `prof.py`, `ws.py`, `cover.py`, `cov2.py`). "Old"
  means main's claimcheck.py loaded side by side (`old_cc.py`). I made no product-code edits, did not run the full suite and did
  not check out anything.
- **Verdict summary:** the change is safe to have on main. It has no regression, both caps fail closed, and the named sites are
  now linear. But N1 is **not closed**. A tenant can still make one `apply_rules` call take 9 s to more than 100 s of CPU, within
  the app's limits. One of those paths sits just under the new pound-figure cap.

## Input limits (what a tenant controls)

| input | limit | where |
|---|---|---|
| draft text (user edit) | 30,000 chars; whitespace is **not** collapsed (FreeText only rejects control characters) | routes/tender.py:455, app/textsafe.py |
| cited passages | at most 6 retrieved (APP_PASSAGES), each whitespace-collapsed and cut to 1,700 chars; their content comes from tenant-uploaded documents | draft.py:36-37, claimcheck.py:3662 |
| model claims (span, evidence_quote) | each span must be a substring of the draft; the output cap is CHECK_CAP = 6,000 tokens; prompt injection in the draft or the evidence can steer it | draft.py:39, claimcheck.py:3439 |
| drafts per check task | MAX_PER_TASK = 40 | draft.py:44 |

The rules run on in-process worker threads (runner.py). They are CPU-bound and hold the GIL, and they do not heartbeat during the
rules. A long run therefore stalls the process, and if it outlives the lease the task can be retried (MAX_ATTEMPTS = 2).

## 1. What the change fixed (PASS)

I ran 68 adversarial 30 KB units through `apply_rules` in 4 modes: a span-length quote with oversized passages, app-shaped six
passages of 1,700 chars, a short quote, and the rules alone. All the T-311 N1 shapes and all the round-1 and round-2 shapes now
take between 0.01 and 0.2 s. Examples: "2025 ", "2025 / ", "vans: 12, ", "minus 30 ", "| -30 | ", "cover of £5m for ", "1. ",
". ", "etc. ", "[NEEDS FIRM INPUT: ", "12/30 ", "FY2025/26 ", "(-30) ", "REF-0042 ", Unicode whitespace, and long letter or space
runs. This confirms the build note's numbers.

## 2. Are the caps fail-closed? (PASS)

- **`_COUNT_FIG_CAP = 400`** makes `_counts_ok_in` return False. It has one call site, `_figures_supported` (claimcheck.py:980),
  which returns that value. That gives `figures_supported` False, so the claim is unsupported. No caller inverts it.
- **`_COVER_FIG_CAP = 200`** works in two places. `_cover_conflict` returns True, so `figures_supported` returns False.
  `_cover_bound` returns False, so the filler words stay, which is stricter.
- **End to end, `apply_rules`** with verdict "supported" from the model:

| figures in the span | honest claim | invented figure, honest quote | invented figure, invented quote |
|---|---|---|---|
| 5 | supported | unsupported | unsupported |
| 399 | supported | unsupported | unsupported |
| 401 | unsupported | unsupported | unsupported |
| 1,500 | unsupported | unsupported | unsupported |

  The pound-figure cap behaves the same at 5, 199, 201 and 600 pound figures: honest claims are supported only up to the cap, and
  invented claims are always unsupported. The cap can only over-block. The cost is availability for honest claims with more than
  400 figures, which is acceptable. It cannot make an invented claim export as supported.

## 3. Regexes in the diff (PASS: none catastrophic; one quadratic follow-up)

- **Linear on 30 KB runs of spaces, letters and "x'" (all under 1 ms):** the new patterns `_SEP_RX`, `_LABEL_VAL`,
  `_SLASH_DIGIT`, `_DIGIT_SLASH` (searched in a bounded window), `_SIGNED_PRE` (4-char window), `_MINUS_PRE`, `_SIGNED_L`,
  `_BARE_L`, `_COVER_TOK`, `_COVER_WORD_TOK`, `_STEM_AHEAD`, `_YEAR_AHEAD`, `_STYLE_AHEAD` and `_CAP_NEXT`.
- **Quadratic, not exponential:** `_CELL_END = \s*%?\s*(?:\||$)` and `_CELL_SIGN_R`. The two `\s*` around an optional `%`
  backtrack against each other on a whitespace run that does not end in "|" or the end of the text. One `match` on 30 K spaces
  takes 4.7 s (`_CELL_END`) or 2.6 s (`_CELL_SIGN_R`), and one `_signed_cell` call takes 2.7 s. These are main's patterns copied
  verbatim and precompiled, so this is pre-existing. They can only be reached after `_SIGNED_L` or `_BARE_L` matches. The fix
  is `\s*(?:%\s*)?(?:\||$)` (same language). Follow-up L1.

## 4. apply_rules still over 2 s within the app's limits (CHANGES)

All times below are CPU time on a quiet 4-core host. "Old" is main. None of these are regressions.

| # | input (tenant-controlled) | new | old | where the time goes | in diff? |
|---|---|---|---|---|---|
| **B1** | 199 × "public liability insurance of £5m, " (7 KB span), quote = one 1,700-char passage | **9.0 s** | 8.9 s | `_bound_cover` (19k calls) → `_covers` / `_scale_at`, just under `_COVER_FIG_CAP` | the cap value is |
| B1b | same shape, 50 figures (1.8 KB) | 3.5 s | 2.2 s (wall, noisy) | same | |
| **B2** | "ISO 9001 " × 3,300 (30 KB span), six 1,700-char passages of the same text | **105 s** (5 KB: 8.7 s, 10 KB: 35 s) | > 40 s (timed out) | `negated_by_evidence`: every occurrence in the span is a separate target (no dedup), times every hit in the evidence, times a `_NEG_CUE` scan of the segment; 196k `_negates` calls at 4 KB | no (pre-existing) |
| B2b | "Cyber Essentials " / "Acme Holdings Ltd holds ISO 9001 " (30 KB) | 20 to 25 s | 25 to 30 s | same | no |
| M1 | "\| 12" + 29,000 spaces + "x [E-1].", quote = span | 11.5 s | 11.6 s | `quote_fragments`: `_ELLIPSIS.split` with a leading `\s*` rescans the space run from every position | no |
| M2 | "£" or "-" repeated (30 KB) | 3 to 3.5 s | 5.4 s | `quote_big_enough`: `[\w£%'.,-]*\w` backtracks quadratically on a run with no `\w` | no |
| L2 | "x'liability'" chain (30 KB) | 2.0 to 2.2 s | 3.0 s | `added_purpose_missing` (known residual in NEXT-T-321.md) | no |

**Reachability.** The attacker is an authenticated tenant. They write the draft directly, up to 30 KB. They also upload the
evidence that becomes the cited passages. The claim span comes from the model, but it must be a substring of the draft, and a
draft that is one sentence makes it the whole draft. B2 already takes 8.7 s at 5 KB, well within the 6,000-token output cap. B1 is
the case the new cap was meant to bound. 200 is too high: the clause re-read in `_bound_cover` costs
O(figures × clause length × covers), so 199 figures take about 9 s. One check task holds up to 40 drafts, so a single task can
hold a worker for minutes, and the lease retry can double that. Each check also spends one model call from the tenant's daily
budget, which limits how often it can be repeated, but each run still costs a lot of CPU.

**What would close N1:**
- **B1:** lower `_COVER_FIG_CAP` to about 20. Real claims hold a handful of pound figures, and the cap stays fail-closed. At 25
  figures the path takes 0.9 s, so 20 keeps it under 1 s. Or give `_bound_cover` an exact per-clause index. Add a test that
  asserts under 2 s just under the cap, with an app-shaped 1,700-char passage, not only above the cap.
- **B2:** in `negated_by_evidence`, deduplicate the targets on `(kind, key)` before the loop (`_hits` does not read the third
  element). Compute `_NEG_CUE.finditer(seg)` once per segment, not once per `_negates` call. Or cap targets per span and fail
  closed (return True, block). Add a 30 KB "ISO 9001 " timing test with six full passages.
- **M1, M2 and L1** are one-line regex rewrites with the same language: `_ELLIPSIS` without the leading `\s*` (strip after the
  split); `quote_big_enough` with `\w[\w£%'.,-]*\w|\w` or a possessive form; and the `_CELL_*` fix in section 3. These can be a
  follow-up task.

## Follow-ups (low or medium, can go on a new board task if B1 and B2 are fixed here)

- **M1:** `_ELLIPSIS` leading `\s*`, 11.5 s on a 29 K whitespace run (quote_fragments).
- **M2:** `quote_big_enough` regex, about 3.5 s on 30 KB of "£" or "-".
- **L1:** `_CELL_END` / `_CELL_SIGN_R` `\s*%?\s*`, quadratic (2.7 s per call on 30 K spaces).
- **L2:** `added_purpose_missing`, 2.1 s on the `x'liability'` chain.
- **L3:** the rules run without a heartbeat or a CPU budget. Consider a per-draft wall-clock guard that fails closed (marks the
  draft unchecked) as defence in depth, or collapsing runs of whitespace in the draft before the rules run (the passages already
  are).

No secrets, network or model calls are touched by this diff.

Verdict: CHANGES

## Re-check 1 (run 89f0)

Branch `p/sme-council-tender-drafting/T-321`. The code is as of c3404eb4. HEAD is now db90836b, which only adds to
NEXT-T-321.md. Commands were run from `products/sme-council-tender-drafting` with `PYTHONPATH=app/backend` and the scratchpad venv
python, under `timeout`. Times are `time.process_time()` CPU seconds on a 4-core host, with the background suite also running. The
probe scripts are in the session scratchpad `sec/p1.py` to `sec/p5.py`. The old function is main's one-line `any()` loop, copied inline.

**B1 (`_COVER_FIG_CAP` 200 -> 20): closed.** Same shape as before, run through `apply_rules` with an app-sized 1,700-char passage
and every passage cited (`[E-1, ..., E-6]`):

| £ figures | before | now | verdict |
|---|---|---|---|
| 19 / 20 (just under or at the cap) | ~9 s at 199 | 0.26 / 0.24 s | unsupported |
| 21 / 50 / 199 (over the cap, fail closed) | 9.0 s at 199 | 0.002 / 0.004 / 0.013 s | unsupported, "A figure ... is not in the cited passages" |
| 20 figures, each in a 1.4 KB filler clause (28 KB span) | n/a | 0.059 s | unsupported |

Both call sites still fail closed, as in section 2: `_cover_conflict` returns True and `_cover_bound` keeps the filler words.

**B2 / B2b (`negated_by_evidence` dedup and cues once per segment): closed.** Direct call, 30 KB span, six 1,700-char passages
joined by "\n\n". At 5 KB the old function was timed alongside.

| span unit / passage unit | old, 5 KB | new, 5 KB | new, 30 KB |
|---|---|---|---|
| "ISO 9001 " / same | 22.1 s | 0.004 s | 0.012 s |
| "Cyber Essentials " / same | 4.4 s | 0.002 s | 0.011 s |
| "Acme Holdings Ltd holds ISO 9001 " / same | 3.4 s | 0.004 s | 0.009 s |
| "ISO 9001 " / "ISO 9001, not held, " | 25.6 s | 0.027 s | 0.046 s |
| "We hold ISO 9001 " / "ISO 9001 certified, ISO 14001 not certified, " | 3.4 s | 0.006 s | 0.012 s |

Through `apply_rules` with all six passages cited, every one of these shapes finishes in 0.02 to 0.27 s at 5 KB and 30 KB.

**New shapes against the new loop.** All at 30 KB.

| shape | new | old | result |
|---|---|---|---|
| N2: one key, many hits and many cues per segment ("ISO 9001 certified not held " x) | 0.008 s | 0.007 s | True = True |
| N3: 60 distinct codes x 60 cues per segment | 0.009 s | 0.009 s | True = True |
| N4: about 2,000 distinct two-word names, "status" | 0.05 s | 0.013 s | False = False |
| N5: 450 short line segments, each with a hit and a cue | 0.01 s | 2.1 s | False = False |
| N6: one hit, about 180 cues far away per segment | 0.008 s | 1.7 s | False = False |
| **N1: 3,332 distinct codes** ("ISO10000 ISO10001 ..."), each passage packed with 186 of them, ending "certified not held." | **3.4 s** direct, **3.6 s** via `apply_rules` | 2.5 s (looser packing, same as new) | False = False |

N1 is pre-existing and not a regression: the old and new times match. Deduplication cannot help when every key is different. The
cost is keys x code matches in the evidence, because `_hits` re-runs `_CODE.finditer` plus `re.sub` over the segment for each key.
It is the same class and size as M2, about 3.5 s, so I am adding it to the follow-up as **M3** rather than blocking. The exact fix
is to index each segment once, from normalised code key to spans, with one `_CODE.finditer` pass, then look up each code key. Name
keys keep their per-key regex.

**Exactness: confirmed.**
- `_hits` reads only `(kind, key)`, so deduplicating on `(kind, key)` cannot drop a (hit, segment) pair.
- The cached cue list is the same list of `_NEG_CUE.finditer(seg)` matches that `_negates` would compute itself. Match objects are
  immutable.
- The `break` when a segment has no cues leaves only that segment. With no cues, `_negates` returns False for every hit, so the
  break is exact.
- The result is still an `any()` over the same triples. Only the order changes, which cannot change a boolean.
- My own fuzz used seed 89 and 30,000 random span and evidence pairs. The vocabulary covered code spelling variants ("ISO9001",
  "ISO-9001", "iso 9001", "ISO 27001:2022", "BS EN 1090", "PAS 91", "OHSAS 18001"), names, "Plus" suffixes, `|`, `||`, ` - `,
  `*`, `_`, citations, "but"/"while", style phrases and negation forms. The new function matched the old one on all 30,000 (0
  diffs), and 6,583 of them were True, so the negating branch was exercised.
- The block decision still means "unsupported", so it fails closed, and no verdict changes.

**Tests.** `pytest tests/test_tender_claimcheck_t321.py tests/test_tender_claimcheck.py tests/test_tender_claimcheck_t287.py`
gave 170 passed and 3 xfailed in 40.5 s. That includes the new 30 KB timing test with six passages and the 4,000-case old-vs-new
equivalence test.

**N1: closed for merge.** B1 and B2 are fixed exactly, and the B1, B2 and B2b shapes now run in milliseconds. The remaining slow
paths are all pre-existing on main: M1 (11.5 s), M2 (about 3.5 s), new M3 (distinct-code `_hits`, 3.6 s), L1, L2 and L3. They go to
one follow-up task. L3 is a per-draft wall-clock guard that fails closed, and it would bound all of them together. I recommend
giving that task priority over new claim-check features, because M1 is still above 10 s.

Verdict: PASS
