"""T-238: draft:v3.5 (inactive), phase T7 / group tuning_v35, results t238, v2 repeat via --phase-config. No model call."""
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
    "v3.4": "9fdfea761daf43cacaadbfdf6bcc8e7d44b9be4517a5daf3d6817af57bb2fbc6",
}
V35_SHA = "dfc232c7d80dd07e66c32568e0162895b65f022e3167d2c57732d271286c05c5"


@pytest.fixture(autouse=True)
def _restore_tune_v2_settings():
    saved = (T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline)
    yield
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline = saved


def test_v35_registered_inactive_and_every_sha_pinned():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v3.5"] is dr.DRAFT_SPEC_V35 and dr.DRAFT_SPEC_V35.prompt_version == "v3.5"
    assert dr.draft_spec_sha256("v3.5") == V35_SHA == hashlib.sha256(dr.DRAFT_V35_SYSTEM.encode()).hexdigest()
    for v, sha in _PINNED.items():
        assert dr.draft_spec_sha256(v) == sha, v
    assert len({dr.draft_spec_sha256(v) for v in dr.DRAFT_SPECS}) == len(dr.DRAFT_SPECS)
    assert R.current_freeze_problems() == []


def _rules(t):
    i4, i5, i6, i7 = (t.index(f"\n\n{n}. ") for n in (4, 5, 6, 7))
    assert i4 < i5 < i6 < i7
    return t[i4:i5], t[i5:i6], t[i6:i7]


def test_v35_changes_only_rule_5():
    a4, a5, a6 = _rules(dr.DRAFT_V34_SYSTEM)
    b4, b5, b6 = _rules(dr.DRAFT_V35_SYSTEM)
    assert (a4, a6) == (b4, b6) and a5 != b5
    assert dr.DRAFT_V35_SYSTEM.startswith(dr.DRAFT_V34_SYSTEM.split("\n\n5. ")[0])
    assert dr.DRAFT_V35_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    assert "first duty is to write a [NEEDS FIRM INPUT" in b5 and "the negative never replaces the marker" in b5
    assert "never restate any part of it in another marker or in a combined marker" in b5
    assert "a named service gets one marker in total" in b5
    assert "never asks the firm to confirm the negative" in b5 and "what the firm can offer instead" in b5
    assert "no marker for a topic the question does not name" in b5.lower()
    for old in ("exactly ONE", "never two", "do not add a marker"):
        assert old not in dr.DRAFT_V35_SYSTEM


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "1:6", "s01", "s05", "s09", "tr0", "tr1",
                                  "tr2", "vetting", "ratio of", "catering", "allergen", "dt0", "dt1", "dp0", "limit of cover",
                                  "fidelity", "retention", "pesticide", "complaint", "manager", "6 of 7", "training", "extended",
                                  "vending", "vehicle", "disability", "accreditation", "cash-in-transit", "close protection",
                                  "alarm", "minutes", "response", "cleaning", "shift", "contract", "restaurant"])
def test_v35_has_no_held_out_dev_or_probe_wording(word):
    assert word not in dr.DRAFT_V35_SYSTEM.lower()


def test_v35_cache_key_differs_from_v34():
    payload = {"question": "q", "word_limit": "no limit stated", "marks": "not stated", "passages": "[E-1] x"}
    assert llm.canonical_key(dr.DRAFT_SPECS["v3.5"], payload) != llm.canonical_key(dr.DRAFT_SPECS["v3.4"], payload)


def test_spec_v35_uses_t7_group_tuning_v35_t238_dir_and_probes():
    T3.configure("v3.5")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.OUT.name) == ("T7", 0.40, 0.40, "t238")
    assert L.load_budget_config().group_of("T7") == "tuning_v35" and "T7" not in R.LIVE_PHASES and "T7" not in R.PHASES
    assert T2.PROBE_FILE == T3.HERE / "tune_probes.json"


def test_old_spec_v2_keeps_the_t233_settings_and_phase_config_switches_it():
    T3.configure("v2")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.OUT.name) == ("T4", 0.45, "t233")
    seen = {}
    orig_cfg, orig_run = T3.configure, T2.cmd_run
    T3.configure = lambda spec="v3": seen.setdefault("cfg", spec)
    T2.cmd_run = lambda a: seen.update(spec=a.spec, pc=a.phase_config) or 0
    try:
        assert T3.main(["run", "--tag", "x", "--spec", "v2"]) == 0 and seen["cfg"] == "v2" and seen["pc"] is None
        seen.clear()
        assert T3.main(["run", "--tag", "x", "--spec", "v2", "--phase-config", "v3.5"]) == 0
        assert seen["cfg"] == "v3.5" and seen["spec"] == "v2"
    finally:
        T3.configure, T2.cmd_run = orig_cfg, orig_run
    T3.configure("v2")
    T3.configure("v3.5")
    assert (T2.PHASE, T2.OUT.name) == ("T7", "t238")


def test_a_t7_call_is_refused_at_the_tuning_v35_cap(tmp_path):
    import dataclasses
    led = L.Ledger(tmp_path / "ledger.jsonl", dataclasses.replace(L.load_budget_config(), closed_groups=frozenset()), dry_run=False)
    led.append({"kind": "settle", "hold_id": "h1", "phase": "T7", "task": "draft", "label": "x", "model": led.cfg.model,
                "input_tokens": 0, "output_tokens": 185_000, "usd": 0.0, "failed": False})   # 185k x $2/M = $0.37 of the $0.38 group cap
    with pytest.raises(L.BudgetExceeded, match="tuning_v35 sub-cap"):
        led.reserve("T7", "draft", "x", 0.03)
    assert led.reserve("T7", "draft", "x", 0.005)


def test_t7_task_cap_counts_all_t7_spend_from_one_shared_baseline(tmp_path, monkeypatch):
    T3.configure("v3.5")
    monkeypatch.setattr(T2, "OUT", tmp_path)               # never touch the real start.json
    import dataclasses
    led = T2.TaskCapLedger(tmp_path / "ledger.jsonl", dataclasses.replace(L.load_budget_config(), closed_groups=frozenset()), dry_run=False)
    led.append({"kind": "settle", "hold_id": "h0", "phase": "T6", "task": "draft", "label": "x", "model": led.cfg.model,
                "input_tokens": 0, "output_tokens": 50_000, "usd": 0.0, "failed": False})   # earlier spend, not T7
    base = T2._baseline(led)
    assert base == round(led.spent(), 6) and (tmp_path / "start.json").is_file()
    for n in range(3):                                     # three runs, each ~$0.12 of T7, the same baseline every time
        led.append({"kind": "settle", "hold_id": f"h{n+1}", "phase": "T7", "task": "draft", "label": "x", "model": led.cfg.model,
                    "input_tokens": 0, "output_tokens": 60_000, "usd": 0.0, "failed": False})
        assert T2._baseline(led) == base                   # a later run reuses it, so earlier T7 spend stays counted
    T2.TaskCapLedger.baseline = base
    with pytest.raises(L.BudgetExceeded, match="task cap"):
        led.reserve("T7", "draft", "x", 0.05)              # 0.36 used + 0.05 > 0.40


def test_report_reads_t238_for_v35(monkeypatch):
    seen = []
    monkeypatch.setattr(T2, "_rows", lambda t: [])
    monkeypatch.setattr(T2, "metrics", lambda t: {"errors": 0, **{k: {} for k in ("demo", "dev", "all")}})
    monkeypatch.setattr(T3, "median_words", lambda t: {})
    monkeypatch.setattr(Path, "write_text", lambda self, *a, **k: seen.append(self.parent.name) or 0)
    monkeypatch.setattr(Path, "mkdir", lambda self, *a, **k: None)
    assert T3.main(["report", "--spec", "v3.5", "tag"]) == 0 and seen[-1] == "t238"
