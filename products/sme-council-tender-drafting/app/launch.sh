#!/bin/sh
# Container entrypoint (T-388, T-389 L2, T-403 L1 and fix round 1). Starts as root only to set things up; afterwards the
# app holds NO capability and no process shares a uid with the parse workers except the workers themselves.
#  1. The parse broker (app/tender/parse_broker.py) starts as uid/gid 10003 `parsebroker` with a minimal environment,
#     no_new_privs, and ONLY CAP_SETUID and CAP_SETGID (inheritable, ambient and bounding sets cut to those two; the broker then clears its own ambient set, T-406, so workers start with none): it needs
#     them to start each parse worker as uid/gid 10002 `parser` with no supplementary groups. It never parses a document, it
#     is undumpable (PR_SET_DUMPABLE 0), and a worker (uid 10002, no capabilities) cannot signal, ptrace or pidfd_getfd it.
#     A tiny sh loop, also uid 10003, restarts it if it dies; uid 10002 cannot kill or replace that loop either. The loop logs
#     each exit status (a fixed line, no user content); status 159 = SIGSYS = a seccomp kill = possible compromise (T-430).
#  2. The socket directory /run/tender-parse is created by root, owned 10003:10001, mode 2750 (setgid); the broker creates
#     parse.sock mode 0660 there (group 10001). uid 10002 cannot enter the directory, so it can neither connect, nor
#     unlink, nor replace the socket. The broker serves only SO_PEERCRED uid 10001, and the app checks that the server is
#     uid 10003 (PARSE_BROKER_UID) before it sends an upload.
#  3. The app is exec'd as uid/gid 10001 `appuser` with no capabilities, an empty bounding set and no_new_privs: it cannot
#     become root or any other uid.
# Container Apps runs images with the default capability set, which includes everything setpriv needs here (CAP_SETUID,
# CAP_SETGID, CAP_SETPCAP, CAP_CHOWN and CAP_DAC_OVERRIDE are only used by this root script). No network isolation for the
# worker: that needs CAP_SYS_ADMIN, which Container Apps does not give (SECURITY.md, T-388).
# Fail closed: if setpriv or the capabilities are missing, or the broker does not come up, this exits non-zero and the
# container does not start.
set -eu
APP_UID=10001
PARSER_UID=10002
BROKER_UID=10003
# TENDER_PARSE_DIR is for the tests only. It is root's rm -rf target, so only the production path or a test scratch
# directory under /tmp is accepted.
DIR="${TENDER_PARSE_DIR:-/run/tender-parse}"
case "$DIR" in
  *..*) echo "launch.sh: refusing TENDER_PARSE_DIR=$DIR" >&2; exit 1 ;;
  /run/tender-parse|/tmp/tender-launch-*/run) ;;
  *) echo "launch.sh: refusing TENDER_PARSE_DIR=$DIR" >&2; exit 1 ;;
esac
SOCK="$DIR/parse.sock"
PY="$(command -v python3 || command -v python)"
BROKER="${TENDER_PARSE_BROKER:-/app/app/tender/parse_broker.py}"
BROKER_SETPRIV="--reuid=$BROKER_UID --regid=$BROKER_UID --clear-groups --inh-caps=-all,+setuid,+setgid --ambient-caps=-all,+setuid,+setgid --bounding-set=-all,+setuid,+setgid --no-new-privs"

rm -rf "$DIR"
mkdir "$DIR"
chown "$BROKER_UID:$APP_UID" "$DIR"
chmod 2750 "$DIR"

# Prove the unprivileged setup works before anything is started in the background.
env -i setpriv $BROKER_SETPRIV -- "$PY" -I -c 'pass'

env -i PATH=/usr/local/bin:/usr/bin:/bin setpriv $BROKER_SETPRIV -- \
  sh -c 'while :; do "$0" -I "$1" "$2" "$3" "$4" "$5" >/dev/null; rc=$?; if [ "$rc" -eq 159 ]; then echo "launch.sh: parse broker killed by SIGSYS (status 159, seccomp violation: possible compromise), restarting" >&2; elif [ "$rc" -gt 128 ]; then echo "launch.sh: parse broker killed by signal $((rc - 128)) (status $rc), restarting" >&2; else echo "launch.sh: parse broker exited with status $rc, restarting" >&2; fi; sleep 1; done' "$PY" "$BROKER" "$SOCK" "$APP_UID" "$PARSER_UID" "$PARSER_UID" &

i=0
while [ ! -S "$SOCK" ]; do
  i=$((i + 1))
  if [ "$i" -gt 100 ]; then echo "launch.sh: the parse broker did not start" >&2; exit 1; fi
  sleep 0.1
done

export PARSE_BROKER_SOCKET="$SOCK" PARSE_BROKER_UID="$BROKER_UID" PARSE_WORKER_UID="$PARSER_UID" PARSE_WORKER_GID="$PARSER_UID"
exec setpriv --reuid=$APP_UID --regid=$APP_UID --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs -- "$@"
