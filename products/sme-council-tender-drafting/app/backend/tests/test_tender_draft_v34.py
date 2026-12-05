"""T-237: draft:v3.4 (inactive), phase T6 / group tuning_v34, results t237. No model call."""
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
from eval import tune_v2 as T2  # noqa: E402
from eval import tune_v3 as T3  # noqa: E402

_PINNED = {
    "v2": "c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b",
    "v3": "201f14d387e2b42262d7cb7f8735ac99a1bafd4f30895c7c8d00b5af0c9851cc",
    "v3.1": "294d87b87969a02fbec8184f8ac9be1318071c81d2b66c88c00394ca775f50cf",
    "v3.2": "9ccb640abaf30f6fb64b8766d7b48f6d2685cd6501a0edb441c7e2b50c23cfa7",
    "v3.3": "ab47b2734de3314cd4fd959d41f0096a996c969af13c6176adce44ffb926ca86",
}


@pytest.fixture(autouse=True)
def _restore_tune_v2_settings():
    saved = (T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline)
    yield
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline = saved


V34_SHA = "9fdfea761daf43cacaadbfdf6bcc8e7d44b9be4517a5daf3d6817af57bb2fbc6"


def test_v34_registered_inactive_and_every_sha_pinned():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v3.4"] is dr.DRAFT_SPEC_V34 and dr.DRAFT_SPEC_V34.prompt_version == "v3.4"
    assert dr.draft_spec_sha256("v3.4") == V34_SHA == hashlib.sha256(dr.DRAFT_V34_SYSTEM.encode()).hexdigest()
    for v, sha in _PINNED.items():
        assert dr.draft_spec_sha256(v) == sha, v
    assert len({dr.draft_spec_sha256(v) for v in dr.DRAFT_SPECS}) == len(dr.DRAFT_SPECS)
    assert R.current_freeze_problems() == []


def _rules(t):
    i4, i5, i6, i7 = (t.index(f"\n\n{n}. ") for n in (4, 5, 6, 7))
    assert i4 < i5 < i6 < i7
    return t[i4:i5], t[i5:i6], t[i6:i7]


def test_v34_keeps_rules_4_and_6_verbatim_and_rewrites_rule_5():
    a4, a5, a6 = _rules(dr.DRAFT_V33_SYSTEM)
    b4, b5, b6 = _rules(dr.DRAFT_V34_SYSTEM)
    assert (a4, a6) == (b4, b6) and a5 != b5
    assert dr.DRAFT_V34_SYSTEM.startswith(dr.DRAFT_V33_SYSTEM.split("\n\n5. ")[0])
    assert dr.DRAFT_V34_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    assert "first duty is to write a [NEEDS FIRM INPUT" in b5
    assert "the negative never replaces the marker" in b5
    assert "no marker for a topic the question does not name" in b5 and "one marker for each named sub-part" in b5
    for old in ("exactly ONE", "never two", "do not add a marker"):
        assert old not in dr.DRAFT_V34_SYSTEM


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "1:6", "s01", "s05", "s09", "tr0", "tr1",
                                  "tr2", "vetting", "ratio of", "catering", "allergen", "dt0", "dt1", "dp0", "limit of cover",
                                  "fidelity", "retention", "pesticide", "complaint", "manager", "6 of 7", "training", "extended"])
def test_v34_has_no_held_out_or_dev_wording(word):
    assert word not in dr.DRAFT_V34_SYSTEM.lower()


def test_v34_cache_key_differs_from_v33():
    payload = {"question": "q", "word_limit": "no limit stated", "marks": "not stated", "passages": "[E-1] x"}
    assert llm.canonical_key(dr.DRAFT_SPECS["v3.4"], payload) != llm.canonical_key(dr.DRAFT_SPECS["v3.3"], payload)


def test_spec_v34_uses_t6_group_tuning_v34_t237_dir_and_probes():
    T3.configure("v3.4")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.OUT.name) == ("T6", 0.15, 0.15, "t237")
    assert L.load_budget_config().group_of("T6") == "tuning_v34" and "T6" not in R.LIVE_PHASES
    assert T2.PROBE_FILE == T3.HERE / "tune_probes.json"


def test_a_t6_call_is_refused_at_the_tuning_v34_cap(tmp_path):
    import dataclasses
    led = L.Ledger(tmp_path / "ledger.jsonl", dataclasses.replace(L.load_budget_config(), closed_groups=frozenset()), dry_run=False)
    led.append({"kind": "settle", "hold_id": "h1", "phase": "T6", "task": "draft", "label": "x", "model": led.cfg.model,
                "input_tokens": 0, "output_tokens": 60_000, "usd": 0.0, "failed": False})   # 60k x $2/M = $0.12 of the $0.13 group cap
    with pytest.raises(L.BudgetExceeded, match="tuning_v34 sub-cap"):
        led.reserve("T6", "draft", "x", 0.02)
    assert led.reserve("T6", "draft", "x", 0.005)


def test_t6_task_cap_counts_only_its_own_spend(tmp_path):
    T3.configure("v3.4")
    import dataclasses
    led = T2.TaskCapLedger(tmp_path / "ledger.jsonl", dataclasses.replace(L.load_budget_config(), closed_groups=frozenset()), dry_run=False)
    led.baseline = 0.0
    led.append({"kind": "settle", "hold_id": "h1", "phase": "T6", "task": "draft", "label": "x", "model": led.cfg.model,
                "input_tokens": 0, "output_tokens": 70_000, "usd": 0.0, "failed": False})
    with pytest.raises(L.BudgetExceeded):
        led.reserve("T6", "draft", "x", 0.02)


def test_report_reads_t237_for_v34(monkeypatch):
    seen = []
    monkeypatch.setattr(T2, "_rows", lambda t: [])
    monkeypatch.setattr(T2, "metrics", lambda t: {"errors": 0, **{k: {} for k in ("demo", "dev", "all")}})
    monkeypatch.setattr(T3, "median_words", lambda t: {})
    monkeypatch.setattr(Path, "write_text", lambda self, *a, **k: seen.append(self.parent.name) or 0)
    monkeypatch.setattr(Path, "mkdir", lambda self, *a, **k: None)
    assert T3.main(["report", "--spec", "v3.4", "tag"]) == 0 and seen[-1] == "t237"
