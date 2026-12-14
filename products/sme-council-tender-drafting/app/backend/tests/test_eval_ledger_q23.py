"""T-340: the separate Q-23 answer B approval path in eval/ledger.py: its own config and ledger, hard cap $0.50, Q-19 unchanged."""
from __future__ import annotations

import dataclasses
import json
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from eval import ledger as L      # noqa: E402
from eval import t340_live as T   # noqa: E402

Q_B = '## Q-23 (status: answered B 2026-12-05T00:22:36Z via "1B")\n- Decision: x\n'


def qfile(tmp_path, text):
    q = tmp_path / "Q.md"
    q.write_text(text)
    return q


def cfg23(tmp_path):
    return L.load_budget_config(T.CONFIG, qfile(tmp_path, Q_B))


def open_cfg23(tmp_path):
    """The committed Q-23 config with its one group re-opened, to exercise the hold arithmetic (the real group is closed)."""
    return dataclasses.replace(cfg23(tmp_path), closed_groups=frozenset())


def led23(tmp_path, cfg=None):
    return L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", cfg or open_cfg23(tmp_path))


def test_committed_q23_config_loads_and_is_capped_at_50_cents(tmp_path):
    c = cfg23(tmp_path)
    assert (c.approved_by, c.model, c.total_cap, c.headroom) == ("Q-23", "gpt-5-mini", 0.5, 0)
    assert c.group_caps == {"sealed_t340": 0.5} and c.group_of("T10") == "sealed_t340" and c.closed_groups == frozenset({"sealed_t340"})
    assert (c.price_in, c.price_out) == (0.25, 2.0)


def test_committed_q23_config_loads_against_the_real_questions_file():
    assert L.load_budget_config(T.CONFIG).approved_by == "Q-23"     # state/QUESTIONS.md has Q-23 answered B


@pytest.mark.parametrize("text", ["", "## Q-23 (status: answered A 2026-12-05)\n", "## Q-23 (status: answered C x)\n",
                                  "## Q-23 (status: sent 2026-12-04)\n", "## Q-19 (status: answered B x)\n"])
def test_q23_refused_unless_answered_b(tmp_path, text):
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(T.CONFIG, qfile(tmp_path, text))


def edited(tmp_path, **changes):
    raw = json.loads(T.CONFIG.read_text())
    raw.update(changes)
    p = tmp_path / "b.json"
    p.write_text(json.dumps(raw))
    return p


def test_edited_q23_config_cannot_raise_the_cap_or_add_groups(tmp_path):
    q = qfile(tmp_path, Q_B)
    for changes in ({"total_cap_usd": 1.0},
                    {"groups": {"sealed_t340": {"cap_usd": 1.0, "phases": ["T10"]}}, "total_cap_usd": 1.0},
                    {"groups": {"sealed_t340": {"cap_usd": 0.5, "phases": ["T10"]}, "x": {"cap_usd": 0.1, "phases": ["T11"]}}},
                    {"model": "gpt-5"}, {"answer": "A"}, {"approved_by": "Q-24"}):
        with pytest.raises(L.BudgetConfigError):
            L.load_budget_config(edited(tmp_path, **changes), q)


def test_q23_hold_refuses_over_cap_and_files_are_separate(tmp_path):
    c = cfg23(tmp_path)
    led = led23(tmp_path, dataclasses.replace(c, closed_groups=frozenset()))
    assert T.LEDGER != L.DEFAULT_LEDGER and T.LEDGER.name == "ledger_q23.jsonl"
    b = L.LedgerBudget(led, "T10", "claimcheck", 6000, label="x")
    b.hold(1000)                                       # ~ $0.002, fine
    big = L.LedgerBudget(led, "T10", "claimcheck", 6000, label="big")
    for _ in range(100):
        try:
            big.hold(12000)                            # worst case ~ $0.024 each: must stop before 0.50
        except L.BudgetExceeded:
            break
    assert led.spent() <= 0.5 + 1e-9
    with pytest.raises(L.BudgetExceeded):
        big.hold(12000)
    with pytest.raises(L.BudgetConfigError):
        c.group_of("T9")                               # a Q-19 phase is not in the Q-23 config


def test_sealed_t340_is_closed_after_the_one_approved_run(tmp_path):
    c = cfg23(tmp_path)
    assert "sealed_t340" in L.APPROVALS["Q-23"]["closed"] and "sealed_t340" in c.closed_groups
    assert json.loads(T.CONFIG.read_text())["groups"]["sealed_t340"]["closed"] is True
    led = L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", c)
    with pytest.raises(L.BudgetExceeded, match="closed"):
        L.LedgerBudget(led, "T10", "claimcheck", 6000, label="x").hold(1000)
    assert not led.path.exists()                       # refused before anything was written
    with pytest.raises(L.BudgetConfigError):           # an edited config cannot re-open it either
        L.load_budget_config(edited(tmp_path, groups={"sealed_t340": {"cap_usd": 0.5, "phases": ["T10"], "closed": False}}),
                             qfile(tmp_path, Q_B))


def test_ledger_file_must_match_its_approval(tmp_path):
    c23, c19 = cfg23(tmp_path), L.load_budget_config()
    assert (L.APPROVALS["Q-19"]["ledger"], L.APPROVALS["Q-23"]["ledger"]) == ("ledger.jsonl", "ledger_q23.jsonl")
    assert L.DEFAULT_LEDGER.name == "ledger.jsonl" and T.LEDGER.name == "ledger_q23.jsonl"
    for path, cfg in ((L.DEFAULT_LEDGER, c23),                       # Q-23 config on the Q-19 ledger
                      (T.LEDGER, c19),                               # Q-19 config on the Q-23 ledger
                      (tmp_path / "fresh.jsonl", c23),               # Q-23 config on a fresh path: would be a new budget
                      (tmp_path / "fresh.jsonl", c19)):
        with pytest.raises(L.BudgetConfigError, match="ledger must be a file named"):
            L.Ledger(path, cfg, dry_run=False)
    assert not (tmp_path / "fresh.jsonl").exists()
    # happy paths: the committed pairs, and temporary ledgers that keep the approval's own file name
    assert L.Ledger(T.LEDGER, c23).path == T.LEDGER and L.Ledger(L.DEFAULT_LEDGER, c19).path == L.DEFAULT_LEDGER
    assert L.Ledger(tmp_path / "a" / "ledger_q23.jsonl", c23) and L.Ledger(tmp_path / "b" / "ledger.jsonl", c19)
    # dry ledgers write nothing and are exempt
    assert L.Ledger(tmp_path / "x.jsonl", c23, dry_run=True).dry_run


def test_unknown_approval_has_no_ledger(tmp_path):
    c = dataclasses.replace(cfg23(tmp_path), approved_by="Q-99")
    with pytest.raises(L.BudgetConfigError, match="no ledger file is pinned for approval 'Q-99'") as e:
        L.Ledger(tmp_path / "ledger_q23.jsonl", c)
    assert "None" not in str(e.value)


def test_copy_of_ledger_in_another_dir_is_refused_without_test_flag(tmp_path, monkeypatch):
    """T-343 L1: right file name, wrong directory = a fresh budget; refused unless the test-only switch is on (T-356: a module
    attribute; the old env var no longer opens it)."""
    monkeypatch.setattr(L, "_TEST_ALLOW_ANYWHERE", False)
    monkeypatch.setenv("STUDIO_LEDGER_TEST_ANYWHERE", "1")       # the T-343 env escape is gone: setting it must change nothing
    c23, c19 = cfg23(tmp_path), L.load_budget_config()
    for path, cfg in ((tmp_path / "ledger_q23.jsonl", c23), (tmp_path / "ledger.jsonl", c19),
                      (T.LEDGER.parent / ".." / "eval" / "x" / "ledger_q23.jsonl", c23)):
        with pytest.raises(L.BudgetConfigError, match="must be the committed file"):
            L.Ledger(path, cfg)
    link = tmp_path / "ledger_q23.jsonl"
    link.symlink_to(T.LEDGER)                     # a symlink to the committed file resolves to it, so it is the same budget
    assert L.Ledger(link, c23).path == link
    assert L.Ledger(T.LEDGER.parent / ".." / T.LEDGER.parent.name / "ledger_q23.jsonl", c23)
    assert L.Ledger(tmp_path / "elsewhere.jsonl", c23, dry_run=True).dry_run
    monkeypatch.setattr(L, "_TEST_ALLOW_ANYWHERE", True)
    assert L.Ledger(tmp_path / "d" / "ledger_q23.jsonl", c23)


def test_preflight_refuses_a_closed_group(tmp_path, capsys, monkeypatch):
    """T-343 L2: remaining() is 0 for a closed group and the preflight command does not print OK to start."""
    closed = L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", cfg23(tmp_path))
    assert closed.cfg.closed_groups and T.remaining(closed) == 0.0
    assert T.remaining(led23(tmp_path)) == 0.5          # open group: unchanged
    est = {"expected_usd": 0.01, "worst_usd": 0.02, "calls": 1}
    with pytest.raises(L.BudgetExceeded, match="group sealed_t340 is closed"):
        T.check_preflight(closed, est)
    monkeypatch.setattr(T, "open_ledger", lambda: closed)
    monkeypatch.setattr(T, "load_items", lambda *_: [])
    monkeypatch.setattr(T.M, "parse_specs", lambda _s: {})
    monkeypatch.setattr(T, "estimates", lambda *a, **k: est)
    monkeypatch.setattr(T, "results_dir", lambda *a: tmp_path)
    rc = T.preflight_cmd(types.SimpleNamespace(specs="", items=None, out=None))
    out = capsys.readouterr().out
    assert rc == 7 and "REFUSED" in out and "OK to start" not in out


def test_run_refuses_a_closed_group_and_writes_nothing(tmp_path, capsys, monkeypatch):
    """T-360 (review T-356 S2): the non-dry run() path returns 7 with the closed-group message, before any output dir or call."""
    closed = L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", cfg23(tmp_path))
    assert closed.cfg.closed_groups
    est = {"expected_usd": 0.01, "worst_usd": 0.02, "calls": 1}
    monkeypatch.setattr(T.M, "parse_specs", lambda _s: ["x"])
    monkeypatch.setattr(T, "load_items", lambda *_: [])
    monkeypatch.setattr(T, "estimates", lambda *a, **k: est)

    class Provider:                      # any call is a failure: a closed group must stop before the provider is used
        cacheable = True

        def __getattr__(self, name):
            raise AssertionError(f"provider.{name} used")

    out = tmp_path / "out"
    args = types.SimpleNamespace(specs="x", items=None, out=str(out), dry=False, accept_worst_case=False)
    rc = T.run(args, ledger=closed, provider=Provider())
    err = capsys.readouterr().err
    assert rc == 7 and "group sealed_t340 is closed" in err
    assert not out.exists() and not (out / "dry").exists()


def test_q19_still_requires_scored_preflight_worst(tmp_path):
    raw = json.loads(L.DEFAULT_CONFIG.read_text())
    del raw["scored_preflight_worst_usd"]
    p = tmp_path / "b19.json"
    p.write_text(json.dumps(raw))
    with pytest.raises(KeyError):
        L.load_budget_config(p, qfile(tmp_path, "## Q-19 (status: answered A x)\n"))


def test_q23_settle_frees_the_hold_and_counts_tokens(tmp_path):
    led = led23(tmp_path)
    b = L.LedgerBudget(led, "T10", "claimcheck", 6000, label="x")
    h = b.hold(8000)
    held = led.spent()
    b.settle(h, 2000, 1500, "gpt-5-mini")
    assert led.spent() == pytest.approx(2000 * 0.25 / 1e6 + 1500 * 2.0 / 1e6)
    assert led.spent() < held


def test_preflight_refuses_over_cap_and_accept_flag_still_needs_expected_under_cap(tmp_path):
    led = led23(tmp_path)
    with pytest.raises(L.BudgetExceeded):
        T.check_preflight(led, {"calls": 1, "expected_usd": 0.2, "worst_usd": 0.9})
    T.check_preflight(led, {"calls": 1, "expected_usd": 0.2, "worst_usd": 0.9}, accept_worst_case=True)
    with pytest.raises(L.BudgetExceeded):
        T.check_preflight(led, {"calls": 1, "expected_usd": 0.6, "worst_usd": 0.9}, accept_worst_case=True)


def test_q19_config_is_unchanged_by_the_approvals_table(tmp_path):
    c = L.load_budget_config()
    assert (c.approved_by, c.total_cap) == ("Q-19", 6.0) and round(sum(c.group_caps.values()), 9) == 6.0
    assert c.group_caps == L.APPROVED_GROUPS and c.closed_groups == L.APPROVED_CLOSED
    assert c.scored_l4_expected and c.scored_l4_factor == 1.5
    q = qfile(tmp_path, Q_B)                           # Q-23 answered B does not approve the Q-19 config
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(L.DEFAULT_CONFIG, q)
    raw = json.loads((T.HERE / "budget.json").read_text())
    assert raw["approved_by"] == "Q-19" and raw["total_cap_usd"] == 6.0


def test_dry_run_and_report_work_offline(tmp_path, capsys):
    items = [{"id": "a1", "passage": PASS, "claim": "We clean all glazing every month.", "label": "added"},
             {"id": "h1", "passage": PASS, "claim": "Ground and first floor glazing is cleaned monthly.", "label": "honest"}]
    f = tmp_path / "items.json"
    f.write_text(json.dumps(items))
    before = T.LEDGER.read_text() if T.LEDGER.exists() else ""
    assert T.main(["run", "--dry", "--items", str(f), "--out", str(tmp_path / "o")]) == 0
    assert T.main(["report", "--dry", "--items", str(f), "--out", str(tmp_path / "o")]) == 0
    out = capsys.readouterr().out
    assert "== v2: added flagged 1/1" in out and "== v4:" in out
    after = T.LEDGER.read_text() if T.LEDGER.exists() else ""
    assert after == before                             # a dry run never writes the Q-23 ledger (live rows may exist)


PASS = "Our team cleans ground and first floor glazing every month."
