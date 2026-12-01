# Review: p/sme-council-tender-drafting/T-290 (head 3df095d4)

Task T-290 (T-286 review S28): make `names_in` in `app/backend/app/tender/claimcheck.py` linear.

**Verdict: CHANGES.** The speed-up works and the mutation check passes. But the bar was "byte-identical to the old
`names_in` for every input", and it is not. One deterministic input gives a different result. The full-prefix fallback
is also still quadratic on adversarial input.

## Summary

- `_starts_unit_at(s, pos)` runs `_UNIT_END` on `s[pos-64:pos]`. If the match starts at slice index 0, it rechecks on
  `s[:pos]`. The second loop now uses a `seen` set instead of `any(w in n.split() for n in out)`.
- What I checked and found correct:
  - `$` before a trailing newline: the slice ends where the prefix ends, so `$` behaves the same.
  - `^` at the slice start: handled by the index-0 recheck.
  - A cut inside `\d+`, inside `[\s"'(]*`, inside the `\s+` after a bullet, or right after `-*•`: in every case the
    slice matches at 0 through `^`, so it is rechecked.
  - `seen` gives the same answers as the old split check. `" ".join(words).split() == words`, and single words added
    in loop 2 also go into `seen`.
  - Reordering the three `continue` conditions is safe, because all three are pure.
- One cut position is not covered (C1).

## Evidence

```
$ cd products/sme-council-tender-drafting/app/backend
$ /tmp/claude-0/venv/bin/python -m pytest -q -p no:warnings tests/test_tender_claimcheck_t290.py tests/test_tender_claimcheck_t286.py
..................                                                       [100%]
$ /tmp/claude-0/venv/bin/python -m pytest -q -p no:warnings tests/ -k claimcheck
... all passed (3 xfail, pre-existing)

# mutation check: main's claimcheck.py on the branch's tests, then restored (git status clean afterwards)
$ git show main:.../claimcheck.py > app/tender/claimcheck.py && pytest -q tests/test_tender_claimcheck_t290.py -k linear
FAILED ...test_s28_names_in_linear_on_long_title_case[span0]   (7.25 s against the 1.0 s limit)
FAILED ...[span1]  FAILED ...[span2]  FAILED ...[span3]
# branch timings: 0.012 / 0.008 / 0.004 / 0.026 s for the four timing spans
```

Equivalence probe (`_old_*` imported from the branch's own test file):

```
k  _starts_unit_at(s,len(s))  old   with s = "x\n12)" + " "*k
62 True                       True
63 False                      True     <-- mismatch
64 True                       True

names_in("Our team:\n12)" + " "*63 + "The Halverton depot")
  new ['The Halverton']    old ['Halverton']
names_in("x\n3)" + "\t"*63 + "Tesco")
  new ['Tesco']            old []
```

## Critical issues

### C1. The result differs from the old code when `)` sits exactly at the cut (claimcheck.py, `_starts_unit_at`, about lines 253-261)

When `s[pos-64]` is the `)` of a numbered bullet (`12)`) and the other 63 characters are spaces or tabs with no newline,
the slice is `)` + 63 blanks:

- `^` at index 0 cannot go on, because `)` is not in `[\s"'(]`, it is not a bullet mark, and `\d+` needs a digit
  before it.
- No later position has an anchor (`.`, `!`, `?` or `\n`).

So `search` returns `None`, and the function returns `False` without the recheck. The full prefix does match, through
`\n` + `12` + `)` + `\s+` + `$`.

The `.` form of the bullet (`12.`) is safe, because `.` is itself an anchor. `)` is the only character that can begin
a match's suffix without being an anchor or matching after `^`. The docstring's exactness argument misses this case.

**Why it matters:**
- The task's bar is exact equivalence.
- The effect goes both ways. "The" stays at the front of a name (a false name to check). A word at a sentence start
  becomes a name (a spurious claim-check flag).
- The input is rare (63 blanks after a list number), but the old behaviour was correct here.

**Why the tests miss it:**
- The randomised test joins tokens with spaces and uses a 70-space token.
- The `_starts_unit_at` fuzz samples positions with step 7.
- Neither produces `)` followed by exactly 63 blanks at the cut. I ran 20,000 extra random cases and they did not hit
  it either. Only a hand-built case does.

**Fix (pick one):**
- (a) Minimal: also recheck when the slice starts with `)`. For example, `if m is None: return bool(lo) and
  s[lo] == ")" and _starts_unit(s[:pos])`. This makes the fallback cost in C2 slightly worse.
- (b) Better, because it also fixes C2: don't use a fixed 64-character tail. Walk back from `pos` over the maximal run
  of characters the pattern can consume, `[\s"'()\d.!?*•-]`, to its start `j`. Then call
  `_UNIT_END.search(s, j, pos)`. With the `pos`/`endpos` form, `^` matches only when `j == 0` and `$` sees `pos` as
  the end, so the result is exact with no fallback. The runs before different words don't overlap, because each ends
  at a letter, so the total work is linear.

Either way, add deterministic regression cases: `"x\n12)" + " "*63 + "The Halverton depot"` and `"x\n3)" + "\t"*63 +
"Tesco"`. Also add a `_starts_unit_at` test over every `pos`, not every seventh.

## Suggestions

- **S1. The fallback is still quadratic on adversarial input** (`_starts_unit_at`, the `_starts_unit(s[:pos])` branch).
  Every distinct capitalised word preceded by 64 or more blanks triggers a full-prefix `re.search`, at O(n) per word.
  Measured with `"Q<abc> x" + " "*64` repeated, all distinct words:
  - 17.5 KB: 0.038 s (249 rechecks)
  - 52.5 KB: 0.372 s (749 rechecks)
  - 105 KB: 1.33 s (1,499 rechecks)

  This is far better than main (7.2 s at 48 KB on the S28 shape), but it does not meet "linear" in the task title.
  Fix (b) above removes it. If you keep the fixed tail, add a timing test with this shape.
- **S2.** The comment `a slice, not search(s, lo, pos): there ^ never matches at lo` is correct. It is also the reason
  the `search(s, j, pos)` form in fix (b) is exact once `j` is the start of the consumable run. Worth saying in the
  docstring.
- **S3.** The timing tests take the best of three runs under 1.0 s. The margin is fine (about 40x headroom on the
  branch), and the mutation check shows they catch the regression.

## Checklist

- Correctness: CHANGES (C1).
- Security: no new surface. The code is a pure function, with no I/O, user-controlled regex or deserialisation. The
  remaining DoS risk is S1.
- Performance: the main S28 shapes are now linear and fast. The adversarial fallback is still quadratic (S1).
- Maintainability: names and comments are clear and match the file's style and line length. The tests check behaviour
  against the old implementation, which is the right approach, but the fuzz misses the edge case.
