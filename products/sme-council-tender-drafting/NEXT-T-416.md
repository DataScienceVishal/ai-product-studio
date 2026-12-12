# NEXT: T-416 + T-417 (branch p/sme-council-tender-drafting/T-416, 4a0cb6c8)

Built in run c9a0 (T-416-build.md). Not reviewed, not merged.

1. Reviewer gate on the branch diff (api.ts null/non-object error bodies -> ApiError "Something went wrong."; errors.py FIELD_LABELS gains email, password, text, word_limit, name; test_field_labels_t417.py parses api.ts).
2. Re-run the full backend suite with a summary line (`pytest -q -p no:cacheprovider`, ~25 min). The builder counted 12,748 passed / 65 skipped from progress dots with no summary line, while T-414 recorded 13,676 on main. Find out why before merging; the count is not trusted yet.
3. vitest (351), tsc and build were green on the branch.
