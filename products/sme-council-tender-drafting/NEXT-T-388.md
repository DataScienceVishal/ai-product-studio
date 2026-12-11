# NEXT T-388: follow-up (security gate L1)

Done: everything in `T-388-build.md`, including the gate fixes M1, L2, L3.

Left: **L1, the parse broker.** The app (uvicorn, uid 10001) holds effective CAP_SETUID and CAP_SETGID only so it can start the parse worker as uid 10002. Preferred fix: `launch.sh` starts a long-lived parse server as 10002 with `--inh-caps=-all --bounding-set=-all --no-new-privs` and an empty environment, and the app (10001, no capabilities, no_new_privs) sends it uploads over a socketpair or unix socket; the server forks one short-lived worker per upload as today. Needs: a small protocol (kind, limits, upload bytes in; the same JSON out), tenant and slot limits kept in the app, the server restarted by the launcher if it dies, tests, and a local check that the app process has all-zero capabilities. Not started because it is more than 15 minutes.

Verify when done: app process CapEff/CapBnd 0, `setresuid(0,0,0)` in the app gives EPERM, a text upload still parses, the log line shows `parse_worker_uid=10002`.
