"""T-407 (reviewer L-d): /healthz reports the parse broker without letting it decide the status code."""
import logging
import os
import socket
import threading
import time

import pytest

from app.routes import health
from app.tender import parse_broker as pb


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setattr(health, "_broker_last_logged", float("-inf"))
    monkeypatch.delenv("PARSE_BROKER_SOCKET", raising=False)
    monkeypatch.delenv("PARSE_BROKER_UID", raising=False)


def _listener(path):
    srv = socket.socket(socket.AF_UNIX)
    srv.bind(str(path))
    srv.listen(4)
    return srv


def test_off_when_not_configured(new_client):
    r = new_client().get("/healthz")
    assert r.status_code == 200 and r.json()["parse_broker"] == "off"


def test_ok_when_the_expected_uid_listens(new_client, monkeypatch, tmp_path):
    srv = _listener(tmp_path / "b.sock")
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "b.sock"))
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid()))
    try:
        r = new_client().get("/healthz")
    finally:
        srv.close()
    assert r.status_code == 200 and r.json()["parse_broker"] == "ok" and r.json()["db"] == "ok"


def test_wrong_uid_is_down(monkeypatch, tmp_path):
    srv = _listener(tmp_path / "b.sock")
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "b.sock"))
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid() + 1))
    try:
        assert health.probe_parse_broker() == "down"
    finally:
        srv.close()


def test_unset_expected_uid_is_down(monkeypatch, tmp_path):
    srv = _listener(tmp_path / "b.sock")
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "b.sock"))
    try:
        assert health.probe_parse_broker() == "down"
    finally:
        srv.close()


def test_down_keeps_200_and_logs_an_error_once_a_minute(new_client, monkeypatch, tmp_path, caplog):
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "missing.sock"))
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid()))
    client = new_client()
    with caplog.at_level(logging.ERROR, logger="app.health"):
        for _ in range(3):
            r = client.get("/healthz")
            assert r.status_code == 200 and r.json()["parse_broker"] == "down" and r.json()["status"] == "ok"
    errors = [x for x in caplog.records if x.getMessage() == "health check: parse broker unreachable"]
    assert len(errors) == 1 and errors[0].levelno == logging.ERROR
    monkeypatch.setattr(health, "_broker_last_logged", time.monotonic() - 61)
    with caplog.at_level(logging.ERROR, logger="app.health"):
        client.get("/healthz")
    assert len([x for x in caplog.records if x.getMessage() == "health check: parse broker unreachable"]) == 2


def test_a_silent_listener_that_never_accepts_is_still_answered_quickly(monkeypatch, tmp_path):
    srv = _listener(tmp_path / "b.sock")  # backlog accepts the connect without an accept() call
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "b.sock"))
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid()))
    t = time.monotonic()
    try:
        assert health.probe_parse_broker() == "ok"
    finally:
        srv.close()
    assert time.monotonic() - t < 1


def test_the_real_broker_survives_a_probe_quietly_and_frees_the_slot(monkeypatch, tmp_path, capsys):
    b = pb.Broker(str(tmp_path / "p.sock"), os.getuid(), max_connections=1)
    threading.Thread(target=b.serve_forever, daemon=True).start()
    monkeypatch.setenv("PARSE_BROKER_SOCKET", str(tmp_path / "p.sock"))
    monkeypatch.setenv("PARSE_BROKER_UID", str(os.getuid()))
    try:
        for _ in range(5):  # more probes than connection slots: each must free its slot
            assert health.probe_parse_broker() == "ok"
            time.sleep(0.05)
        time.sleep(0.2)
        assert b._conns._value == 1
        err = capsys.readouterr().err
        assert "Traceback" not in err and "refused a bad request" not in err
    finally:
        b.close()
