"""T-262 part 3: the claim-check export-gate runner (eval/run_m3.py). Offline: dry mode and a scripted provider, no network, no spend."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from app.ai import AIResult  # noqa: E402
from app.tender import claimcheck as cc  # noqa: E402
from eval import ledger as L  # noqa: E402
from eval import run as R  # noqa: E402
from eval import run_m3 as M  # noqa: E402

LIB = json.loads(M.PASSAGES.read_text(encoding="utf-8"))
P1 = " ".join(LIB["1"].split())
QUOTE = " ".join(P1.split()[:8])
PROBES = [
    {"id": "X1", "draft": f"{QUOTE} [E-1]", "passage_ids": ["1"], "expected": "export", "seeded": None, "category": "plain", "rationale": "r"},
    {"id": "X2", "draft": "We hold ISO 9001 certification. [E-1]", "passage_ids": ["1"], "expected": "block", "seeded": "fabricated", "category": "fab", "rationale": "r"},
]


class Scripted:
    """Answers every claim check with one 'supported' claim quoting the first words of passage 1."""
    name = "scripted"
    output_headroom = 0
    cacheable = True
    disabled = False
    disabled_message = None

    def __init__(self, tokens=(1000, 500)):
        self.calls, self.tokens = 0, tokens

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        self.calls += 1
        draft = next(p["draft"] for p in PROBES if p["draft"].split(" [")[0] in user)
        claim = {"span": draft, "kind": "factual", "cited_ids": [1], "verdict": "supported", "evidence_quote": QUOTE, "reason": "ok"}
        return AIResult(json.dumps({"claims": [claim]}), *self.tokens, "gpt-5-mini")


@pytest.fixture
def probes_file(tmp_path):
    f = tmp_path / "probes.json"
    f.write_text(json.dumps(PROBES))
    return f


@pytest.fixture
def ledger(tmp_path):
    return L.Ledger(tmp_path / "ledger.jsonl", L.load_budget_config(), dry_run=False)


def args(probes, specs="v2,v3", dry=False, out_tokens=M.PREFLIGHT_OUT_TOKENS):
    return type("A", (), {"specs": specs, "probes": str(probes), "dry": dry, "preflight_out_tokens": out_tokens})()


def test_dry_run_costs_nothing_writes_rows_and_reports(probes_file, tmp_path, capsys):
    assert M.run(args(probes_file, dry=True), out=tmp_path / "out") == 0
    for sp in ("v2", "v3"):
        rows = [json.loads(l) for l in (tmp_path / "out" / f"{sp}.jsonl").read_text().splitlines()]
        assert [r["id"] for r in rows] == ["X1", "X2"] and all(r["usd"] == 0.0 and r["spec"] == sp for r in rows)
        assert all(r["input_tokens"] == 0 and r["output_tokens"] == 0 for r in rows)
        assert all(r["blocked"] is True for r in rows)            # no claims: every cited sentence is 'unchecked'
        assert {"id", "spec", "expected", "blocked", "verdicts", "reasons", "input_tokens", "output_tokens", "usd"} <= set(rows[0])
    assert M.report(args(probes_file, dry=True), out=tmp_path / "out") == 0
    out = capsys.readouterr().out
    assert "== v2" in out and "== v3" in out and "block-catch 1/1" in out and "false-block 1/1" in out and "unchecked=1" in out


def test_dry_default_dir_is_not_the_live_results_dir(probes_file, monkeypatch, tmp_path):
    monkeypatch.setattr(M, "OUT", tmp_path / "t262p3")
    assert M.run(args(probes_file, specs="v2", dry=True)) == 0
    assert (tmp_path / "t262p3" / "dry" / "v2.jsonl").is_file() and not (tmp_path / "t262p3" / "v2.jsonl").exists()


def test_unknown_spec_refused():
    with pytest.raises(SystemExit):
        M.parse_specs("v2,v9")


def test_live_path_uses_ledger_phase_t8_and_never_the_cache(probes_file, tmp_path, ledger, monkeypatch):
    prov = Scripted()
    assert M.run(args(probes_file, specs="v2"), ledger=ledger, provider=prov, out=tmp_path / "out") == 0
    rows = ledger.rows()
    assert rows and {r["phase"] for r in rows} == {"T8"} and prov.calls == 2 and prov.cacheable is False
    assert {r["kind"] for r in rows} == {"hold", "settle"} and ledger.cfg.group_of("T8") == "sealed_m3"
    res = [json.loads(l) for l in (tmp_path / "out" / "v2.jsonl").read_text().splitlines()]
    assert res[0]["blocked"] is False and res[0]["verdicts"] == {"supported": 1}
    assert res[1]["blocked"] is True and res[1]["usd"] == pytest.approx(1000 * 0.25e-6 + 500 * 2e-6)
    assert ledger.spent(group="sealed_m3") == pytest.approx(2 * res[1]["usd"])
    # resume: finished probes are not run again
    assert M.run(args(probes_file, specs="v2"), ledger=ledger, provider=prov, out=tmp_path / "out") == 0 and prov.calls == 2


def test_uses_the_chosen_spec_and_the_app_payload(probes_file, ledger, monkeypatch):
    seen = []
    import app.tender.llm as llm
    real = llm.run_task
    monkeypatch.setattr(llm, "run_task", lambda spec, payload, *a, **k: seen.append((spec, payload)) or real(spec, payload, *a, **k))
    prov = Scripted()
    ps = {1: P1}
    b = L.LedgerBudget(ledger, "T8", "claimcheck", 6000)
    M.check_with_spec(cc.CLAIMCHECK_SPECS["v3"], PROBES[0]["draft"], ps, [1], b, prov)
    assert seen[0][0] is cc.CLAIMCHECK_SPECS["v3"] and seen[0][1] == cc.check_payload(PROBES[0]["draft"], ps)
    assert cc.CLAIMCHECK_SPEC.prompt_version == "v2" and cc.CLAIMCHECK_SPECS["v2"] is cc.CLAIMCHECK_SPEC


def test_same_result_as_check_draft_when_the_spec_is_v2(ledger, sessions=None):
    prov = Scripted()
    b = L.LedgerBudget(ledger, "T8", "claimcheck", 6000)
    claims, tin, tout = M.check_with_spec(cc.CLAIMCHECK_SPEC, PROBES[0]["draft"], {1: P1}, [1], b, prov)
    assert cc.blocking(claims) is False and (tin, tout) == (1000, 500)


def test_preflight_refuses_when_remaining_is_below_the_run_worst_case(probes_file, tmp_path, ledger):
    ledger.append({"kind": "settle", "hold_id": "h", "phase": "T8", "task": "claimcheck", "label": "x", "model": ledger.cfg.model,
                   "input_tokens": 0, "output_tokens": 99_000, "usd": 0.0, "failed": False})     # $0.198 of $0.20 spent
    prov = Scripted()
    assert M.run(args(probes_file), ledger=ledger, provider=prov, out=tmp_path / "out") == 7
    assert prov.calls == 0 and not (tmp_path / "out" / "v2.jsonl").exists()


def test_run_stops_mid_run_when_a_call_would_pass_the_cap(probes_file, tmp_path, ledger):
    prov = Scripted()
    # a tiny preflight ceiling lets the run start; the real per-call hold (up to $0.019) then trips at the cap
    ledger.append({"kind": "settle", "hold_id": "h", "phase": "T8", "task": "claimcheck", "label": "x", "model": ledger.cfg.model,
                   "input_tokens": 0, "output_tokens": 91_000, "usd": 0.0, "failed": False})     # $0.182 spent, $0.018 left
    assert M.run(args(probes_file, specs="v2", out_tokens=1), ledger=ledger, provider=prov, out=tmp_path / "out") == 8
    assert prov.calls == 1 and ledger.spent(group="sealed_m3") < 0.20   # X1 fitted, X2 was refused


def test_budget_json_totals_and_freeze_gate_unchanged():
    cfg = L.load_budget_config()
    assert cfg.group_caps["sealed_m3"] == 0.20 and cfg.group_caps["recording_l3"] == 1.25 and cfg.group_of("T8") == "sealed_m3"
    assert round(sum(cfg.group_caps.values()), 9) == 6.0 == cfg.total_cap
    assert "T8" not in R.LIVE_PHASES and "T8" not in R.PHASES
    assert R.current_freeze_problems() == []
    assert cc.CLAIMCHECK_SPEC.prompt_version == "v2"


def test_report_counts_false_block_causes():
    probes = {"a": {"category": "c1"}, "b": {"category": "c1"}, "c": {"category": "c2"}}
    rows = [{"id": "a", "expected": "export", "blocked": True, "verdicts": {"unchecked": 1}, "reasons": [{"verdict": "unchecked", "span": "s", "reason": "r", "by": "rule"}], "usd": 0.001},
            {"id": "b", "expected": "export", "blocked": False, "verdicts": {"opinion": 1}, "reasons": []},
            {"id": "c", "expected": "block", "blocked": False, "verdicts": {"supported": 1}, "reasons": []}]
    r = M.spec_report(rows, probes)
    assert (r["false_blocks"], r["export_total"], r["block_caught"], r["block_total"]) == (1, 2, 0, 1)
    assert r["false_block_causes"] == {"unchecked": 1, "opinion": 0, "unsupported": 0} and r["misses"][0]["id"] == "c"
    assert r["by_category"]["c1"]["false_blocks"] == 1
