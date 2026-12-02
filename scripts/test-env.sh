#!/usr/bin/env bash
# Prepare a fresh cloud container to run a product's backend tests (idempotent).
#   bash scripts/test-env.sh [products/<slug>/app/backend]
# Starts the local Postgres 16 cluster, creates the test role and database the test
# suites expect (studio/studio, starter_test; local only, never a real credential),
# and installs the backend's dev requirements for /usr/bin/python3.
# Then run tests with: /usr/bin/python3 -m pytest -q -n 4
set -euo pipefail
cd "$(dirname "$0")/.."

backend="${1:-products/sme-council-tender-drafting/app/backend}"

if ! pg_lsclusters -h 2>/dev/null | grep -q online; then
  pg_ctlcluster 16 main start
fi
for _ in $(seq 1 20); do
  su postgres -c "pg_isready -q" && break
  sleep 0.5
done
su postgres -c "pg_isready -q" || { echo "Postgres did not become ready" >&2; exit 1; }

su postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='studio'\"" | grep -q 1 \
  || su postgres -c "psql -q -c \"CREATE ROLE studio LOGIN SUPERUSER PASSWORD 'studio'\""
su postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='starter_test'\"" | grep -q 1 \
  || su postgres -c "createdb -O studio starter_test"

[ -f "$backend/requirements-dev.txt" ] || { echo "no $backend/requirements-dev.txt (path is relative to the repo root)" >&2; exit 1; }
/usr/bin/python3 -m pip install -q --break-system-packages -r "$backend/requirements-dev.txt"
/usr/bin/python3 -c "import xdist" 2>/dev/null \
  || /usr/bin/python3 -m pip install -q --break-system-packages pytest-xdist

echo "test env ready: Postgres up, studio/starter_test present; use /usr/bin/python3 -m pytest in $backend"
