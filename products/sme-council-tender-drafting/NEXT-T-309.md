# NEXT for T-309 (run b701 handoff, 2026-12-03)

Branch head a1d7a981 = fix round 2 (closed allowlists) + 2b (row-key pairing). This is the LAST attempt: if reviewer re-check 2 finds any invented claim that blocks on main and exports here, drop T-309 (DECISIONS 2026-12-03 run b701).

Done this run:
- Harness (before round 2, at 76734525): 0 invented flips; recorded 11 rows flipped, all honest FY rows, hand-checked.
- Full suite at 76734525: 8780 pass / 1 skip / 46 xfail / 0 fail.
- Security re-check 1 PASS (reviews/T-309-security.md); L1/I1 lows go to T-311.
- Reviewer re-check 1 CHANGES (49 leaks); round 2 + 2b: probe-rc1 0 must-block flips, probe 0 must-block flips (111/297 fixed); claimcheck tests green.

Left, in order:
1. Reviewer re-check 2 on a1d7a981 with a NEW adversarial batch (allowlisted-title phrases plus hidden qualifiers in cells, lookalikes, row-key partial names, alias tails).
2. eval/harness_t293c/run.sh (PY=/tmp/v13/bin/python, ~5 min): 0 invented flips; hand-judge '?' rows.
3. Full suite on the exact merged tree (pytest addopts already has -q: don't add -q or the summary line is hidden; use -rA-free plain `pytest -n 6`).
4. Merge to main only on reviewer PASS + green suite + harness 0 invented.

Env (fresh container): `uv venv -p 3.13 /tmp/v13 && uv pip install -p /tmp/v13/bin/python -r app/backend/requirements-dev.txt pytest-xdist`; `service postgresql start`; role studio/studio superuser, db starter_test.
