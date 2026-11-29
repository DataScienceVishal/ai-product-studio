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
    assert L.APPROVED_GROUPS["scored_l3"] == 1.50 and L.APPROVED_GROUPS["recording_l3"] == 1.45 and L.APPROVED_GROUPS["tuning_v3"] == 0.45
    assert cfg.group_caps["scored_l3"] == 1.50 and cfg.group_caps["recording_l3"] == 1.45 and cfg.group_caps["tuning_v3"] == 0.45
    assert cfg.group_of("T4") == "tuning_v3" and round(sum(cfg.group_caps.values()), 9) == 6.0
    assert json.loads(L.DEFAULT_CONFIG.read_text())["groups"]["tuning_v3"]["phases"] == ["T4"]


def test_budget_json_must_match_the_pinned_groups(tmp_path):
    c = json.loads(L.DEFAULT_CONFIG.read_text())
    c["groups"]["tuning_v3"]["cap_usd"] = 0.50
    c["groups"]["scored_l3"]["cap_usd"] = 1.95
    p = tmp_path / "b.json"
    p.write_text(json.dumps(c))
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(p)


def test_tune_v3_is_pointed_at_its_own_phase_cap_and_directory():
    T3.configure()
    from eval import tune_v2 as T2
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.OUT.name) == ("T4", 0.45, "t233") and T2.TaskCapLedger.task_cap == 0.45
    assert "T4" not in R.LIVE_PHASES                               # the harness never runs T4 by itself
    try:
        T3.configure()
        led = T2.TaskCapLedger(Path("/nonexistent/ledger.jsonl"), L.load_budget_config(), dry_run=True)
        led.baseline = 0.0
        with pytest.raises(L.BudgetExceeded, match="task cap"):
            led.reserve("T4", "x", "t", 0.50)
    finally:
        T2.OUT, T2.PHASE, T2.TASK_CAP_USD = T2.HERE / "results" / "t229", "T3", 0.45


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
