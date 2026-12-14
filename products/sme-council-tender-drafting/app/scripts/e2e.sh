#!/usr/bin/env bash
# Runs the end-to-end test: fresh database, migrations, API on :8000, built frontend on :4173.
# E2E_API_EXTRA_ENV: optional extra KEY=VALUE settings for the API process, space separated (values cannot contain spaces; each word must be KEY=VALUE), e.g. the demo timing run's raised trial allowance.
# Needs Postgres reachable at E2E_DATABASE_URL (a database the script can drop and create).
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
db_url="${E2E_DATABASE_URL:-postgresql+psycopg://studio:studio@localhost:5432/starter_e2e}"
python="${PYTHON:-$here/backend/.venv/bin/python}"
logs="${E2E_LOG_DIR:-$(mktemp -d)}"
mkdir -p "$logs"
export E2E_AI_FAIL_FLAG="$logs/ai_fail"  # F1 hook flag (e2e_app.py): private to this run
export E2E_AI_HOLD_FLAG="$logs/ai_hold"  # F3 hook (e2e_app.py): holds AI calls while the file exists
export E2E_DB_DOWN_FLAG="$logs/db_down"  # F3/F4: while the file exists, tests/e2e/db_proxy.py cuts and refuses database connections
rm -f "$E2E_AI_FAIL_FLAG" "$E2E_AI_HOLD_FLAG" "$E2E_DB_DOWN_FLAG"
proxy_port="${E2E_DB_PROXY_PORT:-15432}"
api_port="${E2E_API_PORT:-8000}"
web_port="${E2E_WEB_PORT:-4173}"

port_free() { ! (echo > "/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
for port in "$api_port" "$web_port" "$proxy_port"; do  # a stale server on these ports would answer for the new one
  port_free "$port" || { echo "port $port is already in use: stop that server or pick E2E_API_PORT/E2E_WEB_PORT"; exit 2; }
done

admin_url="${db_url%/*}/postgres"
db_name="${db_url##*/}"
case "$db_name" in  # this script drops the database it is given, so refuse anything not named for e2e
  *e2e*) ;;
  *) echo "refusing to drop '$db_name': E2E_DATABASE_URL must name a database containing 'e2e'"; exit 2 ;;
esac
"$python" - "$admin_url" "$db_name" <<'PY'
import sys
from sqlalchemy import create_engine, text
engine = create_engine(sys.argv[1], isolation_level="AUTOCOMMIT")
with engine.connect() as conn:
    conn.execute(text(f'DROP DATABASE IF EXISTS "{sys.argv[2]}" WITH (FORCE)'))
    conn.execute(text(f'CREATE DATABASE "{sys.argv[2]}"'))
PY

api_pid=""; proxy_pid=""; web_pid=""
cleanup() {  # stop the servers and the DB proxy and wait (up to 10 s) until their ports are free, so a next run can start at once
  rm -f "$E2E_AI_FAIL_FLAG" "$E2E_AI_HOLD_FLAG" "$E2E_DB_DOWN_FLAG"
  kill -- ${api_pid:+-"$api_pid"} ${proxy_pid:+-"$proxy_pid"} ${web_pid:+-"$web_pid"} 2>/dev/null || true
  for _ in $(seq 1 20); do
    port_free "$api_port" && port_free "$web_port" && port_free "$proxy_port" && return 0
    sleep 0.5
  done
  echo "warning: servers still hold port $api_port, $web_port or $proxy_port after 10 s"
}
trap cleanup EXIT  # set before the first server starts
# The API reaches Postgres through a local proxy that a scenario can cut (F3/F4); migrations and admin steps go direct.
read -r db_host db_port < <("$python" -c 'import sys; from sqlalchemy.engine import make_url; u = make_url(sys.argv[1]); print(u.host or "127.0.0.1", u.port or 5432)' "$db_url")
api_db_url="$("$python" -c 'import sys; from sqlalchemy.engine import make_url; print(make_url(sys.argv[1]).set(host="127.0.0.1", port=int(sys.argv[2])).render_as_string(hide_password=False))' "$db_url" "$proxy_port")"
cd "$here/backend"
DATABASE_URL="$db_url" "$python" -m alembic upgrade head >"$logs/migrate.log" 2>&1
setsid "$python" "$here/tests/e2e/db_proxy.py" "$E2E_DB_DOWN_FLAG" "$proxy_port" "$db_host" "$db_port" >"$logs/db_proxy.log" 2>&1 &
proxy_pid=$!
for _ in $(seq 1 20); do port_free "$proxy_port" || break; sleep 0.25; done  # wait until the proxy listens
port_free "$proxy_port" && { echo "the database proxy did not start on port $proxy_port; see $logs/db_proxy.log"; cat "$logs/db_proxy.log"; exit 1; }
# KEY=VALUE pairs, split on purpose and applied to the API command only (not exported); globbing off so a value can't expand
# T-454: refuse a newline (read -a would silently drop everything after it); never echo a word back, it may hold a secret value
if [[ "${E2E_API_EXTRA_ENV:-}" == *$'\n'* || "${E2E_API_EXTRA_ENV:-}" == *$'\r'* ]]; then echo "E2E_API_EXTRA_ENV: contains a newline or carriage return; use spaces between KEY=VALUE words" >&2; exit 2; fi
set -f; extra_env=(); [ -n "${E2E_API_EXTRA_ENV:-}" ] && read -r -a extra_env <<<"$E2E_API_EXTRA_ENV"; set +f
i=0
for kv in ${extra_env[@]+"${extra_env[@]}"}; do  # each word must be KEY=VALUE, or env(1) would run it as a command or read it as an option
  i=$((i + 1))
  [[ $kv =~ ^[A-Z_][A-Z0-9_]*= ]] || { echo "E2E_API_EXTRA_ENV: word $i is not KEY=VALUE (KEY must match ^[A-Z_][A-Z0-9_]*\$; values cannot contain spaces)" >&2; exit 2; }
done
env ${extra_env[@]+"${extra_env[@]}"} ENV=dev DATABASE_URL="$api_db_url" COOKIE_SECURE=false APP_BASE_URL="http://127.0.0.1:$web_port" \
  CORS_ORIGINS="[\"http://127.0.0.1:$web_port\"]" AI_PROVIDER=fake BILLING_PROVIDER=mock LOG_LEVEL=INFO \
  REQUIRE_EMAIL_VERIFICATION=false MOCK_CHECKOUT_ENABLED=true AI_WORKER_THREADS=2 \
  AUTH_RATE_LIMIT_PER_MINUTE=100 SIGNUPS_PER_IP_PER_DAY=200 \
  setsid "$python" -m uvicorn e2e_app:app --app-dir "$here/tests/e2e" --host 127.0.0.1 --port "$api_port" >"$logs/api.log" 2>&1 &
api_pid=$!
cd "$here/frontend"
npx vite build >"$logs/build.log" 2>&1  # always test the current code, never an old build
API_URL="http://127.0.0.1:$api_port" setsid npx vite preview --host 127.0.0.1 --port "$web_port" --strictPort >"$logs/web.log" 2>&1 &
web_pid=$!
# Each server runs in its own process group (setsid), so the trap stops npx's child node process too.

for _ in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:$web_port/healthz" >/dev/null 2>&1; then break; fi
  sleep 0.5
done
curl -fsS "http://127.0.0.1:$web_port/healthz" >/dev/null || { echo "servers did not start; logs in $logs"; cat "$logs/api.log" | tail -20; exit 1; }

status=0
only="${E2E_ONLY:-}"  # optional: run just these scenarios (space separated file names without .cjs), for debugging one of them
fixtures="$logs/fixtures"
"$python" "$here/tests/e2e/make_fixtures.py" "$fixtures"
[ -n "$only" ] || E2E_BASE_URL="http://127.0.0.1:$web_port" E2E_SCREENSHOT="$logs/tender-failure.png" E2E_FIXTURES="$fixtures" PYTHON="$python" \
  node "$here/tests/e2e/tender_flow.cjs" || status=$?
for scenario in ${only:-tender_refusal tender_limits tender_unicode tender_layout tender_export tender_regression tender_inputs tender_outage tender_flagfirst tender_t468 tender_signed_lockout}; do  # one at a time: the server reads one upload at once
  one=0
  E2E_BASE_URL="http://127.0.0.1:$web_port" E2E_SCREENSHOT="$logs/$scenario-failure.png" E2E_FIXTURES="$fixtures" PYTHON="$python" \
    node "$here/tests/e2e/$scenario.cjs" || one=$?
  [ "$status" -ne 0 ] || status=$one
done
core=0
[ -n "$only" ] || E2E_BASE_URL="http://127.0.0.1:$web_port" E2E_SCREENSHOT="$logs/failure.png" node "$here/tests/e2e/core_flow.cjs" || core=$?
[ "$status" -ne 0 ] || status=$core
echo "logs: $logs"
exit $status
