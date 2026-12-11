# NEXT T-375
Done: fix, tests, probes (see T-375-build.md). Left: lead runs the full backend suite and the reviewer gate. Verify: from app/backend, `/tmp/v13/bin/python -m pytest -q -p no:warnings tests/test_tender_trendclaims*.py tests/test_tender_claimcheck*.py`.
Open: l12/l14 SB2 twins still fail closed; v02/v03 ("staff being no exception", "staff being recruited") untouched.
