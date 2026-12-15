"""T-502 (F-C): fast slice of the committed probes (eval/probes/T-502/lead_probe.py and eval/probes/T-494b/probe.py).
The full 50k-draft tail probe takes about 50 s, so it only runs with PROBE_FULL=1."""
import importlib.util
import os
import pathlib

import pytest

_PROBES = pathlib.Path(__file__).resolve().parents[3] / "eval" / "probes"


def _load(rel, name):
    spec = importlib.util.spec_from_file_location(name, _PROBES / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_lead_probe_no_leak_and_honest_floor():
    lp = _load("T-502/lead_probe.py", "lead_probe_t502")
    s = lp.summary(lp.run())
    assert s["leak_exported"] == 0, s["leak_exported_list"]
    # honest blocked is a fail-closed cost, measured 24/398 at T-502, all "Like <org>,"; the floor stops it growing unnoticed
    assert s["honest_blocked"] <= 24, s["honest_blocked"]
    for ok in ("At DWP sites,|We", "For the NHS,|We", "At McKenzie Cleaning,|We"):
        assert ok not in s["honest_blocked_list"]


def test_tail_probe_slice_no_leak():
    tp = _load("T-494b/probe.py", "tail_probe_t494b")
    n = 0
    for claim in tp.CLAIMS[:1]:
        for shape in tp.SHAPES[:3]:
            for t in tp.LEAK[::25]:
                assert tp.blocking(tp.build(claim, shape, t)), (shape, t)
                n += 1
    assert n > 100


def test_tail_probe_honest_slice_not_newly_blocked():
    # S4: an over-blocking change shows here. 57 honest drafts (1 claim x 3 shapes x HONEST[::25]); 24 already block on main (scaffold phrases such as
    # "see the evidence pack"), measured identically on main and on T-503. The count must not rise.
    tp = _load("T-494b/probe.py", "tail_probe_t494b_honest")
    n = blocked = 0
    for claim in tp.CLAIMS[:1]:
        for shape in tp.SHAPES[:3]:
            for t in tp.HONEST[::25]:
                n += 1
                blocked += bool(tp.blocking(tp.build(claim, shape, t)))
    assert n == 57
    assert blocked == 24, blocked


@pytest.mark.skipif(not os.environ.get("PROBE_FULL"), reason="full 50k-draft probe takes about 50 s; set PROBE_FULL=1")
def test_tail_probe_full_no_leak(capsys):
    tp = _load("T-494b/probe.py", "tail_probe_t494b_full")
    import sys
    argv, sys.argv = sys.argv, ["probe"]
    try:
        tp.main()
    finally:
        sys.argv = argv
    out = capsys.readouterr().out
    assert "leak_exported=0" in out, out
