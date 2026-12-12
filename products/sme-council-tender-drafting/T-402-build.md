# T-402 build note: soft and hard sign-up caps (starter R19 / T-389 L4)

Branch `p/sme-council-tender-drafting/T-402` (not merged).

Changed
- `config.py`: `new_trials_per_day` (200) is now a soft cap; new `new_trials_hard_per_day` (2000). Startup refuses hard < soft. Env: `NEW_TRIALS_PER_DAY`, `NEW_TRIALS_HARD_PER_DAY`.
- `routes/auth.py`: one count query serves both checks. At or past hard: `429 signups_paused` as before. At or past soft: sign-up succeeds and one WARNING "sign-ups over soft daily cap" (extra `signups_today`, `soft_cap`; no email or IP) per UTC day per process. Several replicas may each log once.
- `tests/test_hardening.py`: old cap test now sets soft=hard=2 (429); new tests for soft=1/hard=3 (201s, one warning for two over-soft sign-ups, 429 at hard), no email/IP in the warning, and hard < soft refused.
- Docs: `SECURITY.md` R19 "Fixed by T-402"; `README.md` config table. HANDOVER.md and DOD.md do not mention the cap. `_starter` untouched.

Tests: full backend suite (13,704 collected), Postgres 16 local: all passed, no failures (project's `addopts = -q` plus `-q` hid the summary line; I saw the all-dots progress and no FAILURES section; the 4 new/changed tests re-run alone: 3 selected passed, plus the hard-cap test). Ruff is not installed in the project (no config); not run.
