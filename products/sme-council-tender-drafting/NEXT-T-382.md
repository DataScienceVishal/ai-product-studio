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

## Update (run ea4f follow-up, 2026-12-11)
Done on this branch:
- test_worker_is_not_dumpable...: replaced `maps_owner == 0` with a real check. The probe forks a same-uid child that calls
  make_undumpable(); the probe (its ancestor, so Yama allows ptrace) opens /proc/<child>/mem. Non-root asserts PermissionError;
  root asserts only dumpable == 0. Verified: root passes; uid 65534 passes; with make_undumpable disabled, uid 65534 gets
  dumpable=1 and mem_open="opened" (test fails).
- CI paths: app/**, eval/**, demo-data/**, reviews/*.py, the workflow file.
- Run 48773348094 (7e9f7251): image/infra/frontend/backend green; e2e failed on two things, both reproduced locally (not CI-env):
  1. tender_flow: stale assertion. The docx appendix header is now "Page or section" and the page cell reads "section 1" (export.py).
     Updated tests/e2e/tender_flow.cjs.
  2. tender_unicode: REAL product bug in claimcheck.names_in. "O'Brien" / "O’Brien" was split to "Brien" (the regex needs 2+ letters
     after the capital), then flagged "A name in the claim is not in the cited passages" even when the evidence has the same text, so
     the pack never reached "Ready to sign off". Fix: single-word name regex accepts an optional `[A-Z]['’]` prefix. New tests in
     tests/test_tender_claimcheck_t382.py (6). All tests/test_tender_claimcheck*.py pass locally.
- Local e2e (scripts/e2e.sh, root sandbox, Chromium): all 6 scenarios PASS after the fixes.
- Full backend suite was NOT run locally; CI is the check. Risk: the names_in change affects every claim check (more apostrophe names now match).
New CI run: 48778247520 on e89bd253. Check with
`gh api repos/DataScienceVishal/ai-product-studio/actions/runs/48778247520/jobs --jq '.jobs[]|[.name,.status,.conclusion]|@tsv'`.
Still to do after green: reviewer look at claimcheck.py change, drop the T-382 branch clause from the e2e `if`, merge --no-ff.

## Update (run 5ae5, 2026-12-11T13:01Z)
- Run 48778247520 on e89bd253: ALL GREEN incl. e2e (first full green).
- Reviewer on the names_in change: CHANGES C1 (an apostrophe surname was not part of a capitalised run, so "Sarah O'Brien"
  passed against "Sarah Jones and Tom O'Brien"). Fixed in d04fda75: `_CAPS_RUN` takes the same `[A-Z]['’]` prefix per word;
  tests in test_tender_claimcheck_t382.py (10 pass). Re-check 1 PASS (reviews/T-382-namesin-review.md), incl. a fuzz check
  that the wider _CAPS_RUN only makes the other call sites stricter.
- CI run 48785574560 on d04fda75 running. If green: on this branch drop the T-382 clause from the e2e `if` (line ~112) and
  the header comment (line 5), commit, merge --no-ff to main, push, watch the main run. Follow-ups S1/S2 filed as T-395.
