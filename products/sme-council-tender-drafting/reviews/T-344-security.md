# T-344 security gate: folded cue scan and direction fallback in `_prior_cmp_conflict`

**Verdict: PASS.** Nothing blocks the merge. I reviewed branch `p/sme-council-tender-drafting/T-344` at code commit 7c49e034 (head 55810b24 adds only the build note) and compared it with origin/main. The app diff touches only `app/backend/app/tender/claimcheck.py` (+46/-4): `_fold_text`, `_HOMOGLYPH`, `_EMPHASIS`, `_TO_FIG` and the fallback branch. The rest of the diff is the new test file and the build note.

## 1. No invented claim that blocks on main now exports: PASS

**Structural argument.**
- `_prior_cmp_conflict` runs the unchanged main readings first (raw, then the FY reading). It returns True as soon as either does.
- The folded pair is appended only as an extra iteration, so every new path is an OR.
- Inside `_prior_cmp_conflict1`, the new code sits under `if cft is None:`, which already ended in `continue` on main. The new code can only `return True` or fall through to that same `continue`.
- `_fold_text` cannot raise on a `str`, and `_val` catches its own errors. Any exception would still reach `apply_rules_guarded`, which fails closed.

**Differential grid.** Full `apply_rules` on a branch worktree and a main worktree, 3,981 rows:
- Inputs: 5 invented claims (wrong direction "down from", swapped "up from ... the year before", "rose from" wrong, "fell from" wrong, FY "down from"), plus 2 honest controls.
- The 43 obfuscations below were applied to each target word (direction word, "from", "to", year, figure).
- Each claim was checked against 3 quote shapes (bare-year table, prose, FY table).

| Result | Rows |
|---|---|
| Invented rows, block on main and export on branch | **0** |
| Exceptions | **0** |
| Invented rows newly blocked | 257 |
| Honest rows, block on main and export on branch | 0 |
| Honest rows, export on main and block on branch | 44 (over-blocks, all obfuscated forms; a product cost, not a security issue) |

**Tests on the branch.** T-344, T-338 and T-333 claim-check tests: **349 passed, 2 xfailed** (101 s). The full-suite result (9806 passed) is in the build note; I did not rerun it.

**Scripts.** Grid: `/tmp/claude-0/-home-user-ai-product-studio/68c00a99-a5aa-5fa8-9d99-ef2dd1563a43/scratchpad/s344/probe.py`. Analysis: `an.py` in the same folder. Outputs: `br.json` and `mn.json` in the same folder.

## 2. Obfuscation bypasses: closed by this change, or still open (all still-open ones also export on main)

The figures below count invented rows that still export where the plain twin blocks, out of 66 rows per obfuscation. They are given as branch / main.

**Closed by this change (0 exports on the branch):**

| Obfuscation | Branch / main |
|---|---|
| Fullwidth letters | 0 / 17 |
| Mathematical bold letters and digits | 0 / 17 |
| ZWSP, ZWJ, soft hyphen U+00AD, LRM, RLO U+202E, LRI/PDI isolates, ALM U+061C, MVS U+180E, tag characters U+E0041 (all Cf, so stripped) | 0 / 15 each (LRI/PDI 0 / 22) |
| Greek omicron, Cyrillic о | 0 / 15 |
| `**bold**`, `~~strike~~` | 0 / 22 |

Fullwidth `￡`, upper case, Arabic-Indic and Devanagari digits, dotless i, Latin alpha and Cyrillic һ/ү export 0 rows on both trees.

**Still open.** Every one of these is pre-existing: the export count is identical on main, so none is a regression. Each hits the words "from", "down" or "fell".

| Class | Characters | Branch = main | Visible in the exported .docx? |
|---|---|---|---|
| a. Default-ignorable combining characters (category Mn, not Cf, so they survive NFKC and the Cf strip) | CGJ U+034F, VS1 U+FE00, VS16 U+FE0F, Mongolian FVS U+180B | 15 each | **No, invisible.** This is the important residual: `fr͏om £3.41m` exports with a wrong direction and reads as normal text. |
| b. Hangul filler | U+3164 | 17 | Blank-looking in most fonts |
| c. Visible combining marks | U+0301, U+0323 | 15 each | Yes, shows as `fróm` |
| d. Odd spaces or breaks inside a word | NBSP, U+3000, U+1680, U+2028, braille blank U+2800 | 15 each | Yes, the word renders split (`f rom`) |
| e. Homoglyphs outside `_HOMOGLYPH` | Armenian օ/ե, small-capital ᴏ U+1D0F, Coptic ⲟ U+2C9F | 15 to 17 | Near-identical to Latin |
| f. Markup that `_EMPHASIS` does not strip | `<b>…</b>`, `<strong>`, `[from](#)`, `==x==`, `\*x\*` | 21 to 22 | Yes. `export.render` writes draft text as plain .docx runs (no markdown or HTML rendering), so the tags appear literally to the buyer. Low. |

**Recommended follow-up (one board task, tightening only).** In `_fold_text`, before the homoglyph fold:
- Drop the Default_Ignorable code points that are not Cf: U+034F, U+115F–U+1160, U+17B4–U+17B5, U+180B–U+180F, U+3164, U+FE00–U+FE0F, U+FFA0, U+E0100–U+E01EF.
- Also drop category Mn after NFKD.
- Map Zs/Zl/Zp and U+2800 to a space.
- Extend `_HOMOGLYPH` with Armenian (օ ս ե ց հ ո), small capitals (U+1D00 block) and Coptic ⲟ.
- Strip simple `<…>` tags and `[text](url)` down to the text.

Each of these is an extra OR reading, so the merge invariant still holds. Alternatively, and more simply, treat a span containing any non-Cf default-ignorable character as hard `unchecked`, as `t318_hard` already does for Cf.

## 3. ReDoS and cost: PASS (linear; worst full route about equal to main; worst rule-only 0.58 s against a 10 s fail-closed guard)

**`_TO_FIG` regex.** It has a single lazy `[^;!?]*?`, then an anchored `\bto\s+`, then a loop of distinct literal words, each followed by `\s+`.
- "approx" is a prefix of "approximately", but each needs its own `\s+`, so there is only one parse.
- It runs on a 160-character slice.
- Hostile inputs tried, both on the slice and on the full 30,000 characters: `to ` repeated, `to reach` repeated, modifier spam, `approx` repeated, `x to` repeated ending in `£`, `to` plus 30k spaces, `to £1,1,1,…`, and 30k letters.
- Worst: **4.4 ms** even unsliced.

**`_fold_text`.** It is linear: about 2 to 6 ms on 30k ZW, emphasis, Cyrillic or combining input.

**NFKC expansion (new, low).** U+FDFA expands 18× under NFKC: 15k characters become 270k (97 ms to fold). The folded reading then scans that expanded text. Effect on `_prior_cmp_conflict` alone:

| Input | Branch | Main |
|---|---|---|
| 30k-character claim, 1 cue + U+FDFA padding | 0.58 s | 0.003 s |
| 21 cues + U+FDFA | 0.53 s | 0.004 s |
| 21 cues + U+3300 | 0.18 s | not measured |

Through full `apply_rules` with 20 claims on that span, there is no measurable regression (0.55 s on the branch, 0.55 to 0.72 s on main): other rules block first. `apply_rules_guarded` blocked in every case and stayed well under the 10 s limit. The impact is CPU only, on the tenant's own draft, and it fails closed.

**Optional hardening.** Skip the folded reading and return True (fail closed) when `len(fold) > 2 * len(text)`.

**Other measurements:**
- 21 cues with "(FY2024) to reach about …" spam: 0.05 s.
- 30k ZW, emphasis or Cyrillic cue claims against a 900-row FY table and a 1,500-row ZW quote: worst 0.13 s on the branch, 0.08 s on main.

**Scripts.** `redos.py`, `redos2.py`, `redos3.py` and `redos4.py`, all in `/tmp/claude-0/-home-user-ai-product-studio/68c00a99-a5aa-5fa8-9d99-ef2dd1563a43/scratchpad/s344/`.

## 4. Secrets, I/O, logging: PASS

- The diff adds no I/O, network, subprocess, environment reads or logging.
- A `git diff main...branch` grep for key, secret, token, password, private-key, AKIA, `sk-`, `open(`, `requests`, `subprocess`, `socket`, `os.environ` and `log.` returned 0 hits.
- The folded text is used only inside the function and is never stored or logged.

**Verdict: PASS.** The change only tightens the check: 0 block-to-export flips and 0 exceptions, and every bypass still open also exports on main. The non-Cf default-ignorable characters (CGJ and variation selectors) in §2 should become a follow-up board task.
