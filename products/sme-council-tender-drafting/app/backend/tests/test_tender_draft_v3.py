"""T-233 slice 1: draft:v3 is defined and tuned but INACTIVE; the freeze gate and v1/v2 are untouched."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from app.tender import draft as dr  # noqa: E402
from app.tender import llm  # noqa: E402
from eval import ledger as L  # noqa: E402
from eval import run as R  # noqa: E402
from eval import tune_v3 as T3  # noqa: E402

@pytest.fixture(autouse=True)
def _restore_tune_v2_settings():
    """T-236 (T-234 review nit): configure() mutates tune_v2 globals; put back whatever was there, not a hard-coded copy."""
    from eval import tune_v2 as T2
    saved = (T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline)
    yield
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline = saved


_PINNED_V3_SHA = "201f14d387e2b42262d7cb7f8735ac99a1bafd4f30895c7c8d00b5af0c9851cc"
_PINNED_V2_SHA = "c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b"


def test_v3_is_inactive_and_v2_is_unchanged():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2 and dr.DRAFT_SPEC.prompt_version == "v2"
    assert dr.draft_spec_sha256("v2") == _PINNED_V2_SHA
    assert dr.DRAFT_SPECS["v3"] is dr.DRAFT_SPEC_V3 and dr.DRAFT_SPEC_V3.prompt_version == "v3"


def test_v3_sha_is_pinned():
    assert dr.draft_spec_sha256("v3") == hashlib.sha256(dr.DRAFT_V3_SYSTEM.encode()).hexdigest() == _PINNED_V3_SHA


def test_v3_keeps_schema_effort_cap_and_v2_rules():
    v2, v3 = dr.DRAFT_SPEC_V2, dr.DRAFT_SPEC_V3
    assert (v3.output_model, v3.max_output_tokens, v3.effort) == (v2.output_model, v2.max_output_tokens, v2.effort)
    head = dr.DRAFT_V2_SYSTEM.split("4. Stay within the word limit")[0]
    assert dr.DRAFT_V3_SYSTEM.startswith(head)                    # rules 1-3 of v2 are byte-identical
    assert dr.DRAFT_V3_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    assert "one id per bracket" in dr.DRAFT_V3_SYSTEM


@pytest.mark.parametrize("fragment", [
    "Never add a purpose, reason, mechanism, frequency, role or absolute",          # (a)
    "smaller, partial or different figure, scope or period",                        # (b)
    "AND add a marker on its own line naming exactly what is missing",
    "list to yourself every sub-part the question asks",                            # (c)
    "For any sub-part the passages do not cover", "Never calculate a figure"])
def test_v3_has_the_three_new_rules(fragment):
    assert fragment in dr.DRAFT_V3_SYSTEM.replace("\n   ", " ")


@pytest.mark.parametrize("word", ["washroom", "RIDDOR", "CCTV", "TUPE", "carbon", "BS 7858", "1:6", "1:7", "S01", "S05", "S09",
                                  "TR0", "TR1", "TR2", "TR3", "vetting", "ratio of"])
def test_v3_has_no_held_out_or_sheet_wording(word):
    assert word.lower() not in dr.DRAFT_V3_SYSTEM.lower()


def test_v3_cache_key_differs_from_v2():
    payload = {"question": "q", "word_limit": "no limit stated", "marks": "not stated", "passages": "[E-1] x"}
    assert llm.canonical_key(dr.DRAFT_SPECS["v2"], payload) != llm.canonical_key(dr.DRAFT_SPECS["v3"], payload)


def test_budget_groups_after_the_t233_resplit():
    cfg = L.load_budget_config()
    assert L.APPROVED_GROUPS["scored_l3"] == 0.70 and L.APPROVED_GROUPS["tuning_v35"] == 0.40 and L.APPROVED_GROUPS["tuning_v34"] == 0.15 and L.APPROVED_GROUPS["recording_l3"] == 1.15 and L.APPROVED_GROUPS["tuning_v3"] == 0.45
    assert cfg.group_caps["scored_l3"] == 0.70 and cfg.group_caps["tuning_v35"] == 0.40 and cfg.group_caps["tuning_v34"] == 0.15 and cfg.group_caps["recording_l3"] == 1.15 and cfg.group_caps["tuning_v3"] == 0.45 and cfg.group_caps["tuning_v32"] == 0.25
    assert cfg.group_of("T4") == "tuning_v3" and round(sum(cfg.group_caps.values()), 9) == 6.0
    assert json.loads(L.DEFAULT_CONFIG.read_text())["groups"]["tuning_v3"]["phases"] == ["T4"]


def test_budget_json_must_match_the_pinned_groups(tmp_path):
    c = json.loads(L.DEFAULT_CONFIG.read_text())
    c["groups"]["tuning_v3"]["cap_usd"] = 0.50
    c["groups"]["scored_l3"]["cap_usd"] = 1.50
    p = tmp_path / "b.json"
    p.write_text(json.dumps(c))
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(p)


def test_tune_v3_is_pointed_at_its_own_phase_cap_and_directory():
    T3.configure()
    from eval import tune_v2 as T2
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.OUT.name) == ("T4", 0.45, "t233") and T2.TaskCapLedger.task_cap == 0.45
    assert "T4" not in R.LIVE_PHASES                               # the harness never runs T4 by itself
    T3.configure()
    led = T2.TaskCapLedger(Path("/nonexistent/ledger.jsonl"), L.load_budget_config(), dry_run=True)
    led.baseline = 0.0
    with pytest.raises(L.BudgetExceeded, match="task cap"):
        led.reserve("T4", "x", "t", 0.50)


def test_tune_v3_items_are_only_demo_and_dev_traps():
    import inspect
    from eval import tune_v2 as T2
    src = inspect.getsource(T2.plan)
    assert T2.DEV_TRAP_FILE == "dev_trap_set.json" and "DEV_TRAP_FILE" in src
    assert "heldout" not in src and "trap_keys" not in src


# ---- T-233 slice 2: draft:v3.1 (inactive) ----
_PINNED_V31_SHA = "294d87b87969a02fbec8184f8ac9be1318071c81d2b66c88c00394ca775f50cf"


def test_v31_is_registered_inactive_and_v2_v3_unchanged():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v3.1"] is dr.DRAFT_SPEC_V31 and dr.DRAFT_SPEC_V31.prompt_version == "v3.1"
    assert dr.draft_spec_sha256("v2") == _PINNED_V2_SHA and dr.draft_spec_sha256("v3") == _PINNED_V3_SHA
    assert R.current_freeze_problems() == []


def test_v31_sha_is_pinned_and_differs():
    assert dr.draft_spec_sha256("v3.1") == hashlib.sha256(dr.DRAFT_V31_SYSTEM.encode()).hexdigest() == _PINNED_V31_SHA
    assert len({dr.draft_spec_sha256(v) for v in ("v2", "v3", "v3.1")}) == 3


def test_v31_keeps_rules_1_to_3_and_rule_4_of_v3():
    v3r4 = dr.DRAFT_V3_SYSTEM.split("4. Say only")[1].split("5. When")[0]
    assert v3r4 in dr.DRAFT_V31_SYSTEM
    head = dr.DRAFT_V2_SYSTEM.split("4. Stay within the word limit")[0]
    assert dr.DRAFT_V31_SYSTEM.startswith(head)
    assert dr.DRAFT_V31_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    assert (dr.DRAFT_SPEC_V31.output_model, dr.DRAFT_SPEC_V31.effort) == (dr.DRAFT_SPEC_V2.output_model, dr.DRAFT_SPEC_V2.effort)


@pytest.mark.parametrize("fragment", [
    "only the things the question itself names",                                   # rule 6 (a)
    "is one sub-part, not a list of topics",
    "never more than one marker per named sub-part",
    "that cited negative is the answer: do not add a marker for that service",
    "does not hold or does not do something still needs a marker for the specific item",   # rule 5 (b)
    "Never calculate a figure"])
def test_v31_has_the_two_edits(fragment):
    assert fragment in dr.DRAFT_V31_SYSTEM.replace("\n   ", " ")


@pytest.mark.parametrize("word", ["washroom", "RIDDOR", "CCTV", "TUPE", "carbon", "BS 7858", "1:6", "1:7", "S01", "S05", "S09",
                                  "TR0", "TR1", "TR2", "TR3", "vetting", "ratio of", "catering", "allergen", "DT0", "DT1",
                                  "limit of cover", "fidelity", "retention"])
def test_v31_has_no_held_out_or_dev_trap_wording(word):
    assert word.lower() not in dr.DRAFT_V31_SYSTEM.lower()


def test_tune_v3_accepts_spec_v31_and_no_dead_soft_stop():
    import inspect
    assert not hasattr(T3, "SOFT_STOP_USD")
    assert "v3.1" in inspect.getsource(T3.main)


# ---- T-234: draft:v3.2 (inactive) ----
_PINNED_V32_SHA = "9ccb640abaf30f6fb64b8766d7b48f6d2685cd6501a0edb441c7e2b50c23cfa7"


def _flat(s: str) -> str:
    return " ".join(s.split())


def test_v32_is_registered_inactive_and_earlier_shas_unchanged():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v3.2"] is dr.DRAFT_SPEC_V32 and dr.DRAFT_SPEC_V32.prompt_version == "v3.2"
    assert dr.draft_spec_sha256("v2") == _PINNED_V2_SHA and dr.draft_spec_sha256("v3") == _PINNED_V3_SHA
    assert dr.draft_spec_sha256("v3.1") == _PINNED_V31_SHA
    assert R.current_freeze_problems() == []


def test_v32_sha_is_pinned_and_differs():
    assert dr.draft_spec_sha256("v3.2") == hashlib.sha256(dr.DRAFT_V32_SYSTEM.encode()).hexdigest() == _PINNED_V32_SHA
    assert len({dr.draft_spec_sha256(v) for v in ("v2", "v3", "v3.1", "v3.2")}) == 4


def test_v32_no_rule_tells_the_model_to_skip_a_marker_after_a_cited_negative():
    t = _flat(dr.DRAFT_V32_SYSTEM).lower()
    for bad in ("do not add a marker", "no marker", "needs no marker", "without a marker", "cited negative is the answer",
                "omit the marker", "skip the marker", "do not add a marker for that service"):
        assert bad not in t, bad
    assert "still needs a marker for the specific item" in t                      # rule 5 (v3.1) keeps the marker after a negative
    assert "never more than one marker per named sub-part" in t                    # the kept part of rule 6
    assert "only the things the question itself names" in t


def test_v32_rule_2_partial_figure_text_is_present():
    t = _flat(dr.DRAFT_V32_SYSTEM)
    assert ("asks for a figure, level, certificate or commitment and the cited passage gives a smaller, partial, older or different one, "
            "write what the passage supports with its citation AND add one [NEEDS FIRM INPUT: ...] marker for the gap. Never present "
            "the passage's figure as meeting the asked one.") in t


def test_v32_rule_3_no_added_purposes_text_is_present():
    t = _flat(dr.DRAFT_V32_SYSTEM)
    assert ("Do not add purposes, benefits, mechanisms, reasons or absolutes (\"always\", \"all\", \"ensures\") that the cited "
            "passage does not state.") in t


def test_v32_keeps_v31_structure_and_has_no_held_out_wording():
    assert dr.DRAFT_V32_SYSTEM.startswith(dr.DRAFT_V2_SYSTEM.split("4. Stay within the word limit")[0])
    assert dr.DRAFT_V32_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    assert (dr.DRAFT_SPEC_V32.output_model, dr.DRAFT_SPEC_V32.effort) == (dr.DRAFT_SPEC_V2.output_model, dr.DRAFT_SPEC_V2.effort)
    for word in ("washroom", "RIDDOR", "CCTV", "TUPE", "carbon", "BS 7858", "1:6", "S01", "S05", "S09", "TR0", "TR1", "TR2", "vetting",
                 "ratio of", "catering", "allergen", "DT0", "DT1", "limit of cover", "fidelity", "retention"):
        assert word.lower() not in dr.DRAFT_V32_SYSTEM.lower(), word


def test_tune_v3_spec_v32_uses_phase_t5_group_tuning_v32_and_its_own_directory():
    from eval import tune_v2 as T2
    T3.configure("v3.2")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.OUT.name) == ("T5", 0.25, "t234") and T2.TaskCapLedger.task_cap == 0.25
    assert T2.PROBE_FILE is None
    assert L.load_budget_config().group_of("T5") == "tuning_v32"
    assert "T5" not in R.LIVE_PHASES
    T3.configure("v3.1")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.OUT.name) == ("T4", 0.45, "t233")
