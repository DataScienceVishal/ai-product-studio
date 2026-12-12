# T-426 build note: T-402 review follow-ups (L1-L5) and starter port

Branch `p/sme-council-tender-drafting/T-426` (not merged). Code under test: `cd34ff1a96890aa199be52d2ce9343c26942dad0`; the
final commit on top only changes README test counts and this note (docs only). Final tip SHA is in the hand-off message.

Changed
- L1: `routes/auth.py` (tender and starter): module-level `threading.Lock` around the once-a-day check-and-set; the log call is outside the lock, so exactly one WARNING per day per process. Test: 16 threads released by a barrier, one record.
- L2: tender `SECURITY.md` banner and R19 table row mark R19 fixed (T-402).
- L3: tests for next-UTC-day re-warn (memo set to yesterday's midnight, one over-soft sign-up, exactly one warning) and for caps read from `NEW_TRIALS_PER_DAY` / `NEW_TRIALS_HARD_PER_DAY` via `monkeypatch.setenv` + `Settings()` (also hard < soft refused from env).
- L4: tender README config row: hard must be >= soft, `NEW_TRIALS_HARD_PER_DAY=1` all but pauses sign-ups, raising soft above hard fails startup, 0 refused.
- L5: tender README test counts updated to the run below; starter README count updated.
- Port to `products/_starter/backend`: `config.py` (soft `ge=1`, hard `ge=1`, hard >= soft validator), `routes/auth.py` (one count query, locked warning with only `signups_today` and `soft_cap`, 429 at hard cap), `tests/test_hardening.py` (old cap test now soft=hard=2, plus the same new tests as the tender), starter `README.md`, `SECURITY.md` (R19 fixed, T-426), `BRIEF.md` line.

Test evidence (local Postgres 16, Python 3.12, `pytest --junitxml`, serial, both suites run at the same time)
- Tender `app/backend`: junit tests=13707, failures=0, errors=0, skipped=97. Console: `13610 passed, 66 skipped, 31 xfailed, 1 warning in 979.50s`.
- Starter `backend`: junit tests=895, failures=0, errors=0, skipped=1. Console: `894 passed, 1 skipped, 1 warning in 108.22s`.
- xdist was not used (the shared per-run test database).

Risk notes
- The starter change alters the sign-up cap behaviour for every future product copied from it; existing products must take it by their own port (like this one).
- Not run: ruff (not installed), frontend tests (untouched).
