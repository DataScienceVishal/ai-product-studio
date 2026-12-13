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

## Re-check 1

Reviewer: reviewer agent. Branch at f50f2d2f (head b3275277, note only), compared with merge-base 9a028458 ("main" below). Probes ran in
two detached worktrees, one process per tree, importing `app.tender.claimcheck` from each. Venv Python 3.12, local Postgres 16.

**Verdict: CHANGES.** M1 as written in round 1, M2, and S1 to S4 are fixed. A fuzz of the same class of input finds more fail-opens
of the M1 kind: a No character or (TM)/(SM) between a letter and an **upper-case** letter, or between two capitalised words. These
names block on main and export on the branch (M3 below).

### Tests

- `pytest tests/test_tender_build_docx.py tests/test_tender_claimcheck.py tests/test_tender_claimcheck_t230.py _t232 _t257 _t257b _t286
  _t290 _t382 _t395 _t462 -q -o addopts=""` (every test file that uses `names_in`, `names_missing`, `_CAPS_RUN` or `_cf_context`):
  **338 passed**, 1 warning, 34 s.
- `test_tender_claimcheck_t462.py` on the branch: **46 passed**. The same file on main: **22 failed, 24 passed**, so the new tests check the change.

### 1. Round-1 M1 probes (`names_missing("We work with X today.", EV)`, EV as in round 1)

All of them block now. On main some of them export.

| X | main | branch |
|---|---|---|
| `Tom²kins`, `Tom½kins`, `Tom①kins`, `Tom⁰kins`, `Tom₁kins`, `Tom™kins`, `Tom℠kins` | block | `Tomkins` |
| `As²da`, `As™da` | block | `Asda` |
| `Tom Jones²kins`, `Tom Jones™kins` | block | `Tom Joneskins` |
| `Tom²son Jones` | block | `Tomson Jones` |
| `Tom<SHY><ZWSP>kins`, `Tom<SHY><ZWSP><WJ><ZWJ>kins`, `Tom<ZWSP>kins`, `Tom<WJ>kins`, `Tom<ZWJ>kins`, `As<SHY>da`, `Tom®kins` | **[] (exports)** | `Tomkins` / `Asda` |
| `Tom𐄇kins` (astral No), `Tom²<SHY>kins`, `Tom™<ZWSP>kins`, `Asda²<ZWSP>` | block | block |

The round-1 sites table now gives: `Tom²son Jones` 1 trigger / True, `Tom Jones²kins` 2 / True, `Ab¹c Defg` 1 / True. `Tom½ Jones`
gives 1 / False, which is the honest case the change intends (Tom Jones is in the evidence).

### 2. `_CAPS_RUN` union

The fuzz below found **0** inputs where `fact_triggers` returns fewer hits or `_CAPS_RUN.search` misses where main hits. The union holds
for *triggers*. `_uncovered_invented` can still return False where main returns True, because it calls the changed `names_missing` on
main's run (see M3).

### 3. Timing (`names_missing` + `fact_triggers`, 16 KB vs 64 KB)

| shape | 16 K | 64 K | ratio |
|---|---|---|---|
| `ZWSP*N` | 0.009 s | 0.028 s | 3.2 |
| `a`+`ZWSP*N` | 0.007 s | 0.029 s | 4.1 |
| `Ab<ZWSP>` repeated | 0.049 s | 0.203 s | 4.1 |
| `Ab<SHY><ZWSP>c ` repeated | 0.040 s | 0.166 s | 4.1 |
| `Ab²c ` repeated | 0.046 s | 0.184 s | 4.0 |
| `Tom™kins ` repeated | 0.042 s | 0.170 s | 4.0 |
| mixed SHY/²/ZWSP/™ | 0.028 s | 0.110 s | 4.0 |
| `A`+`²*N` | 0.013 s | 0.048 s | 3.9 |

The runtime is linear, so M2 is fixed. Round 1 measured 8.6 s for 10 K ZWSPs.

### 4. S1 to S4 and honest cases

- S1 fixed: runs of Cf block.
- S2 fixed: no `or True` is left.
- S3 fixed: `_NO` and `_CF` cover `range(0x110000)`.
- S4 fixed: the build note is corrected.
- These honest texts now give `[]` (main false-blocks the first eight): `Tesco™`, `Tesco℠`, `Trustpilot²`, `Trustpilot½`, `Tom Jones¹`,
  `Tesco²³`, `Tom Jones™ and Tesco®`, claim `Tesco` with evidence `client Tesco™`. These were already `[]` and still are: `Tesco®`,
  `Tom Jones<ZWSP> and Tesco`, `Sarah<ZWSP>O'Brien`, `<LRM>Tesco<LRM>`.

### Fuzz: branch vs main

There were 3,120 claims. Each one inserts one of 24 junk sequences into 8 names at every offset, either alone or after `Tom Jones`,
and adds word-pair joins for 6 pairs × 4 layouts. Evidence is EV.

- On 339 claims the branch blocks and main does not. Every one is fail-closed.
- On 107 claims `names_missing` blocks on main and is empty on the branch. On 44 claims `_uncovered_invented` is True on main and False
  on the branch.
- Of those 115 rows, **29 are intended** honest fixes (`Tom² Jones`, `Tom™ Jones`, `Tom²Jones`, where Tom Jones is in the evidence).
  **86 export an invented name.**

### M3 (must fix). claimcheck.py:460-466 (`_cf_context.fix`) and 503: No characters or (TM)/(SM) before an upper-case letter split an invented name

The probes give `names_missing("We work with X today.", EV)`. Main blocks each one, and the branch returns `[]`:

| X | main | branch | why |
|---|---|---|---|
| `Tom²Smith`, `Tom¹Kins`, `Tom½Kins`, `Tom①Kins`, `Tom𐄇Kins`, `Tom²³Kins` | `Tom²Smith` ... | **[]** | `Smith`/`Kins` is never read. `\b` fails after `²` because `²` is `\w`. The context fold keeps the run because the next letter is upper case. |
| `Sarah² Jones`, `Sarah²Jones`, `Sarah²<ZWSP>Jones`, `Tesco² Trustpilot`, `Jones² Tesco` | `Sarah² Jones` ... | **[]** | The run breaks at `²`, so each word is checked alone and found in the evidence. This is the "name assembled from two people" case that `test_name_not_assembled_from_two_people` (T-382) forbids. |
| `Tom™Smith`, `Tom ™Kins`, `Tom™<SHY>Kins` | `TomTMSmith` ... | **[]** | The same, through the (TM) mapping. |

The `_uncovered_invented` path (covered sentence) fails in the same way. For example, `We partner with Tom Jones T²<ZWSP>omkins now.`
is True on main and False on the branch. `names_missing` on main's run `Tom Jones T²` now returns `[]`. The full-sentence
`names_missing` still blocks this one (`Tom Jones Tomkins`). On the covered path, though, the sentence goes through without
`_hidden_fact`.

**Fix (additive).** In `_cf_context.fix`, a run that is not deleted should become **one space** whenever a letter follows it
directly or after whitespace, instead of keeping the No/mark characters. Then `Tom²Smith` reads `Tom Smith`, `Sarah² Jones` reads
`Sarah  Jones` (one run), and `Trustpilot² today` still reads `Trustpilot  today`, so L8 stays fixed.

In `_uncovered_invented`, extend each `_CAPS_RUN` match to the end of its whitespace-delimited token before you call `names_missing`,
so that main's truncated run `…T²` is checked as `…T²<ZWSP>omkins`.

Add the rows above as tests. Before closing, rerun the fuzz (or an equivalent) so that the only branch-only passes left are the honest
`Tom Jones` cases.

### New lows (follow-ups, not blocking)

- **L9.** `names_missing("We work with ²Asda today.", EV)` is `[]` on both main and the branch: a leading No character hides the name
  because there is no `\b` between `²` and `A`. It is the same on main, so it is not a regression.
- **S5 and S6 from round 1** stand as follow-ups. **L1, L2 and L5** are still open, as the build note says.
