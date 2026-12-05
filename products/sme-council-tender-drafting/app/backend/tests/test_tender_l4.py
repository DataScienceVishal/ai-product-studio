"""T-229 L4 freeze (EVAL.md amendment 2026-12-04, no model call, no spend): L4E2-L4E4 are gated, the L3 scored phases are closed,
results go to eval/results/L4, the budget moves money out of finished groups and still sums to the Q-19 total."""
import json

import pytest

from eval import ledger as L, run as R
from .test_tender_eval import LiveFake, cfg, cfg_pre, ctx, led, live_ctx  # noqa: F401  (fixtures)


@pytest.fixture
def cfg_l4_historical_caps():
    """The real budget, but with scored_l4 at its pre-T-323 0.97: the reserve arithmetic tests below were written for that cap (T-323
    cut the group to 0.82 and then 0.67, which no longer holds the 1.5 x expected reserve of 0.874 on a fresh ledger; L4 is finished,
    so a rerun needs a new decision)."""
    import dataclasses
    c = L.load_budget_config()
    return dataclasses.replace(c, group_caps={**c.group_caps, "scored_l4": 0.97})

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
    assert cfg.group_caps["scored_l4"] == 0.58 and cfg.group_caps["scored_l3"] == 0.59 and cfg.group_caps["recording_l3"] == 0.21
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
    assert ledger.spent("scored_l4") <= cfg.group_caps["scored_l4"] + 1e-9   # review M1: holds after live L4 spend too
    assert cfg.group_caps["scored_l3"] - ledger.spent("scored_l3") < 0.01
    assert cfg.group_caps["recording_l3"] - ledger.spent("recording_l3") < 0.01
    assert ledger.spent() <= cfg.total_cap


def _sc4():
    return [(n, p.worst_usd) for n, p in R.PHASES.items() if p.group == "scored_l4"]


def _spend(ledger, phase, usd):
    ledger.append({"phase": phase, "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": round(usd / 2e-6)})


# ---- T-229 L4 reserve decision (Studio Lead, 2026-12-04, run ed1a) ----

def test_scored_l4_preflight_counts_only_the_l4_group(cfg_l4_historical_caps, tmp_path):
    cfg = cfg_l4_historical_caps
    ledger = led(tmp_path, cfg)
    L.preflight_scored(ledger, "L4E2", _sc4())
    _spend(ledger, "L3E2", 0.80)                                  # L3 spend: ignored
    L.preflight_scored(ledger, "L4E2", _sc4())


def test_l4e2_preflight_passes_on_the_real_budget_and_ledger():
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    if ledger.spent("scored_l4") > 0:                             # review M1: a freeze-time snapshot; live L4 spend changes it
        pytest.skip("scored_l4 has live spend; the freeze-time reserve check no longer applies")
    assert cfg.scored_l4_expected == {"L4E2": 0.3756, "L4E3": 0.1252, "L4E4": 0.0818} and cfg.scored_l4_factor == 1.5
    assert 1.5 * sum(cfg.scored_l4_expected.values()) == pytest.approx(0.8739, abs=1e-4)
    L.preflight_scored(ledger, "L4E2", _sc4())                    # needs 0.874 free (T-323: group now 0.82, so this skips once any L4 spend exists)
    assert cfg.group_caps["scored_l4"] - ledger.spent("scored_l4") >= 0.874
    assert cfg.total_cap - ledger.spent() >= cfg.group_caps["scored_l4"]     # the whole group is also free in the Q-19 total


def test_l4_preflight_refused_when_remaining_is_below_1_5x_expected(cfg_l4_historical_caps, tmp_path):
    cfg = cfg_l4_historical_caps
    import dataclasses
    need = 1.5 * (0.3756 + 0.1252 + 0.0818)                       # 0.8739
    short = dataclasses.replace(cfg, group_caps={**cfg.group_caps, "scored_l4": 0.87})
    with pytest.raises(L.BudgetExceeded, match=r"scored_l4 reserve \$0\.87 .* \$0\.87"):
        L.preflight_scored(led(tmp_path, short), "L4E2", _sc4())
    ok = dataclasses.replace(cfg, group_caps={**cfg.group_caps, "scored_l4": 0.88})
    assert 0.87 < need < 0.88
    L.preflight_scored(led(tmp_path, ok), "L4E2", _sc4())
    L.preflight_scored(led(tmp_path, short), "L4E2", _sc4(), complete={"L4E3", "L4E4"})    # L4E2 alone (0.5634) fits


def test_l4_preflight_reserve_is_less_what_the_phase_spent_never_below_zero(cfg_l4_historical_caps, tmp_path):
    cfg = cfg_l4_historical_caps
    ledger = led(tmp_path, cfg)
    _spend(ledger, "L4E2", 0.70)                                  # over its 0.5634 reserve: counts 0 (not -0.137); 0.27 left < E3+E4 0.3105
    with pytest.raises(L.BudgetExceeded, match="scored_l4 reserve"):
        L.preflight_scored(ledger, "L4E2", _sc4())
    L.preflight_scored(ledger, "L4E2", _sc4(), complete={"L4E3"})        # E4 only: 0.1227 <= 0.27


def test_l4_preflight_uses_the_expected_not_the_worst_case(cfg_l4_historical_caps, tmp_path):
    cfg = cfg_l4_historical_caps
    ledger = led(tmp_path, cfg)
    _spend(ledger, "L4E2", 0.40)
    L.preflight_scored(ledger, "L4E3", _sc4())                    # 0.57 left; E3+E4 = 0.3105 (their worst cases would need 0.92)


def test_l2_and_l3_preflight_stay_at_the_worst_case(cfg_l4_historical_caps, tmp_path):
    cfg = cfg_l4_historical_caps
    """L2 ("scored") and L3 (scored_l3) are closed groups; their preflight is byte-for-byte the worst-case rule."""
    ledger = led(tmp_path, cfg)
    sc3 = [("L3E2", 1.00), ("L3E3", 0.66), ("L3E4", 0.26)]
    with pytest.raises(L.BudgetExceeded, match="scored_l3 reserve"):      # 0.59 free < 1.92 worst, though 1.5 x 0.5826 would fit
        L.preflight_scored(ledger, "L3E2", sc3)
    sc2 = [(n, p.worst_usd) for n, p in R.PHASES.items() if p.group == "scored"]
    with pytest.raises(L.BudgetExceeded, match="scored reserve"):
        L.preflight_scored(ledger, "E2", sc2)


def test_closed_groups_are_closed_in_budget_json_and_config():
    cfg = L.load_budget_config()
    raw = json.loads(L.DEFAULT_CONFIG.read_text())
    closed = {g for g, v in raw["groups"].items() if v.get("closed") is True}
    assert closed == set(L.APPROVED_CLOSED) == set(cfg.closed_groups)
    assert closed == {"tuning", "scored", "recording", "scored_l3", "tuning_v3", "tuning_v32", "tuning_v34", "tuning_v35"}
    assert not closed & {"scored_l4", "recording_l3", "sealed_m3"}            # sealed_m3 stays open: live sealed probes may follow
    assert {g: cfg.group_caps[g] for g in closed if g.startswith("tuning_v")} == {"tuning_v3": 0.44, "tuning_v32": 0.23, "tuning_v34": 0.13, "tuning_v35": 0.38}


def test_a_closed_group_refuses_a_live_hold_even_with_room(tmp_path):
    cfg = L.load_budget_config()
    ledger = L.Ledger(tmp_path / "ledger.jsonl", cfg, dry_run=False)
    for phase in ("T1", "E2", "R1", "L3E2", "T4", "T5", "T6", "T7"):
        with pytest.raises(L.BudgetExceeded, match="is closed"):
            ledger.reserve(phase, "x", "y", 0.0001)
    assert not (tmp_path / "ledger.jsonl").exists() or not (tmp_path / "ledger.jsonl").read_text()
    assert ledger.reserve("L4E2", "x", "y", 0.01) and ledger.reserve("T8", "x", "y", 0.01)   # open groups still hold


def test_closed_groups_cover_their_real_spend_including_unsettled_holds():
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    for g in cfg.closed_groups:
        assert ledger.spent(g) <= cfg.group_caps[g] + 1e-9, g
    for g in ("tuning_v3", "tuning_v32", "tuning_v34", "tuning_v35"):
        assert cfg.group_caps[g] - ledger.spent(g) < 0.0100001, g              # rounded up to the cent, no more
    assert ledger.spent("sealed_m3") <= cfg.group_caps["sealed_m3"]


def test_caps_sum_to_exactly_six():
    cfg = L.load_budget_config()
    assert sum(round(c * 100) for c in cfg.group_caps.values()) == 600 and cfg.total_cap == 6.0


@pytest.mark.parametrize("key,bad", [("scored_l4_preflight_expected_usd", {"L4E2": 0.3, "L4E3": 0.1}),
                                     ("scored_l4_preflight_expected_usd", {"L4E2": 0.3, "L4E3": 0.1, "L4E4": 0}),
                                     ("scored_l4_preflight_expected_usd", None), ("scored_l4_preflight_factor", 0.9),
                                     ("scored_l4_preflight_factor", "1.5"), ("scored_l4_preflight_factor", True)])
def test_l4_preflight_keys_are_validated(tmp_path, key, bad):
    q = tmp_path / "Q.md"
    from .test_tender_eval import QUESTIONS
    q.write_text(QUESTIONS)
    c = json.loads(L.DEFAULT_CONFIG.read_text())
    c[key] = bad
    p = tmp_path / "b.json"
    p.write_text(json.dumps(c))
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(p, q)


def test_a_group_closed_or_opened_against_the_approved_set_is_refused(tmp_path):
    from .test_tender_eval import QUESTIONS
    q = tmp_path / "Q.md"
    q.write_text(QUESTIONS)
    for g, val in (("tuning_v3", False), ("scored_l4", True), ("sealed_m3", True)):
        c = json.loads(L.DEFAULT_CONFIG.read_text())
        c["groups"][g]["closed"] = val
        p = tmp_path / "b.json"
        p.write_text(json.dumps(c))
        with pytest.raises(L.BudgetConfigError, match="closed groups"):
            L.load_budget_config(p, q)


def test_config_and_freeze_are_clean():
    assert R.current_freeze_problems() == []
    import subprocess, sys, os
    env = {k: v for k, v in os.environ.items() if not k.startswith("AZURE_OPENAI_")}
    root = L.DEFAULT_CONFIG.parent.parent
    out = subprocess.run([sys.executable, "-m", "eval.run", "config"], cwd=root, env={**env, "PYTHONPATH": str(root)}, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr


def test_l4e2_preflight_refuses_on_the_real_budget_and_ledger():
    """Pins the T-323 decision: scored_l4 is now 0.67 (L4 finished, spent 0.572), so a rerun of L4E2 fails loudly and needs a new decision."""
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    with pytest.raises(L.BudgetExceeded, match="scored_l4 reserve"):
        L.preflight_scored(ledger, "L4E2", _sc4())
