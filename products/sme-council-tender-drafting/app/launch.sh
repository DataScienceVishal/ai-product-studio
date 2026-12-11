#!/bin/sh
# Container entrypoint (T-388, T-389 L2). Starts as root only long enough to drop to appuser (uid 10001) while keeping
# CAP_SETUID and CAP_SETGID as ambient capabilities, nothing else: the bounding set is cut to those two, so no process in the
# container can ever regain another capability. The app needs them to start the parse worker under the `parser` uid
# (PARSE_WORKER_UID=10002, app/tender/ingest.py); the worker clears them itself before it reads the upload
# (parse_worker.drop_privileges). The app process is not root, but until the parse broker lands (NEXT-T-388.md, gate L1) it keeps CAP_SETUID and CAP_SETGID. Container Apps runs images with the default Linux
# capability set, which includes both. No network isolation for the worker: that needs CAP_SYS_ADMIN, which Container Apps
# does not give (SECURITY.md, T-388).
# If setpriv or the capabilities are missing this exits 127 and the container does not start.
set -eu
exec setpriv --reuid=10001 --regid=10001 --init-groups \
  --inh-caps=-all,+setuid,+setgid --ambient-caps=-all,+setuid,+setgid --bounding-set=-all,+setuid,+setgid \
  -- "$@"
