# NEXT T-414 (run e0f4)

Branch `p/sme-council-tender-drafting/T-414` (044a5082): errors.py strips pydantic's "Value error, " prefix on value_error;
frontend fieldLabel uses Object.hasOwn. Tests: test_auth.py::test_validator_messages_have_no_pydantic_prefix, vitest "fieldLabel (T-414)".
Checked: vitest 350/350, tsc, build, test_auth.py green. Reviewer and full backend suite were started in run e0f4.
If this note is still here, the run ended before merge: check reviews/T-414-review.md, re-run the full backend suite on the branch, then merge.
