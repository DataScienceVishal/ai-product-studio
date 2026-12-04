"""T-229 L4 freeze (EVAL.md amendment 2026-12-04, no model call, no spend): L4E2-L4E4 are gated, the L3 scored phases are closed,
results go to eval/results/L4, the budget moves money out of finished groups and still sums to the Q-19 total."""
import json

import pytest

from eval import ledger as L, run as R
from .test_tender_eval import LiveFake, cfg, cfg_pre, ctx, led, live_ctx  # noqa: F401  (fixtures)

L4 = ["L4E2", "L4E3", "L4E4"]


def _fixture_drafts(ctx):
    ctx.keys_dir.mkdir(exist_ok=True)
    (ctx.keys_dir / "fixture_drafts.json").write_text(json.dumps([{"id": "f1", "text": "We hold ISO 9001 [E-1]."}]))


def test_l4_phases_are_gated_and_the_l3_scored_phases_are_closed():
    assert set(L4) <= R.GATED_PHASES and not set(L4) & R.CLOSED_PHASES
    assert {"L3E2", "L3E3", "L3E4"} <= R.CLOSED_PHASES and not {"L3E2", "L3E3", "L3E4"} & R.GATED_PHASES
    assert not set(L4) & R.LIVE_PHASES


def test_l4_phases_mirror_the_e_phases():
    for e, l4 in (("E2", "L4E2"), ("E3", "L4E3"), ("E4", "L4E4")):
        a, b = R.PHASES[e], R.PHASES[l4]
        assert (a.plan, a.worst_usd) == (b.plan, b.worst_usd) and b.results_stem == e and b.results_subdir == "L4" and b.group == "scored_l4"
        assert R.PHASES["L3" + e].plan == b.plan and R.L4_OF[e] == l4 and R.L4_OF["L3" + e] == l4
    assert "L4E1" not in R.PHASES
    assert round(sum(R.PHASES[n].worst_usd for n in L4), 2) == 1.92


@pytest.mark.parametrize("phase", ["L3E2", "L3E3", "L3E4"])
def test_live_l3_scored_phases_refuse_and_point_at_l4(ctx, phase, monkeypatch, capsys):
    from app.tender.scripted_ai import ScriptedFakeAI
    from dataclasses import replace

    class Real(ScriptedFakeAI):
        name = "azure"
    monkeypatch.setattr(R, "current_freeze_problems", lambda: [])
    real = replace(ctx, provider=Real())
    with pytest.raises(R.PhaseNotReady, match="closed") as e:
        R.run_phase(phase, real)
    assert "L4" + phase[2:] in str(e.value) and real.provider.calls == []
    for k in R.LIVE_ENV:
        monkeypatch.setenv(k, "x")
    monkeypatch.setattr(R, "build_live_provider", lambda *a, **k: pytest.fail("a provider was built"))
    assert R.main([phase, "--live"]) == 3 and "closed" in capsys.readouterr().err


def test_dry_l3_scored_phase_still_runs_offline(ctx):
    _fixture_drafts(ctx)
    ctx.claimcheck = lambda budget, text, hits, **kw: [{"span": "ISO 9001", "verdict": "supported"}]
    assert R.run_phase("L3E4", ctx)["ran"] == 1


def test_dry_l4e4_writes_under_the_l4_results_dir_only(ctx):
    _fixture_drafts(ctx)
    ctx.claimcheck = lambda budget, text, hits, **kw: [{"span": "ISO 9001", "verdict": "supported"}]
    assert R.run_phase("L4E4", ctx)["ran"] == 1
    assert (ctx.results_dir / "L4" / "E4.jsonl").is_file() and not (ctx.results_dir / "E4.jsonl").exists()
    assert R.results_file(ctx, "L4E2", ".drafts.jsonl") == ctx.results_dir / "L4" / "E2.drafts.jsonl"
    assert R._drafts_path(ctx, "L4E3") == ctx.results_dir / "L4" / "E3.drafts.jsonl"


def test_budget_json_l4_groups():
    cfg = L.load_budget_config()
    assert {cfg.group_of(p) for p in L4} == {"scored_l4"} and {cfg.group_of(p) for p in ("L3E2", "L3E3", "L3E4")} == {"scored_l3"}
    assert cfg.group_caps["scored_l4"] == 0.90 and cfg.group_caps["scored_l3"] == 0.59 and cfg.group_caps["recording_l3"] == 0.21
    assert round(sum(cfg.group_caps.values()), 9) == 6.0 == cfg.total_cap
    assert cfg.scored_l4_preflight_worst == 1.92 == cfg.scored_l3_preflight_worst
    raw = json.loads(L.DEFAULT_CONFIG.read_text())
    assert raw["groups"]["scored_l4"]["phases"] == L4 and raw["groups"]["scored_l3"].get("closed") is True
    assert "T-229 L4" in raw["notes"]


def test_closed_groups_are_closed_at_their_spend_on_the_real_ledger():
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    for g, cap in cfg.group_caps.items():
        assert ledger.spent(g) <= cap + 1e-9, g
    assert ledger.spent("scored_l4") == 0                       # no L4 call has been made at the freeze
    assert cfg.group_caps["scored_l3"] - ledger.spent("scored_l3") < 0.01
    assert cfg.group_caps["recording_l3"] - ledger.spent("recording_l3") < 0.01
    assert ledger.spent() <= cfg.total_cap


def test_scored_l4_preflight_counts_only_the_l4_group(cfg_pre, tmp_path):
    ledger = led(tmp_path, cfg_pre)                           # cfg_pre: scored_l4 at 1.95, as the L3 preflight tests
    sc4 = [(n, p.worst_usd) for n, p in R.PHASES.items() if p.group == "scored_l4"]
    L.preflight_scored(ledger, "L4E2", sc4)
    ledger.append({"phase": "L3E2", "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": 400_000})   # L3 spend: ignored
    L.preflight_scored(ledger, "L4E2", sc4)


def test_real_scored_l4_cap_is_below_the_full_worst_case_so_preflight_refuses():
    """The documented shortfall (EVAL.md 2026-12-04): $0.90 < $1.92 and < L4E2 alone ($1.00); a decision is needed before a live run."""
    cfg = L.load_budget_config()
    ledger = L.Ledger(R.DRY_LEDGER.parent / "nonexistent.jsonl", cfg)
    sc4 = [(n, p.worst_usd) for n, p in R.PHASES.items() if p.group == "scored_l4"]
    with pytest.raises(L.BudgetExceeded, match="scored_l4"):
        L.preflight_scored(ledger, "L4E2", sc4)
