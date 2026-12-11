# Security re-check: T-382 names_in apostrophe prefix (merged 908fbf23)

Security gate. Scope: `git diff a99f164d 908fbf23 -- app/backend/app/tender/claimcheck.py`, which changes two lines:
- `_CAPS_RUN` (line 114) now allows an optional `[A-Z]['’]` prefix on each word.
- The single-word regex in `names_in` (line 425) allows the same prefix.

I read the reviewer's file `reviews/T-382-namesin-review.md`, including C1 and Re-check 1.

Method:
- Pure-function probes of `names_missing(claim, evidence)` and `names_in(claim)`.
- Base a99f164d runs from a `git worktree`; main runs from the 908fbf23 tree. Both use the same venv, built from `requirements.txt`. No database is needed.
- Probe scripts are in the scratchpad (not committed).

## Verdict: PASS

The claim check now lets some invented names through that base blocked. In every such case, base blocked the name only because it split "O'Brien" into "Brien", and that split also blocked every honest apostrophe name. Each of these cases behaves exactly like the matching name without an apostrophe ("Brien", "Smith"), which base already lets through.

The change adds no new way to bypass the check. The prefix can't be used to drop or swap letters: `X'Smith` against `Smith`, `D'Brien` against `O'Brien`, and a Cyrillic or lower-case prefix are all still flagged, or checked exactly as on base. There is no ReDoS: a 64 KB input takes 25 ms or less on both base and main.

## Probe table (`names_missing` result; `[]` means the name passes)

| # | Claim | Evidence | Base | Main | Note |
|---|---|---|---|---|---|
| 1 | Sarah O'Brien | same | `['Brien']` | `[]` | intended fix |
| 2 | Sarah O’Brien (U+2019) | Sarah O'Brien | `['Brien']` | `[]` | intended fix |
| 3 | Sarah O‘Brien (U+2018) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | not a prefix on main; same as base |
| 4 | Sarah OʼBrien (U+02BC), invented | Sarah Jones and Tom Smith | `[]` | `[]` | name never extracted (ʼ is a letter); pre-existing P1 |
| 5 | Sarah O\`Brien (backtick) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | same |
| 6 | Sarah O'Brien | Sarah Jones and Tom O\`Brien | `[]` | `["Sarah O'Brien"]` | main stricter |
| 7 | Sarah O′Brien (prime U+2032) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | same |
| 8 | Sarah О'Brien (Cyrillic О) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | homoglyph prefix ignored, surname checked |
| 9 | Sarah О'Brien (Cyrillic О) | Sarah Jones and Tom Brien | `[]` | `[]` | same as base (Brien really is in the evidence) |
| 10 | Sarah O'Вrien (Cyrillic В), invented | Sarah Jones | `[]` | `[]` | name invisible; pre-existing P1 |
| 11 | Sarah O'​Brien (ZWSP after the prefix) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | same |
| 12 | Sarah​O'Brien (ZWSP between the names) | Sarah Jones and Tom O'Brien | `['Brien']` | `[]` | parity: control "Sarah​Brien" passes on base; P2 |
| 13 | Sarah O'Brien (NBSP) | Sarah Jones and Tom O'Brien | `['Brien']` | `["Sarah O'Brien"]` | blocked as one run |
| 14 | Mary D'Arcy / Anne L'Estrange / Anne M'Kenzie | first name and surname belong to two different people | blocked | blocked (whole run) | D', L' and M' work like O' |
| 15 | D'Brien | O'Brien | `['Brien']` | `["D'Brien"]` | prefix swap blocked |
| 16 | Sarah o'Brien (lower-case prefix) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | same |
| 17 | Sarah O' Brien (prefix on its own) | Sarah Jones and Tom O'Brien | `['Brien']` | `['Brien']` | same |
| 18 | "Our lead is O' and ..." | Sarah Jones | `[]` | `[]` | nothing extracted, nothing to check |
| 19 | O'D'Arcy | D'Arcy Ltd | `['Arcy']` | `[]` | outer prefix dropped; base drops it too (O'D'Arcy against Arcy Ltd passes on base, row 20) |
| 20 | O'D'Arcy | Arcy Ltd | `[]` | `["D'Arcy"]` | main stricter |
| 21 | Sarah O'Brien | "Thanks to Sarah\nO'Brien leads" | `['Brien']` | `[]` | parity: control "Sarah\nBrien" passes on base; P3 |
| 22 | Sarah O'Brien | table cells \| Sarah \| O'Brien \| | `['Brien']` | `[]` | parity: control \| Sarah \| Brien \| passes on base; P3 |
| 23 | Sarah O'Brien | "We thank Sarah. O'Brien leads" | `['Brien']` | `[]` | parity, P3 |
| 24 | "We are ready. O'Brien leads." | "... Smith leads." | `['Brien']` | `[]` | parity: sentence-initial "Jones" passes on base; P4 |
| 25 | Sarah\nO'Brien (claim split across lines) | Sarah Jones and Tom O'Brien | `['Brien']` | `["Sarah O'Brien"]` | blocked (`\s+` crosses the newline) |
| 26 | \| Lead \| Sarah \| O'Brien \| (claim split across cells) | Sarah Jones and Tom O'Brien | `['Brien']` | `[]` | parity: \| Sarah \| Brien \| passes on base; P2 |
| 27 | Jane Smith-O'Brien | Tom O'Brien and Jane Smith | `['Brien']` | `[]` | parity: "Smith-Jones" passes on base; P2 |
| 28 | X'Smith | Smith | `[]` | `["X'Smith"]` | main stricter |
| 29 | SARAH O'BRIEN | Sarah Jones | `['BRIEN']` | `["SARAH O'BRIEN"]` | blocked |
| 30 | Dr O'Brien | Dr Smith and Tom O'Brien | `['Brien']` | `["Dr O'Brien"]` | review C1, still fixed |
| 31 | 'Plan B'Jones scheme | Plan B scheme with Jones | `[]` | `["Plan B'Jones"]` | a quote mark now glues onto the name: a false block that fails safe |

### ReDoS timing (64 KB inputs; seconds for `_CAPS_RUN.finditer` / `names_in` / `names_missing`)

| Input | Base | Main |
|---|---|---|
| `"A'" * 32768` | 0.0008 / 0.0021 / 0.0045 | 0.0022 / 0.0048 / 0.0071 |
| `"A'Bb " * 13107` | 0.0013 / 0.0045 / 0.0068 | 0.0032 / 0.0062 / 0.0140 |
| `"O'Brien " * 8192` | 0.0015 / 0.0038 / 0.0060 | 0.0008 / 0.0036 / 0.0117 |
| `"A" + "a"*65535` | 0.0015 / 0.0020 / 0.0038 | 0.0015 / 0.0021 / 0.0041 |
| `"Ab " * 21845 + "'"` | 0.0026 / 0.0074 / 0.0168 | 0.0046 / 0.0085 / 0.0191 |
| `"A'A" * 21845` | 0.0011 / 0.0056 / 0.0090 | 0.0018 / 0.0072 / 0.0105 |
| `". O'Brien" * 7281` | 0.0012 / 0.0035 / 0.0056 | 0.0026 / 0.0101 / 0.0121 |
| `"' " * 32767 + "Ab"` | 0.0004 / 0.0098 / 0.0123 | 0.0004 / 0.0086 / 0.0114 |
| mixed names, newlines and pipes, 54 KB | 0.0013 / 0.0034 / 0.0060 | 0.0015 / 0.0056 / 0.0193 |

The time grows linearly with input length. Why the regex can't backtrack badly:
- The prefix must end in an apostrophe, which `[A-Za-z]` and `\s` can never match, so the regex never has two ways to read the same text.
- `_starts_unit_at` still walks back over separate runs of characters, so moving the match start onto the prefix letter does not add work.

## Findings

None. Every case where main passes and base blocked (rows 12, 19, 21 to 24, 26 and 27) is one of two kinds:
- Row 19 drops an outer prefix, and base drops prefixes in the same way.
- Every other row matches a non-apostrophe control that base already lets through.

These are tracked below as pre-existing. Row 24 comes from the new match start: the check now sees "O'Brien" as the first word of the sentence, the same as "Jones", so it skips it.

## Pre-existing (on base too; Low under this re-check's rules)

Each of these lets an invented name through on base and on main.

- **P1. A name with a non-ASCII letter or homoglyph is never extracted.**
  - Examples: "Sarah Núñez" against "Sarah Jones" passes; so do Cyrillic "Вrown" and "OʼBrien" (U+02BC).
  - Cause: `[A-Za-z]` together with `\b`.
  - Exposure: model output, or injected document text, can make an invented person invisible to the gate.
  - Fix: tokenise names with NFKD folding and a Unicode letter class, and flag mixed-script words.
  - Severity: this is the most serious gap in the gate. It is marked Low only because it is pre-existing; worth a board task.
- **P2. A name split by a zero-width space, a hyphen or a table pipe in the claim** is checked word by word. Each word only has to appear somewhere in the evidence. Rows 12, 26 and 27.
- **P3. The evidence-side run test is a substring match on `hay`**, and `hay` drops newlines, cell pipes and full stops. So "Sarah" at the end of one line or cell, followed by a surname at the start of the next, counts as one name. Rows 21 to 23.
- **P4. A one-word name at the start of a sentence, line or bullet is never checked** (T-230 design). Row 24.
- **P5. A false block, not a leak:** a possessive on the evidence side ("O'Brien's", "Tesco's") blocks an honest claim. This is review S1.

## Not tested here

- The export-path callers (`_uncovered_invented`, `fact_triggers`). The reviewer's 200k-string fuzz shows `_CAPS_RUN` on main only adds matches to base (a superset), so those callers can only become stricter.
- The full backend test suite. It needs Postgres, and CI run 48785574560 on 908fbf23 is green.
