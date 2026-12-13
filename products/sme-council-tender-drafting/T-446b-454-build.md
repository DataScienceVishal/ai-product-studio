# T-446 backend items + T-454 build (run 75cf)

Branch `p/sme-council-tender-drafting/T-446b`.

## T-446 backend (reviews/T-440-review.md S1-S3)
- `runner.py` AppError path records `usage` alone (every billed call of the attempt); if `error.task_tokens` is higher in either
  figure it logs `ai task error tokens above billed usage` with the two counts (no text). Comment now says draft task_tokens
  include earlier drafts of the attempt.
- Two tests in `test_tender_ai.py` (higher handler tally -> usage recorded + one warning; equal -> no warning).
- Dropped the redundant `> 14` assert in `test_tender_extract.py`.

## T-454 (reviews/T-449b-review.md lows)
- The trial-pool warning moved out of the Settings validator into `config.log_startup_warnings()`, called by `create_app` right
  after `setup_logging()`, so it uses the JSON/redacting formatter. Tests updated; a source-order test pins the call order.
- `e2e.sh`: a newline in `E2E_API_EXTRA_ENV` is refused (read -a dropped the rest); the refusal names the word number, never
  the word (it may hold a secret). Checked on 6 inputs, `bash -n` clean.
- Renamed the over-claiming test to `test_no_warning_when_the_default_or_an_explicit_value_fits_the_pool`.
- T-449b-build.md numbers refreshed.
