CHANGES

# T-462 review: names_in leftovers L6, L7, L8 (T-395 Re-check 1)

Reviewer: reviewer agent. Branch `p/sme-council-tender-drafting/T-462` at ff6025ed, compared with main 9a028458.
Probes ran against detached worktrees of both commits, importing `app.tender.claimcheck` from each. Tests ran on the branch worktree.

## Summary

The honest cases in the build note now pass: `Tesco™`/`℠`, `Trustpilot²`/`¹`/`½`/`₂`/`2`, and `Tom Jones™` no longer false-block. The
L6 targets `As<SHY>da` and `Tom<ZWSP>kins` now block. 18 of the 27 new tests fail on main, so the tests do check the change.

Two things miss the bar:

1. **M1: new fail-open.** No-category characters (superscripts, subscripts, fractions, circled digits) and ™/℠ *inside* a word now
   split the name. Ten invented names that block on main now export. This happens in `names_missing` and also at the other
   `_CAPS_RUN` call sites (`fact_triggers`, `_uncovered_invented`).
2. **M2: quadratic runtime** in `_cf_context`. A run of N format characters costs O(N²): 10,000 ZWSPs take 8.6 s and 30,000 take
   76 s, against 0.003 s and 0.009 s on main.

## Tests

`pytest tests/test_tender_claimcheck_t462.py tests/test_tender_claimcheck_t395.py tests/test_tender_claimcheck_t382.py -rA`
(venv `/tmp/claude-0/venv`, local Postgres 16, `starter_test`): **63 passed, 1 warning in 5.04 s**, exit 0.

The t462 file also ran against **main**: 18 failed (all 6+2 L6 cases, `test_l7_marks_honest[™/℠]`, `test_l7_marks_in_evidence`,
4 of 5 `test_l8_footnote_mark_honest`, all 3 `test_l8_invented_with_footnote_blocks`). The other 9 pass on main, which is expected
because they check behaviour that was kept.

## Probe table: `names_missing(claim, EV)`

EV = `Our lead Tom Jones runs it with Tesco and Trustpilot. Sarah O'Brien chairs.` unless another evidence is shown. `[]` on an
invented row means the name exports.

| kind | claim (`we work with X today`) | main | branch | |
|---|---|---|---|---|
| inv | `As<SHY>da` | [] | Asda | L6 fixed |
| inv | `Tom<ZWSP>kins` | [] | Tomkins | L6 fixed |
| inv | `Mur<ZWSP>phy`, `Tes<ZWSP>cos` | Mur / Tes | Mur, Murphy / Tes, Tescos | wider |
| inv | `Asda2` | [] | Asda | L3 fixed |
| inv | `Asda¹`, `Asda²³`, `Asda™`, `x™Asda`, `the<ZWSP>Asda`, `Tom<ZWSP>Smith`, `Sarah<ZWSP>O'Neill`, `Ａsda` | block | block | same |
| inv | `Asda_x` | [] | Asda | wider |
| inv | **`Tom²kins`** | Tom²kins | **[]** (reads `Tom`) | **FAIL-OPEN** |
| inv | **`As²da`** | As²da | **[]** (`As` is a stop word) | **FAIL-OPEN** |
| inv | **`Tom½kins`**, **`Tom①kins`**, **`Tom⁰kins`**, **`Tom₁kins`** | blocks | **[]** | **FAIL-OPEN** |
| inv | **`Tom™kins`** | TomTMkins | **[]** | **FAIL-OPEN** |
| inv | **`As™da`** | AsTMda | **[]** | **FAIL-OPEN** |
| inv | **`Tom Jones²kins`** | Tom Jones²kins | **[]** (reads `Tom Jones`) | **FAIL-OPEN** |
| inv | **`Tom Jones™kins`** | Tom JonesTMkins | **[]** | **FAIL-OPEN** |
| inv | **`Tom²son Jones`** | Tom²son Jones | **[]** (reads `Tom`, `Jones`) | **FAIL-OPEN** |
| inv | `Tom<SHY><ZWSP>kins` (two Cf) | [] | [] | L6 not closed for runs of Cf (see S1) |
| inv | `Tom®kins`, `Tom2kins` | [] | [] | same as main |
| inv | `Tom𐄇kins` (astral No U+10107) | blocks | blocks | inconsistent with the BMP-only `_NO` (S3) |
| hon | `Tesco™`, `Tesco℠` | TescoTM / TescoSM | [] | L7 fixed |
| hon | `Tesco` vs ev `client Tesco™`; `Tesco™` vs same; `Microsoft Teams™` vs same | block | [] | L7 fixed |
| hon | `Trustpilot²`, `Trustpilot½`, `Tom Jones¹`, `Tesco²³` | block | [] | L8 fixed |
| hon | `Tesco®`, `Trustpilot2`, `Tom Jones<ZWSP> and Tesco`, `Sarah<ZWSP>O'Brien`, `<LRM>Tesco<LRM>` | [] | [] | same |
| hon | `Tes<SHY>co` | Tes | Tes | false block, same as main |
| hon | `Tesco<ZWSP>and Tom Jones` | [] | **Tescoand Tom Jones** | new false block, fails closed (disclosed in build note) |

### Other `_CAPS_RUN` call sites (direct calls, ev `Our lead Tom Jones runs it.`)

| sentence | main run / `fact_triggers` / `_uncovered_invented` | branch run / `fact_triggers` / `_uncovered_invented` |
|---|---|---|
| `We partner with Tom²son Jones.` | Tom²son Jones / 1 / True | **None / 0 / False** |
| `We partner with Tom Jones²kins.` | Tom Jones²kins / 1 / True | Tom Jones / 1 / **False** |
| `We value Ab¹c Defg.` | Ab¹c Defg / 1 / True | **None / 0 / False** |
| `We value Tom½ Jones.` | Tom½ Jones / 1 / True | **None / 0 / False** |
| `We value Tom Jones².` | Tom Jones² / 1 / True | Tom Jones / 1 / False (intended honest fix) |
| `We value Asda2 Foo.` | None / 1 / True | None / 1 / True |
| `We value Abc Def²ghi Jkl.` | full run / 1 / True | Abc Def / 1 / True |

For an uncovered sentence, `_hidden_fact` still flags any non-ASCII No character, so the lost `fact_triggers` hit is mostly
backstopped there. The **covered** path (around claimcheck.py:5044-5055) is different. When a supported claim sits in the sentence,
`_uncovered_invented` returning False hits `continue` *before* `_hidden_fact` runs. So `Tom Jones²kins` next to a supported claim
now goes through, where main marks it `unchecked`.

## Runtime (`names_missing(s, EV)`)

| input | chars | main | branch |
|---|---|---|---|
| `'​'*N` | 10,000 | 0.003 s | **8.626 s** |
| `'a'+'​'*N` | 10,001 | 0.002 s | **9.344 s** |
| `'​'*N` | 30,000 | 0.009 s | **76.394 s** |
| `'a'+'​'*N` | 30,001 | 0.009 s | **75.747 s** |
| `'Ab​'*N/3`, `'Ab '*N/3`, `'A'+'b'*N`, `'A'+'b²'*N/2`, `'Ab² '*N/4`, `'x™Asda '*N/7`, `'Ab'+' Cd'*N/3` | 30,000 | 0.006-0.018 s | 0.011-0.026 s |

Tripling N makes it about 9 times slower, so it is quadratic. All other shapes stay linear.

## Critical issues (must fix)

### M1. claimcheck.py:118-123 and 452: No characters and ™/℠ inside a word split an invented name (new fail-open vs main)

- **Why it matters.** `_LET` excludes category No, and `_NAME_W` now ends at `(?!{_LET})`, so `Tom²kins` reads as `Tom`. Also,
  `names_in` maps ™/℠/® to a space *before* every reading (line 452), so the NFKC reading that caught `TomTMkins` on main is gone.
  If the part before the character is in the evidence or is a stop word, the name exports. The same change in `_CAPS_RUN` drops or
  shortens runs at `fact_triggers` (3051) and `_uncovered_invented` (4078). On the covered-sentence path that skips `_hidden_fact`.
  These characters are visible, so the risk is lower than with Cf. Still, it breaks the task's bar: every name main blocks must
  still block.
- **Fix (keep it additive).**
  - In the context-aware reading, treat a run of No characters, or of ™/℠/®, that sits between a letter and a lower-case letter
    like a Cf run: delete it. `Tom²kins` becomes `Tomkins`, `As™da` becomes `Asda`, and `Tom Jones²kins` becomes
    `Tom Joneskins`. `Trustpilot² today` keeps its space, so L8 stays fixed. Apply this fold to the span *before* the `_MARKS`
    translation.
  - At the other `_CAPS_RUN` call sites, union the hits of main's pattern (No counted as letters, no trailing lookahead) with the
    new one. More triggers only make the check stricter, and with the fold above `names_missing("Tom Jones²kins")` blocks again
    while `names_missing("Tom Jones²")` still passes.
  - Add the bold rows above as regression tests.

### M2. claimcheck.py:437-442: `_cf_context` is O(N²) on runs of format characters

- **Why it matters.** For each Cf character the `while` loop rescans the rest of the run. A span with 10,000 ZWSPs takes about
  9 s, and 30,000 take about 76 s, running synchronously in the claim check. Main is linear. The bar is no quadratic runtime.
- **Fix.** Decide once per run, for example
  `re.sub(r"[<Cf class>]+", lambda m: "" if <prev char is a letter> and <next char is lower case> else " ", s)`, or a single
  right-to-left pass that records the next non-Cf index. Doing this also fixes S1. Add a timing test, such as 100k ZWSPs in under
  1 s.

## Suggestions (low, can be follow-ups)

- **S1 (L6 incomplete).** With two or more Cf characters in a row (`Tom<SHY><ZWSP>kins`), the first is deleted but the second sees
  `out[-1] == ""` and becomes a space, so the name still splits and exports, the same as main. The per-run fix in M2 closes this.
- **S2 (tests).** `test_l6_honest_cases_pass` has two assertions ending in `or True` (test file lines 35 and 37). They can never
  fail. Assert the current fail-closed behaviour instead (for example `miss("... Tes<ZWSP>co ...") == ["Tes"]`), or drop the
  lines. There are no tests yet for No characters or marks *inside* a name, or for runtime.
- **S3.** `_NO` covers only the BMP (300 characters). The 615 astral No characters (for example U+10107) still count as name
  letters, so they fail closed but behave differently from the BMP ones. Use `range(0x110000)`, or say "BMP" in the comment.
- **S4 (build note accuracy).** The note says `_CAPS_RUN` "now ... matches words followed by a digit ("Asda2 Foo")". It does not:
  the run is `None` on the branch, the same as on main, because `\s+` cannot follow the digit. Correct the note.
- **S5.** `Tesco<ZWSP>and Tom Jones` now false-blocks as `Tescoand Tom Jones`. It fails closed and is disclosed in the note. If the
  M1/M2 rework touches this code, consider deleting the Cf only when the joined word does not end in a common lower-case word.
  This is optional.
- **S6.** The evidence side `_fold_names` now maps ™ to a space, so evidence `Tom™kins` vouches for claim `Tom Kins`. Before, it was
  `TomTMkins`. This is negligible; it is noted only for completeness.

## Verdict

**CHANGES.** M1 (new fail-open from No characters and ™/℠ inside a name, including the `_uncovered_invented` path) and M2
(quadratic `_cf_context`) must be fixed. The honest-case fixes for L6, L7 and L8 work and should be kept.
