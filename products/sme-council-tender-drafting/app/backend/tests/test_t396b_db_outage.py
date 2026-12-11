"""T-396b (B-4): a database outage answers 503 service_unavailable, never 500 or 401."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import DBAPIError, OperationalError

from app import errors

SECRET = "connection to server at 10.1.2.3 port 5432 failed: password=hunter2"


def _app(exc):
    app = FastAPI()
    errors.install(app)

    @app.get("/boom")
    def boom():
        raise exc

    return app


def test_operational_error_is_503_without_leaking_text():
    r = TestClient(_app(OperationalError("SELECT 1", {}, Exception(SECRET)))).get("/boom")
    assert r.status_code == 503
    assert r.json()["error"] == "service_unavailable"
    assert "can't reach our database" in r.json()["message"]
    assert r.headers["retry-after"] == "30"
    assert "hunter2" not in r.text and "10.1.2.3" not in r.text and "SELECT" not in r.text


def test_invalidated_connection_is_503():
    exc = DBAPIError("SELECT 1", {}, Exception(SECRET), connection_invalidated=True)
    r = TestClient(_app(exc)).get("/boom")
    assert r.status_code == 503 and r.json()["error"] == "service_unavailable"


def _state(code):
    class Orig(Exception):
        sqlstate = code
    return Orig(SECRET)


def test_query_canceled_stays_500():
    from psycopg import errors
    exc = OperationalError("SELECT 1", {}, errors.QueryCanceled("canceling statement due to statement timeout"))
    assert TestClient(_app(exc), raise_server_exceptions=False).get("/boom").status_code == 500


def test_connect_failure_without_sqlstate_is_503():
    r = TestClient(_app(OperationalError("SELECT 1", {}, Exception("connection refused")))).get("/boom")
    assert r.status_code == 503


def test_sqlstate_classes():
    for code, want in [("08006", 503), ("57P01", 503), ("53300", 503), ("55P03", 500), ("40P01", 500), ("40001", 500), ("57014", 500)]:
        r = TestClient(_app(OperationalError("SELECT 1", {}, _state(code))), raise_server_exceptions=False).get("/boom")
        assert r.status_code == want, code


def test_pool_timeout_is_503():
    from sqlalchemy.exc import TimeoutError as PoolTimeout
    assert TestClient(_app(PoolTimeout("QueuePool limit reached"))).get("/boom").status_code == 503


def test_other_dbapi_error_is_not_503():
    exc = DBAPIError("SELECT 1", {}, Exception(SECRET))
    r = TestClient(_app(exc), raise_server_exceptions=False).get("/boom")
    assert r.status_code == 500


def test_auth_me_with_database_down_is_503_not_401(owner, app, monkeypatch):
    client, _ = owner
    real = app.state.db.sessions

    def broken():
        db = real()

        def fail(*a, **k):
            raise OperationalError("SELECT", {}, Exception(SECRET))
        monkeypatch.setattr(db, "scalar", fail)
        return db

    monkeypatch.setattr(app.state.db, "sessions", broken)
    r = client.get("/api/auth/me")
    assert r.status_code == 503, r.text
    assert r.json()["error"] == "service_unavailable"
    assert "hunter2" not in r.text
