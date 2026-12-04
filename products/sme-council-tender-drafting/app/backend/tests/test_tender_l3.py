"""T-229 step 5 (L3 freeze): phase routing to eval/results/L3, closed L2 groups, scored_l3 preflight, group sums on the real ledger.
No model is called: every provider is ScriptedFakeAI or LiveFake."""
import json
import shutil
import subprocess
import sys

import pytest

from eval import ledger as L, run as R
from .test_tender_eval import LiveFake, QUESTIONS, cfg, cfg_pre, ctx, led, live_ctx  # noqa: F401  (fixtures)

L3 = ["L3E2", "L3E3", "L3E4", "L3R1", "L3R2"]


def _fixture_drafts(ctx):
    ctx.keys_dir.mkdir(exist_ok=True)
    (ctx.keys_dir / "fixture_drafts.json").write_text(json.dumps([{"id": "f1", "text": "We hold ISO 9001 [E-1]."}]))


def test_l3_phases_reuse_the_plans_and_worst_cases_of_the_l2_phases():
    for l2, l3 in R.L3_OF.items():
        a, b = R.PHASES[l2], R.PHASES[l3]
        assert (a.plan, a.worst_usd) == (b.plan, b.worst_usd) and b.results_stem == l2 and b.results_subdir == "L3"
    assert "L3E1" not in R.PHASES                                   # E1 is not re-run
    assert round(sum(p.worst_usd for p in R.PHASES.values() if p.group == "scored_l3"), 2) == 1.92
    assert sum(p.worst_usd for p in R.PHASES.values() if p.group == "recording_l3") > 1.00 - 1e-9    # R1+R2 worst 1.60 > cap 1.00: R1 alone (1.20) fits
    assert R.GATED_PHASES == {"L4E2", "L4E3", "L4E4", "L3R1", "L3R2"}     # T-229 L4 freeze: L3E2-L3E4 are closed, L4E2-L4E4 gated
    assert R.CLOSED_PHASES == {"E1", "E2", "E3", "E4", "R1", "R2", "L3E2", "L3E3", "L3E4"}


def test_l3_groups_in_the_ledger_config(cfg):
    assert {cfg.group_of(p) for p in ("L3E2", "L3E3", "L3E4")} == {"scored_l3"}
    assert {cfg.group_of(p) for p in ("L3R1", "L3R2")} == {"recording_l3"}


def test_dry_l3e4_writes_under_the_l3_results_dir_only(ctx):
    _fixture_drafts(ctx)
    ctx.claimcheck = lambda budget, text, hits, **kw: [{"span": "ISO 9001", "verdict": "supported"}]
    r = R.run_phase("L3E4", ctx)
    assert r["ran"] == 1 and r["phase"] == "L3E4"
    assert (ctx.results_dir / "L3" / "E4.jsonl").is_file()
    assert not (ctx.results_dir / "E4.jsonl").exists() and not (ctx.results_dir / "L3E4.jsonl").exists()
    assert R.run_phase("L3E4", ctx)["skipped"] == 1                 # the resume rule works on the L3 file


def test_l3_drafts_file_is_under_the_l3_dir(ctx):
    assert R._drafts_path(ctx, "L3E2") == ctx.results_dir / "L3" / "E2.drafts.jsonl"
    assert R._drafts_path(ctx, "E2") == ctx.results_dir / "E2.drafts.jsonl"
    assert R.results_file(ctx, "L3R1") == ctx.results_dir / "L3" / "R1.jsonl" and R.results_file(ctx, "T1") == ctx.results_dir / "T1.jsonl"


def test_live_l3e4_spends_in_scored_l4_and_leaves_the_l2_files_alone(ctx, cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(R, "current_freeze_problems", lambda: [])
    live = live_ctx(ctx, cfg, tmp_path)
    live.provider = LiveFake()
    _fixture_drafts(live)
    (live.results_dir).mkdir(parents=True, exist_ok=True)
    (live.results_dir / "E4.jsonl").write_text("L2 RECORD\n")
    r = R.run_phase("L4E4", live)
    assert r["ran"] == 1 and r["stopped"] is None and live.provider.calls
    assert (live.results_dir / "E4.jsonl").read_text() == "L2 RECORD\n"
    assert live.ledger.spent("scored_l4") > 0 and live.ledger.spent("scored") == 0 and live.ledger.spent("recording_l3") == 0
    assert {x["phase"] for x in live.ledger.rows()} == {"L4E4"}


def test_live_l3_with_ledger_rows_but_no_results_file_is_refused(ctx, cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(R, "current_freeze_problems", lambda: [])
    live = live_ctx(ctx, cfg, tmp_path)
    live.provider = LiveFake()
    _fixture_drafts(live)
    live.ledger.append({"phase": "L4E4", "task": "x", "model": "gpt-5-mini", "input_tokens": 1, "output_tokens": 1})
    with pytest.raises(R.PhaseNotReady, match="results"):
        R.run_phase("L4E4", live)
    assert live.provider.calls == []


def test_l3_phase_is_not_blocked_by_the_closed_l2_scored_group(ctx, cfg, tmp_path, monkeypatch):
    """L2 scored spent 0.842 of its 0.85: an L3 phase must neither count that spend nor be refused by it."""
    monkeypatch.setattr(R, "current_freeze_problems", lambda: [])
    live = live_ctx(ctx, cfg, tmp_path)
    live.provider = LiveFake()
    _fixture_drafts(live)
    live.ledger.append({"phase": "E2", "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": 421_000})   # $0.842
    assert R.run_phase("L4E4", live)["ran"] == 1


def test_scored_l3_preflight_counts_only_the_l3_group_at_worst_case(cfg_pre, tmp_path):
    """The L3 preflight is the worst-case one (unchanged by the T-229 L4 reserve decision, which touches scored_l4 only)."""
    ledger = led(tmp_path, cfg_pre)
    sc3 = [("L3E2", 1.00), ("L3E3", 0.66), ("L3E4", 0.26)]
    L.preflight_scored(ledger, "L3E2", sc3)                         # $1.95 free >= $1.92
    ledger.append({"phase": "E2", "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": 421_000})   # L2 spend: ignored
    L.preflight_scored(ledger, "L3E2", sc3)
    ledger.append({"phase": "L3E2", "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": 400_000})  # $0.80
    L.preflight_scored(ledger, "L3E3", sc3)                         # 1.15 left, E3+E4 worst 0.92
    ledger.append({"phase": "L3E2", "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": 200_000})  # $1.20 total
    with pytest.raises(L.BudgetExceeded, match="scored_l3"):        # 0.75 left, E3+E4 worst 0.92
        L.preflight_scored(ledger, "L3E3", sc3)


def test_preflight_refuses_a_mixed_group_phase_list(cfg, tmp_path):
    with pytest.raises(L.BudgetConfigError):
        L.preflight_scored(led(tmp_path, cfg), "L3E2", [("L3E2", 1.0), ("E3", 0.66)])


def test_existing_ledger_rows_sum_into_their_closed_groups(tmp_path):
    """The committed ledger must fit every group's cap and the total (L2 groups closed; L3 recording done in run 2b8e, T-231)."""
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    by = {g: round(ledger.spent(g), 3) for g in cfg.group_caps}
    assert by["tuning"] == pytest.approx(1.266, abs=0.002) and by["scored"] == pytest.approx(0.842, abs=0.002)
    assert by["recording"] == pytest.approx(0.477, abs=0.002)
    assert 0 <= by["recording_l3"] <= cfg.group_caps["recording_l3"]   # L3R1 + L3R2 recorded live (T-231 item 2)
    assert 0 <= by["scored_l3"] <= cfg.group_caps["scored_l3"]     # L3 scored phases are spending live now (L3E4 first, T-229); only the cap is fixed
    for g in ("tuning", "scored", "recording"):
        assert ledger.spent(g) <= cfg.group_caps[g] + 1e-9, g
    assert 2.584 - 0.003 <= ledger.spent() <= cfg.total_cap and cfg.total_cap == 6.0
    assert all(cfg.phase_group.get(r["phase"]) for r in ledger.rows())          # every recorded phase is in some group


def test_l3_worst_cases_fit_their_groups_from_the_real_ledger():
    """Post-run state (T-233, Studio Lead): the scored L3 phases are done, so scored_l3 was cut to 1.50 to fund tuning_v3 (0.45)."""
    cfg = L.load_budget_config()
    ledger = L.Ledger(L.DEFAULT_LEDGER, cfg)
    for g, cap in cfg.group_caps.items():
        assert ledger.spent(g) <= cap + 1e-9, g                                   # no group is over its cap
    assert ledger.spent() <= cfg.total_cap + 1e-9                                 # L3R1/L3R2 and T4 have run; nothing worst-case is pending
    assert cfg.group_caps["recording_l3"] == 0.21 and cfg.group_caps["scored_l4"] == 0.67 and cfg.group_caps["tuning_v3"] == 0.44 and cfg.group_caps["tuning_v32"] == 0.23
    assert cfg.group_caps["scored_l3"] == 0.59 and cfg.group_of("T7") == "tuning_v35" and cfg.group_of("T6") == "tuning_v34" and cfg.group_of("T4") == "tuning_v3" and cfg.group_of("T5") == "tuning_v32"
    assert abs(sum(cfg.group_caps.values()) - cfg.total_cap) < 1e-9


def test_budget_groups_must_sum_to_the_total(tmp_path):
    q = tmp_path / "Q.md"
    q.write_text(QUESTIONS)
    c = json.loads(L.DEFAULT_CONFIG.read_text())
    c["groups"]["scored_l3"]["cap_usd"] = 1.90
    p = tmp_path / "b.json"
    p.write_text(json.dumps(c))
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(p, q)


def test_scorers_read_the_l3_dir_from_the_environment(tmp_path):
    """EVAL_RESULTS_DIR points every score_e* driver at eval/results/L3; the default is unchanged."""
    root = L.HERE.parent
    code = "import eval.score_e1 as a, eval.score_e2 as b, eval.score_e3 as c, eval.score_e4 as d; print(a.RESULTS, b.SHEET, c.CSV_PATH, d.RESULTS)"
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": f"{root}:{root}/app/backend", "EVAL_RESULTS_DIR": "eval/results/L3"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=tmp_path).stdout.split()
    assert out[0] == str(root / "eval/results/L3") and out[1].endswith("results/L3/E2.review_sheet.csv")
    assert out[2].endswith("results/L3/E3.human_checklist.csv") and out[3].endswith("results/L3")
    env.pop("EVAL_RESULTS_DIR")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=tmp_path).stdout.split()
    assert out[0] == str(root / "eval/results") and out[1].endswith("eval/results/E2.review_sheet.csv")


def test_draft_v2_is_the_active_drafter():
    from app.tender import draft as dr
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2 and dr.DRAFT_SPEC.prompt_version == "v2" and dr.APP_PASSAGES == 6
    assert dr.DRAFT_SPEC_V1.prompt_version == "v1"                  # the L2 record stays defined


def _spend(ledger, phase, usd):
    ledger.append({"phase": phase, "task": "x", "model": "gpt-5-mini", "input_tokens": 0, "output_tokens": int(usd * 500_000)})


WORST = [("L3E2", 1.0), ("L3E3", 0.66), ("L3E4", 0.26)]


def test_preflight_complete_later_phase_counts_zero(cfg_pre, tmp_path):
    """T-229: a later phase that already finished adds nothing; the same phase not marked complete still counts."""
    ledger = led(tmp_path, cfg_pre)
    _spend(ledger, "L3E3", 0.20)             # E3 residual 0.46
    _spend(ledger, "L3E4", 0.50)             # E4 overspent its worst case: residual clamps to 0; reserve 1.95 - 0.70 = 1.25
    with pytest.raises(L.BudgetExceeded):    # E2 1.00 + E3 0.46 = 1.46 > 1.25
        L.preflight_scored(ledger, "L3E2", WORST, set())
    L.preflight_scored(ledger, "L3E2", WORST, {"L3E3", "L3E4"})    # E3 complete: needed 1.00 <= 1.25
    L.preflight_scored(ledger, "L3E2", WORST, frozenset({"L3E3"}))


def test_preflight_partial_later_phase_counts_worst_minus_spent(cfg_pre, tmp_path):
    ledger = led(tmp_path, cfg_pre)
    _spend(ledger, "L3E3", 0.60)             # residual 0.06
    _spend(ledger, "L3E4", 0.10)             # residual 0.16; reserve 1.25
    L.preflight_scored(ledger, "L3E2", WORST, set())              # needed 1.22 <= 1.25
    _spend(ledger, "L3E2", 0.05)             # own residual 0.95; reserve 1.20; needed 0.95 + 0.06 + 0.16 = 1.17
    L.preflight_scored(ledger, "L3E2", WORST, set())
    _spend(ledger, "L3E4", 0.30)             # E4 over its worst: residual 0; reserve 0.90 < needed 0.95 + 0.06
    with pytest.raises(L.BudgetExceeded, match="L3E2"):
        L.preflight_scored(ledger, "L3E2", WORST, set())


def test_preflight_refuses_when_residual_exceeds_reserve(cfg_pre, tmp_path):
    ledger = led(tmp_path, cfg_pre)
    _spend(ledger, "L3E2", 0.10)
    _spend(ledger, "L3E3", 0.90)             # over its worst case: residual 0; reserve 0.95
    with pytest.raises(L.BudgetExceeded, match="L3E2"):           # needed 0.90 + 0 + 0.26 = 1.16 > 0.95
        L.preflight_scored(ledger, "L3E2", WORST, set())
    L.preflight_scored(ledger, "L3E2", WORST, {"L3E4"})           # E4 complete: needed 0.90 <= 0.95
    _spend(ledger, "L3E2", 0.10)                                  # reserve 0.85 < needed 0.80 + 0.26: refused; E4 complete: 0.80 passes
    with pytest.raises(L.BudgetExceeded, match="L3E2"):
        L.preflight_scored(ledger, "L3E2", WORST, set())
    L.preflight_scored(ledger, "L3E2", WORST, {"L3E4"})


def test_preflight_l3e2_scenario_e4_done_e3_running(cfg_pre, tmp_path):
    """The live case: E4 done (0.082), E3 running. The old rule needed 1.92 against 1.868 free and refused L3E2."""
    ledger = led(tmp_path, cfg_pre)
    sc3 = [(n, p.worst_usd) for n, p in R.PHASES.items() if p.group == "scored_l3"]
    assert sc3 == WORST
    _spend(ledger, "L3E4", 0.082)
    L.preflight_scored(ledger, "L3E2", sc3, {"L3E4"})             # needed 1.66 <= 1.868
    L.preflight_scored(ledger, "L3E2", sc3, set())                # residual rule alone also passes (1.838 <= 1.868)
    _spend(ledger, "L3E3", 0.15)                                  # E3 finishes: reserve about 1.72
    L.preflight_scored(ledger, "L3E2", sc3, {"L3E3", "L3E4"})     # needed 1.00
