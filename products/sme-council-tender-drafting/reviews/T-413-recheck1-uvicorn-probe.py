"""T-413 re-check 1: real uvicorn, real socket. Does a deadline-truncated export abort the chunked response?
Usage: python e2e_t413.py <http: h11|httptools> <max_seconds> <port>"""
import json, subprocess, sys, threading, time

sys.path.insert(0, "/home/user/ai-product-studio/products/sme-council-tender-drafting/app/backend")
import httpx, uvicorn
from app.config import Settings
from app.db import Base, Database
from app.main import create_app
from app.billing import MockBilling

impl, max_s, port = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
URL = "postgresql+psycopg://studio:studio@localhost:5432/tender_e2e_t413"
s = Settings(env="test", database_url=URL, app_base_url="http://127.0.0.1", cookie_secure=False,
             auth_rate_limit_per_minute=1000, log_level="WARNING", mock_checkout_enabled=True, billing_enabled=True,
             account_export_max_seconds=max_s, account_export_chunk_rows=1, account_exports_per_hour=100)
db = Database(URL)
from sqlalchemy import text
with db.engine.begin() as c:
    c.execute(text("DROP SCHEMA public CASCADE")); c.execute(text("CREATE SCHEMA public"))
Base.metadata.create_all(db.engine); db.dispose()
app = create_app(s, billing_provider=MockBilling(s.billing_webhook_secret, s.app_base_url))
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, http=impl, log_level="info"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started: time.sleep(0.05)
base = f"http://127.0.0.1:{port}"
c = httpx.Client(base_url=base, headers={"X-Requested-With": "fetch"})
r = c.post("/api/auth/signup", json={"company_name": "Acme", "email": "o@acme.test", "password": "correct horse battery"})
print("signup", r.status_code, r.text[:200] if r.status_code != 201 else "")
# 1) httpx streaming read
got, err = b"", None
try:
    with c.stream("GET", "/api/account/export") as resp:
        print("httpx status", resp.status_code, "transfer-encoding", resp.headers.get("transfer-encoding"))
        for chunk in resp.iter_bytes():
            got += chunk
except Exception as e:
    err = e
print("httpx error:", type(err).__name__ if err else None, str(err)[:160] if err else "")
print("httpx bytes read:", len(got), "parses as JSON:", end=" ")
try: json.loads(got); print(True)
except Exception: print(False)
# 2) curl
cookie = "; ".join(f"{k}={v}" for k, v in c.cookies.items())
p = subprocess.run(["curl", "-sS", "--noproxy", "*", "-o", "/dev/null", "-w", "http=%{http_code} size=%{size_download}",
                    "-H", f"Cookie: {cookie}", "-H", "X-Requested-With: fetch", f"{base}/api/account/export"],
                   capture_output=True, text=True)
print("curl exit", p.returncode, p.stdout, p.stderr.strip())
server.should_exit = True; time.sleep(0.5)
