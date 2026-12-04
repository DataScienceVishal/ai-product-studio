# T-320 security gate: `_negated_completion_vs_full`: PASS

Branch `p/sme-council-tender-drafting/T-320` (head 68cf693f) against `origin/main`. Offline, no model, no database.
Probe: `cd app/backend && PYTHONPATH=. python ../../reviews/T-320-security-probe.py` (loads main's `claimcheck.py` from
`git show origin/main:...` next to the branch module and runs both on the same inputs; about 6 minutes).

## 1. No block -> export path: PASS
- By construction: the only app change is `if _negated_completion_vs_full(...): return False` inside `figures_supported`,
  after the T-302 test and before the cover test. Both call sites use a True result to allow (`apply_rules` rule 3 elif chain,
  `_clause_backed` conjunction), so a new False can only block. The helper only runs regexes and set lookups on `str` and has
  no exception path that a caller could swallow into "supported".
- Side effects checked: a claim that turns `supported` -> `unsupported` here would on main have been either exported or set to
  `unsupported` by a later elif (all later branches set `unsupported`), so the verdict and its attestability do not change.
  `has_cited` (the opinion cap) can only go False, which is stricter. In rule 6 the `ids and inside and not supported -> continue`
  route skips that sentence's further checks, but this already applies to every claim main marks `unsupported`, and the claim
  that remains blocks.
- Measured: 168,168 grid claims (21 subjects incl. "None of the 16", fullwidth and Arabic-Indic digits, "16​";
  26 negation forms incl. curly, zero-width, NBSP, Cyrillic homoglyph; 11 verbs; 4 tails incl. compound clauses; 7 passage/quote
  pairs incl. full, partial and ISO rows).
  **main-blocked -> branch-export flips: 0. Hardness downgrades (main hard `unchecked` -> branch attestable only): 0.**
  9,431 claims newly blocked (intended direction). Fuzz: 4,000 random spans, `figures_supported` True on branch where main is False: **0**.

## 2. ReDoS / superlinear cost: PASS (one low note)
- Regexes: `pre` is bounded `{0,60}?` with `[^.;|\n]`, `(?:\s+\w+){0,2}?` and `{0,4}?` are bounded, and the
  `(?<![\w'’-])` lookbehind pins `\w*n['’]t` to a word start, so each digit gives at most one word scan. No nested
  unbounded quantifiers.
- On 30 KB attacker shapes (digits+spaces, a 30 KB word, repeated negations, repeated "none of", 2,500 distinct figures,
  apostrophe floods, curly + zero-width floods) the helper takes at most **0.060 s**. The `figures_supported` main-vs-branch
  difference is noise (within -0.03 to +0.46 s, re-run -0.06 s on the slowest shape).
- L1 (low, non-blocking): the per-figure loop re-runs `_NM_CELL.findall(source)` for each distinct figure, so cost is
  O(figures x source). With partial cells only (no early True) it scales linearly in span: 15/30/60 KB span x 30 KB source =
  0.79/1.73/3.38 s. Real inputs are bounded (source <= 6 passages x 1,700 chars plus the quote; spans are model claim sentences),
  so the real worst case is well under 1 s. Fix: compute `_NM_CELL.findall(source)` once before the loop.
- Pre-existing, not T-320: main's `figures_supported` already takes 3.3 s ("none of the 16 a b c d" x 30 KB) and 5 s
  (curly + zero-width x 30 KB) on these shapes. Out of scope here. Worth a board task if spans are ever unbounded.

## 3. Unicode tricks: PASS
- 4 main-blocked claims x 8 invisible or space characters (ZWSP, ZWNJ, ZWJ, BOM, soft hyphen, NBSP, RLM, word joiner) x 6
  insertion points = 144 variants: **main-block -> branch-export flips: 0**, and none of them export on either side.
- Coverage note (not a regression): "haven​'t" and "comp​leted" are not recognised by the new regex. Those variants are
  still blocked by the rules main already had (measured above: 0 of 144 export).

## Verdict
**PASS.** The change only adds blocks: 0 flips in 172k+ probes, linear-time regexes, and no unicode regression. Follow-up L1
(compute the cell list once) is optional hardening.
