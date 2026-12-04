"""T-328 (T-321 review L3): the per-draft wall-clock guard around apply_rules fails closed. Timing asserts are loose."""
import os
import time
import uuid

import pytest

from app.tender import claimcheck as cc

DRAFTS = [
    ("We hold ISO 9001 [E-1]. We care about quality.", {1: "We hold ISO 9001."}),
    ("We guarantee an emergency response within one hour at no extra cost.", {}),
    ("We have delivered 12 contracts in 2023 [E-2]. Our team is proud of its work.", {2: "We delivered 12 contracts in 2023."}),
    ("[NEEDS FIRM INPUT: no evidence found for this question]", {}),
    ("", {}),
]
M1 = "x" + " " * 29_000 + "..."   # the 29 K-space shape from the T-321 review (M1)


def _same(a, b):
    return [vars(c) for c in a] == [vars(c) for c in b]


@pytest.mark.parametrize("text,passages", DRAFTS)
def test_guarded_equals_plain_when_in_time(text, passages):
    assert _same(cc.apply_rules_guarded(text, [], passages, set(), time_limit_s=30), cc.apply_rules(text, [], passages, set()))


def _sleeper(conn):
    conn.recv()
    time.sleep(60)


def _crasher(conn):
    conn.recv()
    os._exit(3)


def _garbler(conn):
    conn.recv()
    conn.send(("ok", "not a list"))


def _assert_closed(out, text, reason_part):
    assert out and cc.blocking(out)
    assert all(c.verdict == "unchecked" and c.kind == "factual" and c.decided_by == "rule" for c in out)
    assert all(reason_part in c.reason for c in out)


def test_timeout_fails_closed_and_child_is_reaped():
    text = "We hold ISO 9001 [E-1]. We deliver on time."
    t0 = time.monotonic()
    out = cc.apply_rules_guarded(text, [], {1: "x"}, set(), time_limit_s=0.5, _target=_sleeper)
    assert time.monotonic() - t0 < 0.5 + 8
    _assert_closed(out, text, "ran out of time")
    assert len(out) == 2 and out[0].cited_ids == [1] and out[1].cited_ids == []
    import multiprocessing
    assert not multiprocessing.active_children()


def test_tiny_limit_on_a_large_draft_fails_closed():
    t0 = time.monotonic()
    out = cc.apply_rules_guarded(M1, [], {}, set(), time_limit_s=0.05)
    assert time.monotonic() - t0 < 0.05 + 8
    assert out and cc.blocking(out)
    import multiprocessing
    assert not multiprocessing.active_children()


@pytest.mark.parametrize("target", [_crasher, _garbler])
def test_crash_or_garbage_fails_closed(target):
    out = cc.apply_rules_guarded("We hold ISO 9001.", [], {}, set(), time_limit_s=10, _target=target)
    _assert_closed(out, "", "failed")


def test_fail_closed_never_empty_or_supported():
    assert cc.blocking(cc._fail_closed("", "r"))
    assert cc.blocking(cc._fail_closed("   ", "r"))


def test_check_draft_uses_the_guard(monkeypatch):
    seen = []
    real = cc.apply_rules_guarded

    def spy(*a, **k):
        seen.append(k.get("tenant_id"))
        return real(*a, **k)
    monkeypatch.setattr(cc, "apply_rules_guarded", spy)
    tid = uuid.uuid4()
    out, i, o = cc.check_draft("We care about quality.", [], tid, None, {}, provider=None, sessions=None)
    assert seen == [tid] and (i, o) == (0, 0)
    assert _same(out, cc.apply_rules("We care about quality.", [], {}, set()))


def _raiser(conn):
    """The real child entry point, with apply_rules failing and its message holding draft text."""
    def boom(*a):
        raise ValueError("SECRETDRAFT text in a message")
    cc.apply_rules = boom   # child process only
    cc._rules_child(conn)


def test_start_failure_fails_closed(monkeypatch):
    ctx = cc._rules_ctx()
    monkeypatch.setattr(ctx.Process, "start", lambda self: (_ for _ in ()).throw(OSError(24, "too many open files")))
    out = cc.apply_rules_guarded("We hold ISO 9001. We deliver.", [], {}, set())
    assert len(out) == 2 and cc.blocking(out)


def test_child_exception_sends_type_only_and_nothing_to_stderr(capfd, caplog):
    import logging
    with caplog.at_level(logging.WARNING):
        out = cc.apply_rules_guarded("We hold ISO 9001.", [], {}, set(), _target=_raiser)
    assert cc.blocking(out)
    err = capfd.readouterr().err
    assert "SECRETDRAFT" not in err and "Traceback" not in err
    assert "child_ValueError" in caplog.text and "SECRETDRAFT" not in caplog.text
