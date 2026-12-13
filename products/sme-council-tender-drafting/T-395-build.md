# T-395 build: names_in follow-ups (T-382 review S1, S2; security P1, P5)

Branch `p/sme-council-tender-drafting/T-395` (not merged). Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t395.py` (20 new).

## Changed
1. S1/P5: `names_missing` adds every evidence token with a trailing `'s` removed to the `have` set. "Run by O'Brien's team." and "Tesco's stores" now back the honest name. Curly `'s` already folds to `'s` in `match_tokens`. Claim-side possessive handling untouched.
2. S2/P1: `_CAPS_RUN` and the one-word pattern now use a shared `_NAME_W`: start = any upper-case Latin/Greek/Cyrillic letter (generated from U+00C0..U+052F plus A-Z), rest = any Unicode letter (`[^\W\d_]`), optional `X'` prefix with ' U+2019 or U+02BC. New `_fold_names` (NFKC, drop Cf format characters, U+02BC to ') runs on the claim inside `names_in` and on the evidence inside `names_missing`. U+2019 is left as written so reported names are unchanged; `match_tokens` folds it. Accents are stripped by `match_tokens` on both sides, so "Zoë Núñez" is backed by "Zoe Nunez" (as before for already-extracted names).
3. Homoglyphs: no per-name folding exists in claimcheck (`_HOMOGLYPH`/`_fold_text` is only for cue scans and must not export). A name with a Cyrillic letter in a Latin name is now extracted as a name and yields a different token from the Latin one, so it blocks unless the evidence holds that exact spelling (fail closed). Test: `O'Вrien` blocks even when `O'Brien` is in the evidence.

## Tests added (test_tender_claimcheck_t395.py)
Possessive evidence passes (5 cases); invented name still blocks vs possessive evidence; claim-side possessive unchanged; Unicode names found in own evidence (6); invented Unicode/Cyrillic-mixed/U+02BC names block (4); apostrophe variants unified; homoglyph does not match its Latin twin; accent difference is not a new name.

## Measurement (honest false blocks on existing fixtures)
Backend `tests/test_tender_claimcheck*.py` (`pytest -n 3`, counted from progress dots):
- before (main): 10302 passed, 59 skipped, 30 xfailed, 0 failed
- after: 10322 passed (+20 new), 59 skipped, 30 xfailed, 0 failed
No existing fixture gained a block; widening is kept.

## Full backend suite (`pytest tests -n 3 -q`, local Postgres 16, db starter_test)
13766 passed, 73 skipped, 31 xfailed, 0 failed (from progress dots; no summary line in -q). Head commit: see `git log -1` of the branch (code commit e398f1aa; this note committed after).

## Leftovers (not done)
- P2: hyphen-joined (Smith-O'Brien) and cell-split names (words checked one by one) are unchanged. Format characters (Cf): since round 2 each is read as a SPACE (union with the NFKC reading), so a ZWSP between two names ("Sarah<ZWSP>O'Brien") is two words and passes, and a name glued to a lowercase word by one is still read. A Cf INSIDE one name ("As<SHY>da") still split it: fixed in T-462 (context-aware fold as an extra reading).
- P3: evidence-side run test is a substring of `hay` that drops newlines/pipes/full stops.
- P4: sentence-initial one-word names are never checked (T-230 design).
- Lower-case-only invented names and non-Latin-script-only names (e.g. wholly Cyrillic) starting a word are extracted only if upper-case; wholly CJK names have no case and are not extracted.

## Round 2 (review C1, L4)
- `names_in` now reads two texts and unions the names: (a) raw with every format character (category Cf) replaced by a SPACE, U+02BC as ', and (b) the NFKC form likewise. It never checks fewer names than the raw text gives. "the<ZWSP>Asda", "with<WJ>Asda", "2<ZWSP>Asda" and "x(TM)Asda" are checked again; "Sarah<ZWSP>O'Brien" is two words and passes against "Sarah O'Brien". The evidence side still deletes format characters (an honest name hidden by one is found).
- L4: U+2018 added to the apostrophe prefix class.
- Tests added (6, in test_tender_claimcheck_t395.py): the 4 glued-name probes, the ZWSP-between-names case, U+2018.
- Results: t395 + t382 files 36 passed. Full backend suite (`pytest tests -n 3 -q`, counted from dots): 13772 passed, 73 skipped, 31 xfailed, 0 failed (the claimcheck files are part of it; no failures there).
