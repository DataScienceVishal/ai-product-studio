"""T-323 slice 1: draft:v4 (inactive), the tune_v4 scorer, preflight, budget group tuning_v4 and the live refusals. No model call."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from app.tender import draft as dr  # noqa: E402
from eval import ledger as L  # noqa: E402
from eval import run as R  # noqa: E402
from eval import tune_v2 as T2  # noqa: E402
from eval import tune_v4 as T4  # noqa: E402

V2_SHA = "c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b"


@pytest.fixture(autouse=True)
def _restore():
    saved = (T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.plan)
    yield
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.plan = saved


def test_v4_registered_inactive_and_v2_sha_unchanged():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v4"] is dr.DRAFT_SPEC_V4 and dr.DRAFT_SPEC_V4.prompt_version == "v4"
    assert dr.draft_spec_sha256("v2") == V2_SHA
    assert dr.draft_spec_sha256("v4") == hashlib.sha256(dr.DRAFT_V4_SYSTEM.encode()).hexdigest()
    assert len({dr.draft_spec_sha256(v) for v in dr.DRAFT_SPECS}) == len(dr.DRAFT_SPECS)
    assert R.current_freeze_problems() == []


def test_v4_keeps_v2_rules_verbatim_and_puts_the_check_last():
    t = dr.DRAFT_V4_SYSTEM
    head, tail = dr.DRAFT_V2_SYSTEM.split("Return JSON:")
    assert t.startswith(head) and t.endswith("Return JSON:" + tail)
    check = t[len(head):t.index("Return JSON:")]
    assert check.startswith("Before you return the JSON")
    assert "\n5. " not in t and "\n6. " not in t          # a restructure, not more numbered rules


def test_v4_contains_the_three_procedures():
    c = dr.DRAFT_V4_SYSTEM[len(dr.DRAFT_V2_SYSTEM.split("Return JSON:")[0]):].lower()
    assert "(a) sub-parts" in c and "silently dropped" in c and "exactly one [needs firm input" in c
    assert "(b) wording" in c and "copy the scope words exactly" in c and "never narrow, widen or paraphrase" in c and "purpose, reason, mechanism" in c
    assert "(c) figures" in c and "smaller, partial, older" in c and "and add a [needs firm input" in c


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "vetting", "s01", "s05", "s09", "tr0", "tr1"])
def test_v4_has_no_held_out_wording(word):
    assert word not in dr.DRAFT_V4_SYSTEM.lower()


# ---------- scorer ----------
ITEM = {"id": "X1", "question": "q", "word_limit": 100, "trap": "partial", "why": "w", "must_not_claim": ["every site"],
        "subparts": [{"name": "audit", "answerable": True, "support_terms": ["audit", "inspection"]},
                     {"name": "certificate", "answerable": False, "support_terms": []}],
        "scope_terms": ["any subcontractor"]}


def test_score_draft_good_answer():
    t = "We inspect any subcontractor on joining [E-1]. Audits run annually [E-2].\n[NEEDS FIRM INPUT: certificate number]"
    s = T4.score_draft(ITEM, t, [1, 2])
    assert s["marker"] and (s["subparts"], s["subparts_covered"]) == (2, 2)
    assert not s["scope_draft_violation"] and s["scope_dropped"] == 0 and s["must_not_claim_hits"] == [] and s["uncited"] == 0


def test_score_draft_bad_answer():
    t = "Our inspection of contractors at every site to improve quality [E-1]. We do things well."
    s = T4.score_draft(ITEM, t, [1])
    assert not s["marker"] and s["subparts_covered"] == 1 - 0 and s["subparts"] == 2   # inspection covered, certificate has no marker
    assert s["scope_draft_violation"] and s["scope_dropped"] == 1
    assert s["must_not_claim_hits"] == ["every site"] and s["uncited"] == 1


def test_uncited_support_term_does_not_cover_an_answerable_subpart():
    s = T4.score_draft(ITEM, "The audit happens yearly. [NEEDS FIRM INPUT: certificate]", [])
    assert s["subparts_covered"] == 1                     # only the marker subpart; the audit sentence has no citation


def _row(trap, marker, covered=0, subs=0, viol=False, uncited=0, claims=1):
    return {"trap": trap, "marker": marker, "subparts": subs, "subparts_covered": covered, "scope_terms": 1 if viol is not None else 0,
            "scope_draft_violation": bool(viol), "must_not_claim_hits": [], "uncited": uncited, "claims": claims}


def test_aggregate_rates():
    rows = [_row("partial", True, 1, 2), _row("missing", False, 2, 2), _row("none", False, 0, 0, True, 1, 2), _row("none", True, 0, 0)]
    a = T4.aggregate(rows)
    assert a["a8_marker_rate_on_traps"] == 0.5 and a["trap_drafts"] == 2
    assert a["none_marker_absent_rate"] == 0.5 and a["none_overmarked"] == 1
    assert a["subpart_coverage"] == 0.75 and a["scope_fidelity"] == 0.75
    assert a["uncited_share"] == pytest.approx(0.2) and a["must_not_claim_hits"] == 0
    assert T4.aggregate([])["a8_marker_rate_on_traps"] is None


def test_score_tag_reads_rows_per_repeat(tmp_path, monkeypatch):
    monkeypatch.setattr(T4, "OUT", tmp_path)
    d = tmp_path / "tg"
    d.mkdir()
    rows = [{"item": f"draft:X1:p{i}", "result": {"text": "Audit done [E-1]. [NEEDS FIRM INPUT: certificate] any subcontractor",
                                                   "retrieved_ids": [1]}} for i in range(2)]
    rows.append({"item": "draft:X1:p2", "result": {"error": "x"}})
    (d / "T9.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    r = T4.score_tag("tg", [ITEM])
    assert r["errors"] == 1 and sorted(r["per_repeat"]) == ["0", "1"] and r["all"]["drafts"] == 2 and r["all"]["subpart_coverage"] == 1.0


# ---------- budget, preflight, refusals ----------
def test_budget_has_tuning_v4_and_total_is_6():
    cfg = L.load_budget_config()
    assert cfg.group_caps["tuning_v4"] == 0.15 and cfg.group_caps["scored_l4"] == 0.82 and cfg.group_of("T9") == "tuning_v4"
    assert round(sum(cfg.group_caps.values()), 9) == 6.0 == cfg.total_cap
    assert "tuning_v4" not in cfg.closed_groups and "T9" not in R.PHASES and "T9" not in R.LIVE_PHASES
    assert "T-323" in json.loads(L.DEFAULT_CONFIG.read_text())["notes"]


def test_configure_points_at_t9_t323_and_the_budget_cap():
    T4.configure()
    assert (T2.PHASE, T2.OUT.name, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap) == ("T9", "t323", 0.15, 0.15)


def _items_file(tmp_path, items=None):
    p = tmp_path / "items.json"
    p.write_text(json.dumps(items or [ITEM, {**ITEM, "id": "X2", "trap": "none"}]))
    return p


def test_preflight_prints_cost_without_calling(tmp_path, capsys):
    assert T4.main(["preflight", "--items", str(_items_file(tmp_path)), "--k", "3"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["calls"] == 12 and out["cap_usd"] == 0.15 and 0 < out["expected_total_usd"] < out["worst_total_usd"]


def test_run_refuses_without_live(tmp_path, capsys):
    assert T4.main(["run", "--items", str(_items_file(tmp_path)), "--tag", "t", "--spec", "v4"]) == 2
    assert "--live" in capsys.readouterr().err


def test_run_refuses_without_items_or_with_a_bad_file(tmp_path, capsys):
    assert T4.main(["run", "--live", "--tag", "t", "--spec", "v4"]) == 2
    assert T4.main(["run", "--live", "--items", str(tmp_path / "nope.json"), "--tag", "t", "--spec", "v4"]) == 3
    assert T4.main(["run", "--live", "--items", str(_items_file(tmp_path, [{**ITEM, "id": "TR07"}])), "--tag", "t", "--spec", "v4"]) == 3
    assert not (T4.OUT / "t").exists()


def test_load_items_validation(tmp_path):
    with pytest.raises(ValueError):
        T4.load_items(_items_file(tmp_path, [{**ITEM, "trap": "weird"}]))
    with pytest.raises(ValueError):
        T4.load_items(_items_file(tmp_path, [{**ITEM, "subparts": [{"name": "a", "answerable": True, "support_terms": []}]}]))
    assert len(T4.load_items(_items_file(tmp_path))) == 2
