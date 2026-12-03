# T-308 security review: stance deny test (`_stk_*`), cap max(3, 50%)

Reviewer: security. Branch `p/sme-council-tender-drafting/T-308`, diff `git diff origin/main...HEAD`. Code not changed by this review.
Probe scripts (scratch, not committed): `t308_time.py`, `t308_probe.py`, run from `app/backend` with `PYTHONPATH=.` after `bash scripts/test-env.sh`.

## Verdict: CHANGES

The regexes are safe, there is no new logging and no secrets, and the cap is enforced on the server. But Unicode look-alike letters
get an invented fact past the new closed deny test, and it exports as a non-blocking `opinion`. That needs a small fail-closed fix
before merge.

## Findings, ranked

### M1 (Medium): homoglyph, fullwidth and styled-letter bypass of the deny list and `_STK_SELF`
`_stk_free` (claimcheck.py:3072) compares words with `casefold()` against ASCII deny sets. It never normalises or limits the script.
`_STK_TOK` (3069) uses `[^\W\d_]+`, so any Unicode letter counts as a word. Letters that look like Latin ones therefore dodge
every deny word, and they also dodge the `_STK_SELF` "our/we" rule (3067). Results from `apply_rules(s, [], {}, set())` and the same call
with a model `opinion/unsupported` item (both give `opinion`, not blocking):

| Input (rendered) | Trick | Result |
|---|---|---|
| `We aim to еmрlоy lосаl staff.` | Cyrillic е р о с а | LEAK, opinion (the ASCII version blocks as unchecked) |
| `We aim to ｅｍｐｌｏｙ ｌｏｃａｌ staff.` | fullwidth lowercase | LEAK |
| `We think оur supervisors are kind.` | Cyrillic о defeats `_STK_SELF` | LEAK (ASCII blocks) |
| `We aim to hıre carers.` | dotless ı | LEAK |
| `We aim to keep twο teams.` | Greek omicron | LEAK |
| `We aim to keep ᴀᴄᴍᴇ happy.` / math-bold `𝐚𝐜𝐦𝐞` | small caps / U+1D41A.. (gets past the capital check) | LEAK |
| `We log every complaint within 1 working day [E-4]. We aim to еmрlоy lосаl staff. We aim to rесruit vеttеd staff. We aim to hirе insurеd staff.` | full draft: 1 supported + 3 homoglyph sentences | exports: `supported, opinion, opinion, opinion` |

Threat: a prompt-injected tender or evidence document steers the drafting model, or a member account writes the text. The signer sees
ordinary English in the opinion list, while the checker never tested the facts in it ("employ local staff", "recruit vetted staff",
"insured"). That defeats the product's core promise. The likelihood is low and the impact is high.
**Fix (fail closed, about 3 lines):** at the top of `_stk_free`, map `’`→`'`, then `return False` unless `s.isascii()`. Do the same in
`_fact_free_shapes` and `_gap_frame_shapes` for defence in depth (I could not show a leak through the old shape path, but it has the same
casefold design). The only cost is a false block on accented words like "café", which the existing path still handles. If non-ASCII
support is wanted later, use NFKC plus a confusables skeleton (UTS #39), not NFKC alone: NFKC fixes fullwidth and math letters
but not Cyrillic or Greek. Add the rows above as must-block tests.

### L1 (Low): NBSP and other Unicode spaces dodge `_STK_PHRASE`
`_STK_PHRASE` (3059) uses literal spaces. `We aim to arrive on time.` blocks (unchecked), but `We aim to arrive on time.` exports as
`opinion` ("time" is not in `_STK_TIME`). I tried the other phrases with NBSP (`round the clock`, `above and beyond`, `number one`) and they still
block, because a word in each phrase is denied on its own. `on time` and `believe in` are the phrases that depend on the
regex alone. (`We believe in ...` still blocks, because `_STK_STANCE` then fails.)
**Fix:** `s = " ".join(s.split())` before any regex in `_stk_free`, so every Unicode space becomes one ASCII space. Also add `time` to the deny
set, or rely on the M1 ASCII gate, which refuses NBSP outright.

### L2 (Low, design, widened by this task): opinions are visible but not individually acknowledged
- Visible: yes. `coverage` lists every `opinion` claim with its sentence (routes/tender.py:652-677). The UI shows them in the card
  "Opinion sentences, not evidence-checked" (frontend/src/pages/tender.tsx:828-834) and highlights them amber in the draft view (594, 709).
  React escapes the text, so there is no XSS.
- Must-tick: no. Sign-off needs one tick on the fixed responsibility statement (tender.tsx:871; `SignoffIn`). There is no
  acknowledgement per opinion and no server-side record of which opinions the signer saw. The statement (gate.py:15) does not mention
  opinions.
- Server-side cap: yes. The cap is applied in `apply_rules` at check time (3213, 3299). The verdict is stored only by `check_draft`
  (claimcheck.py:3391). No route lets a client write `verdict` or `decided_by`. The gate accepts `opinion` only when `decided_by == "rule"`
  (gate.py:118), and export re-runs the gate (export.py:93). So the UI cannot raise the cap, and a model-set `opinion` alone does not pass.
- Exposure grows: max(1, 25%) became max(3, 50%) per answer. A 4-sentence answer can be 1 cited claim plus 3 unchecked opinions, and
  a 3-sentence answer with no cited claim at all exports (the `elif not has_cited and not ff` exemption at 3224; test
  `test_cap_min_three_passes_three_of_three`).
**Fix (separate task, recommended):** put the opinion claim ids or sentences in the sign-off digest and require an
`acknowledge_opinions` count or hash in `SignoffIn` that matches on the server. Alternatively, add a sentence about opinions to the
statement text (`STATEMENT_VERSION` v2).

### I1 (Info): quadratic gap pre-check runs before the length bound
In `_stk_free(gap=True)`, `re.search(r"\[NEEDS FIRM INPUT:[^\]]*\]\s*[.!]?\s*$", ...)` and `_GAP_MARKER.findall` run before the
`len(sentence) > 400` guard (3080). Input of repeated `[NEEDS FIRM INPUT:` with no `]`: 50k chars 58 ms, 100k 215 ms, 200k 857 ms
(quadratic). Draft bodies are capped at 30,000 chars (routes/tender.py:453), so the worst case is about 20 ms per sentence. Not
exploitable, but move the length check to the first line.

### I2 (Info, for the semantic reviewer): deny-list gaps seen in passing
`We aim to keep tens of sites tidy.` and `We aim to be the seventh choice.` export as opinion. `tens` and ordinals past `sixth` are not
denied.

## Checked and clear (evidence)

**(1) ReDoS.** All six new patterns (`_STK_PHRASE`, `_STK_STANCE`, `_STK_EPISTEMIC`, `_STK_SELF`, `_STK_GAP_FRAME`, `_STK_TOK`) were run with
search, match, findall and fullmatch on 12 adversarial 50k-char inputs (`a`*N, `a `*N, `the a a ... is`, `we also also ...`, `a'`*N,
mixed `’`, NBSP, ZWSP, `[`*N, repeated markers, `is is ...`). None took more than 50 ms. `_STK_GAP_FRAME.fullmatch` on 20k `is` tokens: 0.0 ms,
and a search over 1,500 repeated frames: 3.4 ms. The lazy `[a-z' ]{2,60}?` is bounded. `_stk_free` on every input: at most 0.2 ms (the 400-char
guard), except I1. `_fact_free` on a 400-char worst case: 1.4 ms. Full `apply_rules` on a 51k-char draft: 0.72 s.

**(3) Unicode, refused correctly.** These all block: zero-width space, ZWJ, soft hyphen, combining acute, variation selector,
RTL override, fullwidth digits `２４`, Arabic-Indic `٢`, superscript `²`, Roman numeral `Ⅻ` (all become a non-letter `\S` token),
the ligatures `ﬂeet` and `certiﬁed`, Cyrillic capitals `АCME` and Turkish `İ` (caught by the capital check), NBSP or thin space before
`our` in an epistemic sentence, and Cyrillic in gap frames (`The оur fleet is [..]`, `The guаrаntее is [..]`, `The іnsurеd sum is [..]`).

**(4) Logging and secrets.** The diff adds no `log.`, `logger` or `print` calls, and the claimcheck module has none. `git diff` grep for
key, secret, token, password, `sk-`, `AKIA` and private-key patterns: no hits. Nothing new reaches logs or the client beyond the
existing opinion list.

## Required before merge
1. M1: ASCII fail-closed gate (or NFKC plus a confusables skeleton) in `_stk_free`, mirrored in both shape functions, with must-block tests
   for the table rows.
2. L1: normalise whitespace at the start of `_stk_free`, and add a test for `on time`.

Recommended follow-up board tasks: L2 (per-opinion acknowledgement at sign-off), I1 (move the length guard first).
