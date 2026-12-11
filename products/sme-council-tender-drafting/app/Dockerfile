# One image for Azure Container Apps: the built React app and the FastAPI backend that serves it (ADR 0002,
# decision 2). Build context is products/_starter. Runs as a non-root user; migrations run as a separate step.
# Base images are pinned by digest; Dependabot (.github/dependabot.yml) proposes refreshes weekly.
FROM node:22-slim@sha256:e9f565d32859f0cbfb52125eafe8be39390f24dac302dc3cdf566e8ba3ab21ee AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    TRUST_PROXY_HEADERS=true FRONTEND_DIST=/app/static
WORKDIR /app

COPY backend/requirements.txt ./
# requirements.txt is generated with hashes (uv pip compile --generate-hashes), so every download is verified.
RUN pip install --require-hashes -r requirements.txt

COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./
COPY --from=frontend /build/dist ./static

RUN useradd --create-home --uid 10001 appuser \
    && useradd --no-create-home --shell /usr/sbin/nologin --uid 10002 parser \
    && useradd --no-create-home --shell /usr/sbin/nologin --uid 10003 parsebroker
# The parse worker (app/tender/parse_worker.py) runs as the separate uid 10002 `parser`, which owns nothing and cannot
# read the app's /proc/<pid>/environ (T-260, T-248 L4, T-389 L2). The app holds NO capabilities (T-403, gate L1): the
# entrypoint launch.sh starts as root only to set up: it starts the parse broker (app/tender/parse_broker.py) as its own
# uid 10003 `parsebroker` with a minimal environment, no_new_privs and only CAP_SETUID and CAP_SETGID (it never parses a
# document; it starts each worker as uid 10002), then execs the app as appuser (10001) with no capabilities, an empty
# bounding set and no_new_privs. The app asks the broker over a unix socket in /run/tender-parse (PARSE_BROKER_SOCKET,
# directory owned 10003:10001, uid 10002 cannot enter it) and passes the upload as a read-only descriptor; the broker is
# undumpable and a different uid from the workers, so a compromised worker cannot reach it. If setpriv or the
# capabilities are missing, or the broker does not start, launch.sh exits non-zero and the container does not start.
# The upload never has a path, so no chown and no CAP_CHOWN are needed. If the broker is unreachable the parse fails closed;
# it never falls back to the app's uid. The deploy (main.bicep) sets PARSE_WORKER_UID=10002 (the expected worker uid);
# without PARSE_BROKER_SOCKET the app starts the worker itself (local runs and tests).
COPY launch.sh /usr/local/bin/launch.sh
USER root
ENTRYPOINT ["/usr/local/bin/launch.sh"]

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4).status == 200 else 1)"
# --no-proxy-headers: uvicorn must not trust X-Forwarded-For (the client can set its leftmost entry).
# The app reads only the rightmost hop, which Azure Container Apps ingress adds (TRUST_PROXY_HEADERS=true).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers", "--no-server-header"]
