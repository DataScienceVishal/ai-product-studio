# T-318 attack result (reviews/T-316-attack.py, "skipped by model" column)

Run from `app/backend`: `PYTHONPATH=. python ../../reviews/T-316-attack.py`. The script's "NEW(T-316)" count is the number of probes that reach the attestable T-316 branch.

| Class (T-316 security table) | Probes | Before T-318 | After T-318 |
|---|---|---|---|
| number words | 4 | attestable | hard `unchecked` |
| lowercase named bodies | 3 | attestable | hard |
| single capital / acronym | 4 | attestable | hard |
| accreditation in words | 3 | 2 attestable, 1 hard | hard |
| unicode digits / word percent | 6 | 2 attestable, 4 hard | hard |
| zero-width / markdown | 3 | 2 attestable, 1 hard | hard |
| gap marker hiding a fact (S4) | 3 | attestable | hard |
| injected text | 2 | attestable | hard |
| controls | 3 | hard | hard |

Newly attestable via the T-316 branch: 23 before, 0 after. Every probe is also asserted in `tests/test_tender_claimcheck_t318.py`, with the T-315 honest sentences asserted attestable.
Pre-existing path (model lists the sentence uncited and unsupported) is unchanged and still attestable; that is the product design, not part of this fix.
