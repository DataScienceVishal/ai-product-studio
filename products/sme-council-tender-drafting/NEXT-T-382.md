# NEXT: T-382 tender CI (run ea4f, 2026-12-11T11:22Z)

State: workflow `.github/workflows/sme-council-tender-drafting-ci.yml` on this branch. Reviewer PASS (reviews/T-382-review.md).
First CI run 48768387456 on this branch: infra, frontend, image GREEN; backend FAILED on 1 test of ~13.5k; e2e skipped (needs backend).

## The failure
`tests/test_tender_ingest.py::test_worker_is_not_dumpable_while_it_reads_the_upload`, line 1181:
`assert out["maps_owner"] == 0` got 1001. The runner is non-root (uid 1001); the studio sandbox runs as root, so it passed locally.
The first assertion (`PR_GET_DUMPABLE == 0`, the real control) passed on CI. Its own comment says the owner check is "only
informative as non-root", and here non-root shows `/proc/<pid>` (via the `/proc/self` symlink) is not root-owned on this kernel.

## Fix (do not just delete the assertion)
Replace the owner check with the property the control exists for (T-272 C1): a same-uid process cannot read the worker's memory.
In the probe, after `make_undumpable()`, fork a child (same uid, not an ancestor so ptrace-scope does not matter) that tries
`open(f"/proc/{ppid}/mem", "rb")` and reports PermissionError vs success; assert PermissionError when `os.geteuid() != 0`
(root with CAP_SYS_PTRACE can always read; under root assert only dumpable == 0, as now). Optionally also stat
`/proc/self/mem` (not the dir) for the owner, informative only. Then reviewer re-check of that test, push, and get a full green run
including e2e.

## Then merge
Reviewer suggestions to apply before merge: narrow `on.push.paths` to `products/sme-council-tender-drafting/app/**` + the
workflow file (doc commits otherwise run the 35-min suite); drop the T-382 e2e branch clause after the green run.
Merge with --no-ff to main; watch the main run.
