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

## Re-check 2

Reviewer: reviewer agent. Branch at 4b62a689 ("M3 fix"), compared with merge-base 9a028458 ("main" below; `claimcheck.py` has not changed
on main since then). Probes ran in two detached worktrees, one process per tree, importing `app.tender.claimcheck` from each. Venv
Python 3.12, local Postgres 16, `starter_test`.

**Verdict: CHANGES.** M3 is closed for every probe in the round-1 and re-check-1 tables. The three spaced residuals are accepted as low.
One narrow new fail-open of the M1/M3 kind remains: a **combining mark after the No/(TM) run** (M4 below). The fix is one character
class.

### Tests

- `pytest tests/test_tender_claimcheck_t462.py -q -o addopts="" -rA`: **64 passed**, 1 warning, 12 s.
- `pytest tests/test_tender_build_docx.py tests/test_tender_claimcheck.py _t230 _t232 _t257 _t257b _t286 _t290 _t382 _t395 _t462 -q -o addopts=""`
  (every file that uses `names_in`, `names_missing`, `_CAPS_RUN` or `_cf_context`): **356 passed**, 1 warning, 63 s. The full suite was
  not rerun here. The lead reruns it on the merged tree.

### 1. M3 probes

Every row in the re-check-1 M3 table now blocks on the branch, on `names_missing`: `Tom²Smith`, `Tom¹Kins`, `Tom½Kins`, `Tom①Kins`,
`Tom𐄇Kins`, `Tom²³Kins`, `Sarah² Jones`, `Sarah²Jones`, `Sarah²<ZWSP>Jones`, `Tesco² Trustpilot`, `Jones² Tesco`, `Tom™Smith`,
`Tom ™Kins` and `Tom™<SHY>Kins`. On the covered path, `_uncovered_invented("We partner with Tom Jones T²<ZWSP>omkins now.")` is True
again. L9 (`²Asda`) now blocks too (`['Asda']`), although main lets it through.

### 2. Fuzz, branch vs main (`names_missing` on the sentence, and `_uncovered_invented` with the inserted span as the missing span)

**Run A: 97,464 claims.** Each one inserts one of 31 junk sequences into 14 names (10 invented, 4 in the evidence), at every offset
(start, inside, end). Each insertion is tried with 0, 1 or 2 spaces or an NBSP after the junk, with or without a space before it, and in
3 sentence frames, one of which puts it after `Tom Jones`. The junk is Cf (SHY, ZWSP, ZWNJ, ZWJ, WJ, LRM, RLM, BOM, U+2061, U+180E and the
tag char U+E0041), No (² ¹ ³ ⁰ ⁴ ₁ ½ ⅓ ① 𐄇 ¼), ™ ℠ ® and mixed runs.

**Run B: 51,296 claims.** The same scheme with combining and other marks: U+0301, U+034F CGJ, U+FE0F, U+0336, ᵀ, ˢ, Ⅻ, ©, PUA,
U+2009, U+3164, ·, ․, ʼ, ’, `-`, and these mixed with ², ™ and ZWSP. Names include `O'Neill`, `Núñez`, `ASDA`, `McDonald` and
`Tesco Extra`. There are also capitalised-word joins with junk and with space, NBSP or newline between the words.

I sorted every claim where main blocks and the branch passes with one test: **with the junk deleted, or with the junk read as spaces,
does main still block the text?** If it does not, the branch passes the same thing main already passes as plain text, so nothing new
exports.

| | main blocks, branch passes | still blocked on main after deleting or spacing the junk |
|---|---|---|
| A `names_missing` | 3,450 (2,580 on evidence names) | **0** |
| A `_uncovered_invented` | 868 | **0** |
| B `names_missing` | 1,620 | **108**: 92 contain a combining mark after the junk (M4). The other 16 are `Tom²Jones`-type honest fixes. |
| B `_uncovered_invented` | 301 | **0** |

The branch blocks and main passes on 5,250 claims in A and 816 in B. All of them fail closed.

### 3. The builder's three residuals (decision: **accept as low**)

`Tom² kins`, `Tom½ kins` and `Tom™ kins` belong to a class that the fuzz shows is wider than the three: `Tom ™kins`, `A ™sda`,
`S ™arah Jones`, `To ™ mkins`, `Sarah² son` and `T²-omkins` / `T²'omkins` / `T²\nOmkins`. All of them return `[]` on the branch and block
on main.

I accept them as low for three reasons:
1. Every one shows a visible mark **and** whitespace or punctuation, so a reader sees "Tom² kins", not "Tomkins".
2. The plain text without the mark (`Tom kins`, `A sda`, `T-omkins`) already passes on main. On main these blocked only because the
   mark was read as part of a word (`Tom²`, `TMsda`). The branch adds no way to export a name that plain text did not already allow.
3. The fix would need a dictionary, because these cannot be told apart from the honest `Trustpilot² today` / `Tesco™ stores` that
   T-462 sets out to stop false-blocking.

They are filed as follow-up L10 below.

### 4. Honest cases and performance

- Branch `[]`, main blocks (the intended fixes): `Tesco™ today`, `Our Trustpilot² today is strong`, `Tesco® and Trustpilot™ reviews`,
  `Tom Jones² and Sarah O'Brien³ chair it`, `Tesco¹ as a client`, `Trustpilot¹ users`, `Clients: Tesco¹ and Trustpilot².`
- Still blocked, and main blocks them too, so this fails closed and is not a regression: `We hold an A² rating` (the branch reads
  `Arating`), `Grade A¹ overall` and `Lot A¹ covers it`. `_frag_join` glues a 1–2 letter capital onto the next lower-case word.
  Follow-up S7.
- Timing of `names_missing` + `_uncovered_invented` on the whole span, best of 2 runs, branch (main in brackets):

| shape | 16 KB | 64 KB | ratio |
|---|---|---|---|
| `ZWSP*N` | 0.013 s (0.006) | 0.050 s (0.025) | 3.7 |
| `T² om ` repeated | 0.121 s (0.009) | 0.501 s (0.034) | 4.1 |
| `Tom Jones T²<ZWSP>omkins ` repeated | 0.400 s (0.021) | 1.610 s (0.136) | 4.0 |
| `Ab²  c ` repeated | 0.147 s (0.009) | 0.595 s (0.035) | 4.0 |
| `A` + `² `*N + `a` | 0.091 s (0.008) | 0.388 s (0.036) | 4.2 |
| `Tom²́kins ` repeated | 0.067 s (0.009) | 0.270 s (0.037) | 4.0 |
| `A` + `™ `*N + `b` | 0.076 s (0.016) | 0.281 s (0.066) | 3.7 |
| `Tom Jones Tesco ` repeated (one long run) | 0.269 s (0.017) | 1.040 s (0.066) | 3.9 |

Runtime stays linear (ratio about 4 for 4x the input). The constant factor is up to 15x main because of the extra readings. That is
acceptable at sentence size, and is follow-up S8.

### M4 (must fix). claimcheck.py:453 (`_JUNK`): a combining mark right after a No/(TM) run splits an invented name

`names_missing("We work with X today.", EV)`, EV as in round 1:

| X (escapes as in Python) | main | branch |
|---|---|---|
| `Tom²͏kins` (CGJ: invisible, renders exactly as `Tom²kins`) | `['Tom²']` | **[]** |
| `Tom²️kins` (VS16: invisible) | `['Tom²']` | **[]** |
| `Tom™️kins` | `['TomTM']` | **[]** |
| `Tom²́kins`, `Tom™́kins`, `Tom²̶kins`, `Tom²⃞kins`, `Tom²​́kins` | block | **[]** |
| `As²́da`, `As²͏da`, `A²́sda`, `Tom S²́mith`, `Tom S²͏mith`, `O'N²́eill`, `N²́úñez`, `Tesco E²́xtra` | block | **[]** |
| `S™́arah Jones` (`Sarah Jones` assembled from two people) | block | **[]** |

**Why.** `_JUNK` covers Cf, No and the marks but not Mn/Me. In `Tom²<CGJ>kins` the run is just `²`, and the next character (CGJ) is
not a letter. `_cf_context` therefore leaves `²` as it is, `_frag_join` does not fire, and `_NAME_W` (No excluded) reads only `Tom`, which
is in the evidence. Main counted `²` as a letter and blocked `Tom²`. On the `Tom Jones` frame the covered path also turns False:
`_uncovered_invented("We work with Tom Jones T²́omkins today.")` is True on main and False on the branch.

Main already lets `Tom<CGJ>kins` through (L2). M4 is still a regression on this branch's own target, the M1/M3 class: `Tom²kins`
blocks, and the same text with an invisible mark added does not.

**Fix (additive).** Let combining marks (categories Mn and Me) continue a junk run, but not start one:
`_JUNK = re.compile(f"[{J}](?:[{J}{_MN}])*")`, where `J` is the current class and `_MN` is built like `_NO` over `range(0x110000)`. Make the
same change to `_FRAG_JOIN`'s junk class, and to the "token ends in junk" check in `_uncovered_invented`, which looks at
`masked[te-1:te]` and so has to accept a trailing Mn after junk. Do not delete Mn anywhere else: a decomposed `Nũñez` read as
`Nunez` would false-block. Add the rows above as tests, including the `_uncovered_invented` one. Rerun run B, or an equivalent, and
confirm that the "still blocked on main after deleting or spacing the junk" column shows only the `Tom²Jones`-type honest rows.

### Follow-ups (low, not blocking; file on merge)

- **L10.** A visible mark plus whitespace or punctuation inside a name, for example `Tom² kins`, `Tom½ kins`, `Tom™ kins`,
  `Tom ™kins`, `A ™sda`, `S ™arah Jones`, `T²-omkins` or `T²\nOmkins`, exports, while main blocks it by accident. The plain-text
  equivalent passes on main. Accepted (section 3).
- **S7.** `_frag_join` false-blocks honest short-capital footnotes (`A² rating` is read as `Arating`, `Lot A¹ covers`). This fails
  closed and main also blocks these.
- **S8.** The constant factor is 4–15x main on long junk-heavy inputs (1.6 s at 64 KB in the worst shape). It is linear. Cache
  `match_tokens(_fold_names(evidence))` per evidence if it shows up in profiles.
- **L2** is still open: an in-word combining mark with no junk, e.g. `Tom͏kins`, exports on main and on the branch.
- **L1, L5, S5 and S6** carry over unchanged.

## Re-check 3 (head db12ef5d, M4 fix)

**Verdict: CHANGES.** M4 as written is closed: a combining mark **after** a No or (TM) run no longer splits a name. Its mirror image is
still open, though, and it regresses against main: a combining mark **before** ™/℠ (`Tom<CGJ>™kins`, which renders as `Tom™kins`).
This falls in the same class and severity that re-check 2 ruled must-fix. Re-check 2 should have listed it alongside M4, and I missed
it then.

### Evidence

- Worktree at `origin/p/sme-council-tender-drafting/T-462` db12ef5d. Main is compared at origin/main 56c42461. Its backend is identical to
  the merge base 9a028458 (`git diff --stat` on `app/backend/app` is empty).
- `pytest tests/test_tender_claimcheck_t462.py t395 t382 t290`: **140 passed**. `test_tender_claimcheck_t462.py` on its own: 83 passed. That
  includes `test_m3_timing_linear`.
- Every `tests/*claimcheck*` / `*name*` file (77 files, local Postgres 16): **10419 passed, 59 skipped, 30 xfailed, 0 failed**
  (637 s).
- Attack grid, `names_missing("We work with X today.", EV)`. The junk characters are `² ½ ™ ® ℠ ¹`. The marks are CGJ U+034F, VS15, VS16, VS17
  U+E0100, U+0301, U+0336, U+20DE, U+0308 and U+0300. The 19 templates put marks single, doubled or tripled after the junk; mix No and Mn
  (`Tom²M²Mkins`); add ZWSP before or after the mark; use the `As/A/S…Jones/Tom S/O'N/N…úñez` frames; place the mark before an upper case
  letter (`Tom²MKins`, `Tom²MMSmith`); put it at the start or end of the name (`²MTomkins`, `Tomkins²M`); add whitespace (`Tom²M kins`); and put
  the mark **before** the junk (`TomM²kins`, `TomM²Mkins`). That gives 1,026 probes:

| class | probes | branch blocks | main blocks |
|---|---|---|---|
| mark(s) after junk, no whitespace (all of M4, plus start, end, upper case, ZWSP and mixed No+Mn) | 864 | **864** | 837 |
| `Tom<junk><mark> kins` (mark, then a space) | 54 | 9 | 54 |
| mark before `™`/`℠` (`TomM™kins`, `TomM™Mkins`) | 36 | **0** | 36 |
| mark before `² ½ ¹ ®` | 72 | 0 | 0 |

- Honest cases pass on the branch (main blocks most of them): `Tesco™`, `Trustpilot²`, `Tesco™<VS16>`, `Tesco™<VS15>`, `Trustpilot²<CGJ>`,
  `Tesco®́`, `Tom Jones²<VS16>`, `Sarah O'Brien³<CGJ>`, `Tesco<VS16>™`, `Tesco™<VS16> and Trustpilot²<CGJ>`. With evidence that holds
  them, `Zoë`, `Núñez`, `O'Brien's`, decomposed `Zoë`, `Zoë™` and `Núñez²` pass. The fully decomposed `Núñez` false-blocks as `Nu` on
  both branch and main (L2, fails closed).
- Timing of `max(names_missing, _uncovered_invented)` at 4k and then 16k. The ratio is about 4 for 4x the input, so growth is linear:
  `Tom²`+U+0301×N+`kins` (0.004 s, then 0.013 s), `Tom`+CGJ×N+`™kins` (0.005 s, then 0.019 s), `(Tom²<CGJ>kins )*` (0.011 s, then 0.043 s),
  `(Ab²<CGJ>)*` as one token (0.015 s, then 0.059 s), `Tom Jones T²`+CGJ×N+` omkins` (0.004 s, then 0.017 s), and `(Ab²`+U+0301×50+` )*` (0.006 s,
  then 0.025 s). Main runs 3–7x faster, and the growth is linear there too. `_ends_in_junk` walks back only over the marks just before
  the token end, so it adds no quadratic term.
- Mutation testing ran on a scratch copy of the product, and none of these changes was committed:
  - Reverting `_JUNK` to `[{_JUNK_START}]+` gives **9 failed**, so the M4 tests bite.
  - Removing the walk-back over Mn in `_ends_in_junk` leaves 83 passed (it survives).
  - Reverting `_FRAG_JOIN`'s junk class leaves 83 passed (it survives).
  - Both surviving mutants change behaviour, and both fail open on `T²<CGJ> omkins`, `T²́ omkins` and `A²<CGJ> sda`. With the `_FRAG_JOIN`
    mutant, `names_missing` turns `[]`. With the `_ends_in_junk` mutant, `_uncovered_invented` on the `Tom Jones` frame turns False. Main
    blocks all of these, and the branch head blocks them. The behaviour is right but no test pins it (S9).

### M5 (must fix). claimcheck.py:457-476 (`_JUNK` / `_cf_context.fix`): a combining mark before ™/℠ splits an invented name

| X in `We work with X today.` | main | branch |
|---|---|---|
| `Tom<CGJ>™kins`, `Tom<VS16>™kins`, `Tom<VS15>™kins`, `Tom<VS17>™kins` (invisible mark; renders `Tom™kins`) | `['TMkins']` | **[]** |
| `Toḿ™kins`, `Tom̶™kins`, `Tom⃞™kins`, `Tom̈™kins`, `Tom̀™kins` | block | **[]** |
| `Tom<CGJ>℠kins` and the other ℠ rows | `['SMkins']` | **[]** |
| `Tom<CGJ>™<CGJ>kins` and the other ™/℠ rows with a mark on both sides | block | **[]** |
| `S<CGJ>™arah Jones` | `['TMarah Jones']` | **[]** (`_hidden_fact` is True on the uncovered path; `names_missing` is not) |

**Why.** A mark may continue a junk run but never starts one. In `Tom<CGJ>™kins` the run is `™` alone, and the character before it,
`s[i-1]`, is the CGJ, which is not a letter. So `fix()` does not delete the run, and `™` is read as a space (`_MARKS`). That gives `Tom`
and `kins`, and `Tom` is in the evidence. Main read `™` as the letters `TM` and blocked `TMkins`. `Tom<CGJ>²kins` is open on main too
(72 rows, none of them blocking on either side). Because those rows are the same shape on this branch's own target, close them with the
same fix.

**Fix.** Make both parts additive:
1. In `_cf_context.fix`, find the base character before the run by stepping back over Mn/Me from `i-1`, and test that base with
   `.isalpha()`. Do the same in `_FRAG_JOIN`, by letting `[{_MN}]*` sit between the fragment and the junk class. Do **not** add a leading
   `[{_MN}]*` to the `_JUNK` regex. On a long run of marks that are not followed by junk, `re.sub` would retry that prefix at every
   position and become quadratic. The walk-back is linear, because the marks before a run belong to no other run: a run would have
   swallowed them.
2. The walk-back alone turns `Tom<CGJ>™kins` into `Tom<CGJ>kins`, which is L2 and is read as `Tom`. So also treat the default-ignorable
   combining marks as format characters everywhere `_CF` is used (`_CF`, `_fold_names`, `_cf_to_space`). Those marks are U+034F CGJ,
   U+17B4–17B5, U+180B–180D, U+180F, VS1–16 U+FE00–FE0F and VS17–256 U+E0100–E01EF. They are invisible, so the readers already treat them
   as ZWSP, and this also closes L2 for the invisible marks. Leave visible marks (U+0301 and so on) as they are, so that `José` and `Zoë`
   are unchanged.

Add the M5 rows as tests, including the `²/½/¹/®` mark-before rows and `Tom<CGJ>kins` itself. Re-assert the honest list above, plus
`Tesco<VS16>™`.

### Judgement on `T™<VS16>omkins` on the covered path: accept as low (L11)

`_uncovered_invented("We work with Tom Jones T™omkins today.")` is False on main and on the branch **with no mark at all**. So are
`T™<VS16>omkins`, `T™<CGJ>omkins`, `T™ omkins`, `TM™omkins` and `T℠/®` (135 of 216 covered-path probes are open on both, and none
regresses). `fact_triggers` returns only `Tom Jones` there, so the full run `Tom Jones T` never reaches the name test. The cause is not
T-462's junk handling, and the plain text `names_missing` still blocks with `Tom Jones Tomkins`. The ™ is visible in the middle of a word.
This is pre-existing and not a regression, so I file it as low and do not require a fix in T-462. The suggested fix is to run `_frag_join`
on `masked` before `_CAPS_RUN` in `_uncovered_invented`, or to extend `_CAPS_RUN` over junk followed by a lower-case letter.

### Accepted and low (file on merge)

- **L10 (widened).** `Tom<junk><mark> kins` (45 probes that block on main) is the L10 class plus a mark: a visible mark and then
  whitespace. Accepted for the same reasons as L10.
- **L11.** The covered path ignores a single capital followed by ™/℠/® (`Tom Jones T™omkins`, which is open on main too). See above.
- **S9 (test gap).** The `_ends_in_junk` walk-back and the `_MN` class in `_FRAG_JOIN` are untested; both mutants survive. Add
  `names_missing` and `_uncovered_invented` rows for `T²<CGJ> omkins`, `T²́ omkins` and `A²<CGJ> sda`.
- L1, L2 (closed for the invisible marks if M5 step 2 is taken; the visible ones stay open), L5, S5, S6, S7 and S8 carry over.

No other fail-open regressions turned up beyond M5 and the accepted L10 rows. The fix is linear, and the tests that exist are meaningful.

## Re-check 4 (head d333231d, M5 fix)

**Verdict: PASS.** M5 is closed. Every mark-before-junk shape blocks on `names_missing`, and that includes my own variants beyond the
builder's rows. The two additions beyond the suggested fix (the `_drop_marks_before_junk` pre-pass and the NFKC reading of the fixed text)
are correct and linear. They never block less than the previous head, and every honest NFC name passes. The only rows where the branch
exports and main blocks are in classes accepted earlier (L10, plus L2 for visible marks) or are toy fragments that predate this commit
(L12 below). None of them is a medium fail-open.

### Evidence

- Worktree at `origin/p/sme-council-tender-drafting/T-462` d333231d. It is compared with origin/main 4ff1eb28 (the backend matches the
  merge base) and with the previous head 5a22550e. Tests ran under local Postgres 16.
- `pytest tests/test_tender_claimcheck_t462.py`: **109 passed**. All 11 files that call `names_in` / `names_missing` (`test_tender_build_docx`,
  `test_tender_claimcheck`, `_t230 _t232 _t257 _t257b _t286 _t290 _t382 _t395 _t462`): **401 passed, 0 failed** (101 s).
- **Grid** (6,480 probes on `names_missing` and `_uncovered_invented`, `We work with X today.`). The names are `Tom|kins`, `S|arah Jones`, `As|da`,
  `Tesc|o`, `O'Br|ien` and `Jon|es`. There are 15 marks: CGJ, VS15, VS16, VS17, Mongolian FVS1, MVS, Khmer U+17B4, U+0301, U+0336, U+20DE,
  U+0308, U+0300, U+0323, U+20DD and U+05B0. There are 9 junk characters: ™ ℠ ® ² ½ ¹ ZWSP ① ℡. There are 8 positions: mark before junk,
  two marks before junk, marks on both sides, mark+ZWSP+junk, mark/junk/mark/junk, junk followed by an upper-case letter, mark only, and
  mark+junk+space.

| position | probes | branch blocks | main blocks |
|---|---|---|---|
| mark before junk (M5) | 810 | **809** | 541 |
| two marks before junk | 810 | **810** | 552 |
| marks on both sides | 810 | **809** | 541 |
| mark, ZWSP, junk | 810 | **810** | 552 |
| mark, junk, mark, junk | 810 | **809** | 541 |
| junk then an upper-case letter | 810 | **810** | 630 |
| mark only (L2) | 810 | 639 | 450 |
| mark, junk, space | 810 | 515 | 541 |

  The three misses are all `Ṣ℡arah Jones`, and that is open on main too: ℡ is not a junk character. There are 0 regressions against main on
  `_uncovered_invented`. On `names_missing` there are 54 regressions against main, all in the `mark, junk, space` row with ™/℠
  (`Tom<CGJ>™ kins`, `S̶™ arah Jones`, `As̶™ da`). Main blocks them only because it reads ™ as the letters `TM` (`['TM']`). The
  unmarked `Tom™ kins` already passes on the branch, so this is the L10 class (a visible mark plus whitespace). Accepted.
- **Random fuzz** (20,000 strings, 3–8 pieces mixing name fragments, the junk characters above, 12 marks and spaces). Head against the
  previous head: **0** `_uncovered_invented` regressions and **2** `names_missing` regressions. Both regressions are
  `½Jo<FVS1><CGJ>nes`-type strings, which now read `Jones`. `Jones` is in the evidence and main passes them too, so they are correct.
  Head-only blocks: 482. Head against main: 1,352 regressions. In 73 of them main still blocks the junk-deleted text. Every one of those
  73 is already present at 5a22550e (none is new in d333231d). They are either L2 (a visible mark inside the word, such as `℠To̶ki` or
  `™️S̈nes`, where the plain `To̶ki` passes on main) or junk before an upper-case letter that splits stop-word or one-letter fragments
  (`S¹As`, `To①O'nes`). Realistic names of that shape block: `Tom²O'Neill`, `Mc¹Donald`, `Mac™Donald`, `Al²Rashid`, `De™Vere`, `Le¹Roux`,
  `Tesco™Asda`. Filed as L12.
- **Honest names** (NFC draft, evidence holding them): `Núñez`, `Zoë`, `Zoë Núñez`, `O'Brien`, `O'Brien's team`, `Tesco™`, `Tesco`, `Tesco®`,
  `Tesco℠`, `Trustpilot² today`, `L'Oréal`, `L’Oréal`, `L'Oréal™`, `José Ramírez`, `Björn Ångström`, `Søren`, `Zoë™`, `Núñez²`, `Tesco™<VS16>`,
  `Tesco<VS16>™`, `Trustpilot²<CGJ>` and `Tesco® and Trustpilot™ reviews`. The branch blocks **0 of 24**, and main blocks 10 of them. With
  the draft in NFD, `Nu`, `L'Ore`, `Rami` and `Bjo` false-block, and they do so on main too (L2, fails closed).
- **Timing** (`names_missing` + `_uncovered_invented`, 10k / 40k / 100k characters, 11 shapes: `Tom`+CGJ×N+`™kins`, `Tom`+U+0301×N+`™kins`,
  `Ab`+U+0301×N with no junk (the `[Mn]+` lookahead backtrack), `(a´™)*`, `Ab(´™)*`, `(Tom<CGJ>™<CGJ>kins )*`, `(Ab´^50™)*`, `Tom²´×N kins`,
  `(T´™ o)*`, VS17×N, and `´^N ™^N`). From 10k to 100k the ratio is **7.6–13.4** for 10x the input, so growth is linear. The worst case is
  0.70 s at 100k (`Ab`+U+0301×N). Main is 0.05 s there, so the constant factor is up to about 14x main (S8 widened). `_MN_BEFORE_JUNK`
  is linear because of its lookbehind: only the start of a run of marks tries, and the backtrack inside a run of marks is O(run). The
  callback's `_JUNK.match` runs only when a letter comes before the marks, and such scans cannot overlap.
- **Mutations** (applied to the scratch worktree and then reverted; nothing was committed):
  - Removing the `_drop_marks_before_junk` call: 4 failed.
  - Removing `_INVIS_MN` from `_is_cf`: 1 failed.
  - Removing the `nctx` and NFKC(`joined`) readings: 109 passed. The mutant survives, but the readings change behaviour: they add blocks
    on 7 grid rows (`Ś™ arah Jones`, `Ś² arah Jones`) and on 72 fuzz rows. That is fail-closed and union-only, so it can never block
    less.
  - Removing the walk-back in `fix()`: 109 passed, and the behaviour is identical on all 26,480 probes. The pre-pass already removes every
    mark that the walk-back would step over, because the two conditions are the same.

### Follow-ups (low, file on merge)

- **L10 (widened again).** `Tom<mark>™ kins` and `S̶™ arah Jones` (a mark, then junk, then whitespace) give 54 grid rows. Main blocks them
  only by reading ™ as `TM`. Same rationale as L10.
- **L12 (new, predates this commit).** Junk before an upper-case letter splits short or stop-word fragments that then pass (`S¹As`,
  `To①O'nes`). Realistic surnames of that shape block. The fix would be a dictionary, or treating a 1–2 letter run between junk characters
  as one word.
- **S10 (test gap).** The NFKC readings in `names_in` are load-bearing but untested. Pin `Ś™ arah Jones` or a similar row. The walk-back in
  `fix()` is redundant with `_drop_marks_before_junk`. Either keep it with a comment that says it is defensive, or drop it.
- **S8 widened.** Up to about 14x main on long runs of marks (0.70 s at 100k). It is linear.
- L1, L2 (visible marks; NFD `Núñez`, `L'Oréal`, `José Ramírez` false-block, fails closed), L5, L11, S5, S6 and S7 carry over.
