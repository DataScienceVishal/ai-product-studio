# NEXT for T-267 (handoff from run 0f9a, 2026-11-30)

Branch head c4b62cab got reviewer CHANGES (reviews/T-267-review.md). Suite on it: 2551/1/2xf/0.

1. **DONE (fix round 1).** **Medium (ingest.py ~117-125, `_share_with_worker`):** after a successful chown, the chmod(0o600) fails without CAP_FOWNER (worker uid owns the file), the 0644 retry fails too, and the PermissionError escapes the try that maps to parse_failed -> HTTP 500. Fix: drop that chmod (file already 0600), map any failure to parse_failed, add a test.
2. **DONE (fix round 1).** **Medium (fallback):** with the documented caps (CAP_SETUID+CAP_SETGID only) chown always fails, so every parse gets 0644 and S5 adds nothing. Decision (run 0f9a): fail closed: document CAP_CHOWN as required for PARSE_WORKER_UID, and when chown fails return parse_failed instead of widening to 0644. Update SECURITY.md/DESIGN wording. Longer term (new task if wanted): pass the worker an open fd instead of a path.
3. Suite done (2552/1/2xf/0, see reviews/T-267-build.md). TODO: reviewer re-review, then merge on PASS (check merged products/ identical to reviewed tree).

Left from scope: non-PDF citation label ("section N") in frontend/export.
