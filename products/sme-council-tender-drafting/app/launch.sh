#!/bin/sh
# Container entrypoint (T-388, T-389 L2, T-403 L1). Starts as root only to set things up, then NO process keeps a capability.
#  1. The parse broker (app/tender/parse_broker.py) starts as uid/gid 10002 `parser` with an empty environment (no AI key, no
#     database URL), no capabilities, an empty bounding set and no_new_privs. A tiny sh loop (also uid 10002, no caps)
#     restarts it if it dies. It listens on a unix socket in /run/tender-parse (owned 10002:10001, mode 2750; the socket is
#     0660 with group 10001) and starts one parse worker per request, passing the upload as an inherited descriptor.
#  2. The app is exec'd as uid/gid 10001 `appuser` with no capabilities, an empty bounding set and no_new_privs: it can no
#     longer become root or any other uid. It reaches the broker through PARSE_BROKER_SOCKET; the broker serves only uid 10001.
# Container Apps runs images with the default capability set, which includes everything setpriv needs here (CAP_SETUID,
# CAP_SETGID, CAP_SETPCAP, CAP_CHOWN and CAP_DAC_OVERRIDE are only used by this root script). No network isolation for the
# worker: that needs CAP_SYS_ADMIN, which Container Apps does not give (SECURITY.md, T-388).
# Fail closed: if setpriv or the capabilities are missing, or the broker does not come up, this exits non-zero and the
# container does not start.
set -eu
APP_UID=10001
PARSER_UID=10002
DIR="${TENDER_PARSE_DIR:-/run/tender-parse}"  # overridable for tests only
SOCK="$DIR/parse.sock"
PY="$(command -v python3 || command -v python)"
BROKER="${TENDER_PARSE_BROKER:-/app/app/tender/parse_broker.py}"
NOCAPS="--reuid=$PARSER_UID --regid=$PARSER_UID --clear-groups --inh-caps=-all --bounding-set=-all --no-new-privs"

rm -rf "$DIR"
mkdir "$DIR"
chown "$PARSER_UID:$APP_UID" "$DIR"
chmod 2750 "$DIR"

# Prove the unprivileged setup works before anything is started in the background.
env -i setpriv $NOCAPS -- "$PY" -I -c 'pass'

env -i PATH=/usr/local/bin:/usr/bin:/bin setpriv $NOCAPS -- \
  sh -c 'while :; do "$0" -I "$1" "$2" "$3"; sleep 1; done' "$PY" "$BROKER" "$SOCK" "$APP_UID" >/dev/null 2>&1 &

i=0
while [ ! -S "$SOCK" ]; do
  i=$((i + 1))
  if [ "$i" -gt 100 ]; then echo "launch.sh: the parse broker did not start" >&2; exit 1; fi
  sleep 0.1
done

export PARSE_BROKER_SOCKET="$SOCK" PARSE_WORKER_UID="$PARSER_UID" PARSE_WORKER_GID="$PARSER_UID"
exec setpriv --reuid=$APP_UID --regid=$APP_UID --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs -- "$@"
