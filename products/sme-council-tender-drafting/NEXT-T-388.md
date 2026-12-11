# NEXT T-388: handoff

Done on branch `p/sme-council-tender-drafting/T-388`: deploy path (bicep params, workflow, worker settings), launcher and worker capability drop, security gate fixes M1 (jobs through setpriv), L2 (uid validation), L3 (runtime log line, corrected failure mode, smoke step), reviewer fix (identities test updated). See `T-388-build.md`.

Left:
1. Reviewer re-check of the branch, then merge to main.
2. **L1, the parse broker.** The app process is not root but holds effective CAP_SETUID and CAP_SETGID until this lands. Plan: `launch.sh` starts a long-lived parse server as uid 10002 with `--inh-caps=-all --bounding-set=-all --no-new-privs` and an empty environment; the app (10001, no caps, no_new_privs) sends it uploads over a socketpair or unix socket; the server forks one short-lived worker per upload. Needs a small protocol, restart if the server dies, tests, and a check that the app has CapEff/CapBnd 0 and `setresuid(0,0,0)` gives EPERM.
3. Re-gate the deployed config after the first real deploy (T-389), including the smoke step in `HANDOVER.md` section 8. Untested on Azure Container Apps: that the container starts as root with the default capabilities. If not, `launch.sh` exits 127 and the container does not start.
4. Not done: worker network isolation (needs CAP_SYS_ADMIN).
5. Deploying needs Vishal to set `STUDIO_AZURE_APPROVED=yes`.
