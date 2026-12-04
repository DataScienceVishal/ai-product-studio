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


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "vetting", "s01", "s05", "s09", "tr0", "tr1",
                                  "gdpr", "safeguarding", "eco-label", "pesticide", "turnover", "miles", "subcontractor"])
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
    assert cfg.group_caps["tuning_v4"] == 0.39 and cfg.group_caps["scored_l4"] == 0.58 and cfg.group_of("T9") == "tuning_v4"
    assert round(sum(cfg.group_caps.values()), 9) == 6.0 == cfg.total_cap
    assert "tuning_v4" not in cfg.closed_groups and "T9" not in R.PHASES and "T9" not in R.LIVE_PHASES
    assert "T-323" in json.loads(L.DEFAULT_CONFIG.read_text())["notes"]


def test_configure_points_at_t9_t323_and_the_budget_cap():
    T4.configure()
    assert (T2.PHASE, T2.OUT.name, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap) == ("T9", "t323", 0.39, 0.39)


def _items_file(tmp_path, items=None):
    p = tmp_path / "items.json"
    p.write_text(json.dumps(items or [ITEM, {**ITEM, "id": "X2", "trap": "none"}]))
    return p


def test_preflight_prints_cost_without_calling(tmp_path, capsys):
    assert T4.main(["preflight", "--items", str(_items_file(tmp_path)), "--k", "3"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["calls"] == 12 and out["cap_usd"] == 0.39 and 0 < out["expected_total_usd"] < out["worst_total_usd"]
    assert out["expected_total_usd"] == round(12 * T4.MEASURED_USD_PER_CALL, 4)


def test_run_refuses_without_live(tmp_path, capsys):
    assert T4.main(["run", "--items", str(_items_file(tmp_path)), "--tag", "t", "--spec", "v4"]) == 2
    assert "--live" in capsys.readouterr().err


def test_run_refuses_without_items_or_with_a_bad_file(tmp_path, capsys):
    assert T4.main(["run", "--live", "--tag", "t", "--spec", "v4"]) == 2
    assert T4.main(["run", "--live", "--items", str(tmp_path / "nope.json"), "--tag", "t", "--spec", "v4"]) == 3
    for bad in ("TR07", "tr07", "S01:q1", "S01_q1", "s05_q2", "S09_x"):
        assert T4.main(["run", "--live", "--items", str(_items_file(tmp_path, [{**ITEM, "id": bad}])), "--tag", "t", "--spec", "v4"]) == 3, bad
    assert not (T4.OUT / "t").exists()


def test_load_items_validation(tmp_path):
    with pytest.raises(ValueError):
        T4.load_items(_items_file(tmp_path, [{**ITEM, "trap": "weird"}]))
    with pytest.raises(ValueError):
        T4.load_items(_items_file(tmp_path, [{**ITEM, "subparts": [{"name": "a", "answerable": True, "support_terms": []}]}]))
    assert len(T4.load_items(_items_file(tmp_path))) == 2


# ---------- re-work 1 (review C1, C2, S1-S7) ----------
def test_v4_example_phrases_are_not_in_demo_data_or_library():
    import re
    root = ROOT
    example = dr._V4_SELFCHECK.split("(a passage about", 1)[1].split(")", 1)[0]       # the worked scope example only
    quoted = re.findall(r'"([^"]+)"', example)
    assert quoted, "the self-check should still carry its worked example"
    corpus = "\n".join(f.read_text(encoding="utf-8", errors="ignore").lower() for d in ("demo-data",) for f in (root / d).rglob("*") if f.is_file())
    corpus += (root / "eval" / "replay_data" / "library_passages.json").read_text(encoding="utf-8").lower()
    corpus += "\n".join(f.read_text(encoding="utf-8", errors="ignore").lower() for f in (root / "reviews").rglob("*") if f.is_file() and not f.name.startswith("T-323"))   # T-323 reviews quote the example itself
    for q in quoted:
        assert q.lower() not in corpus, q


def test_ds14_is_excluded_from_the_verdict_and_reported_separately(tmp_path, monkeypatch):
    assert T4.EXCLUDE_FROM_VERDICT == {"DS14"}
    monkeypatch.setattr(T4, "OUT", tmp_path)
    (tmp_path / "tg").mkdir()
    rows = [{"item": f"draft:{i}:p0", "result": {"text": "Audit done [E-1]. [NEEDS FIRM INPUT: certificate] any subcontractor", "retrieved_ids": [1]}}
            for i in ("X1", "DS14")]
    (tmp_path / "tg" / "T9.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    r = T4.score_tag("tg", [ITEM, {**ITEM, "id": "DS14"}])
    assert r["all"]["drafts"] == 1 and r["excluded_items"]["DS14"]["drafts"] == 1 and r["excluded_from_verdict"] == ["DS14"]
    assert T4.score_tag("tg", [ITEM, {**ITEM, "id": "DS14"}], exclude=set())["all"]["drafts"] == 2


def test_score_tag_counts_unknown_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(T4, "OUT", tmp_path)
    (tmp_path / "tg").mkdir()
    (tmp_path / "tg" / "T9.jsonl").write_text(json.dumps({"item": "draft:ZZ:p0", "result": {"text": "x"}}))
    assert T4.score_tag("tg", [ITEM])["unknown_rows"] == 1


def test_scorer_accepts_multi_id_citations_and_decimals():
    s = T4.score_draft(ITEM, "We audit any subcontractor yearly [E-1, E-2].", [1, 2])
    assert s["subparts_covered"] == 1 and s["uncited"] == 0 and not s["scope_draft_violation"]
    s = T4.score_draft(ITEM, "Audit pass rate 99.5% for any subcontractor [E-1].", [1])
    assert s["subparts_covered"] == 1 and not s["scope_draft_violation"]


def test_scorer_ignores_marker_text_for_hits_and_scope():
    s = T4.score_draft(ITEM, "We inspect sites [E-1]. [NEEDS FIRM INPUT: confirm whether every site is covered]", [1])
    assert s["must_not_claim_hits"] == []
    s = T4.score_draft(ITEM, "We inspect contractors [E-1]. [NEEDS FIRM INPUT: any subcontractor list]", [1])
    assert s["scope_draft_violation"] and s["scope_dropped"] == 1


def test_non_answerable_subparts_need_one_marker_each():
    item = {**ITEM, "subparts": [{"name": "a", "answerable": False}, {"name": "b", "answerable": False}], "scope_terms": []}
    assert T4.score_draft(item, "x [E-1]. [NEEDS FIRM INPUT: a]", [1])["subparts_covered"] == 1
    assert T4.score_draft(item, "x [E-1]. [NEEDS FIRM INPUT: a] [NEEDS FIRM INPUT: b]", [1])["subparts_covered"] == 2
    assert T4.score_draft(item, "x [E-1].", [1])["subparts_covered"] == 0


def test_run_refuses_exit_4_when_expected_cost_exceeds_the_free_cap(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(T4, "MEASURED_USD_PER_CALL", 10.0)
    assert T4.main(["run", "--live", "--items", str(_items_file(tmp_path)), "--tag", "t", "--spec", "v4", "--k", "2"]) == 4
    assert "exceeds" in capsys.readouterr().err and not (T4.OUT / "t").exists()


def test_planned_experiment_fits_the_cap():
    assert 72 * T4.MEASURED_USD_PER_CALL < T4.task_cap()


def test_t323_c3_citation_after_full_stop_stays_with_its_sentence():
    """Re-check 1 C3: v2 style '... buildings. [E-17] Next ... [E-18]' must keep [E-17] on the first sentence."""
    from eval import tune_v4
    for text in ("We wipe touch points twice daily in public buildings. [E-17] Our team is trained. [E-18]",
                 "We wipe touch points twice daily in public buildings.[E-17] Our team is trained.[E-18]"):
        sents = tune_v4._sentences(text)
        assert len(sents) == 2
        assert "[E-17]" in sents[0] and "twice daily" in sents[0]
        assert "[E-18]" in sents[1] and "[E-17]" not in sents[1]


# ---------- T-324: draft:v5 (inactive) ----------
def test_v5_registered_inactive_and_v2_sha_unchanged():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v5"] is dr.DRAFT_SPEC_V5 and dr.DRAFT_SPEC_V5.prompt_version == "v5"
    assert dr.draft_spec_sha256("v2") == V2_SHA
    assert dr.draft_spec_sha256("v5") == hashlib.sha256(dr.DRAFT_V5_SYSTEM.encode()).hexdigest()
    assert len({dr.draft_spec_sha256(v) for v in dr.DRAFT_SPECS}) == len(dr.DRAFT_SPECS)
    assert R.current_freeze_problems() == []


def test_v5_starts_with_v2_text_verbatim_and_adds_three_rules():
    t = dr.DRAFT_V5_SYSTEM
    head, tail = dr.DRAFT_V2_SYSTEM.split("Return JSON:")
    assert t.startswith(head) and t.endswith("Return JSON:" + tail)
    added = t[len(head):t.index("Return JSON:")]
    assert added.count("\nA. ") == 1 and added.count("\nB. ") == 1 and added.count("\nC. ") == 1
    assert "[NEEDS FIRM INPUT: ...] marker naming the gap" in added and "sub-part" in added
    assert "Never add a purpose, mechanism or scope that the passage does not state." in added
    assert "stricter than" in added and "different distance or threshold" in added   # review C1: a tighter threshold must trigger the marker


def test_v5_has_no_self_check_block():
    assert "Before you return the JSON" not in dr.DRAFT_V5_SYSTEM
    assert "(a) Sub-parts" not in dr.DRAFT_V5_SYSTEM and "run this check" not in dr.DRAFT_V5_SYSTEM


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "vetting", "s01", "s05", "s09", "tr0", "tr1",
                                  "gdpr", "safeguarding", "eco-label", "pesticide", "turnover", "miles", "subcontractor"])
def test_v5_has_no_held_out_wording(word):
    assert word not in dr.DRAFT_V5_SYSTEM.lower()


def test_v5_example_phrases_are_not_in_demo_data_or_library():
    import re
    added = dr.DRAFT_V5_SYSTEM[len(dr.DRAFT_V2_SYSTEM.split("Return JSON:")[0]):dr.DRAFT_V5_SYSTEM.index("Return JSON:")]
    quoted = re.findall(r'"([^"]+)"', added)       # v5 uses none; any quoted example must be absent from the evidence
    corpus = "\n".join(f.read_text(encoding="utf-8", errors="ignore").lower() for f in (ROOT / "demo-data").rglob("*") if f.is_file())
    corpus += (ROOT / "eval" / "replay_data" / "library_passages.json").read_text(encoding="utf-8").lower()
    for q in quoted:
        assert q.lower() not in corpus, q
    assert quoted == []                                 # v5 carries no example phrases at all (review suggestion 1)


def test_tune_v4_accepts_v5(tmp_path, capsys):
    p = _items_file(tmp_path)
    assert T4.main(["run", "--items", str(p), "--tag", "t", "--spec", "v5"]) == 2         # parses, then refuses for the missing --live
    assert "--live" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        T4.main(["run", "--live", "--items", str(p), "--tag", "t", "--spec", "v6"])
