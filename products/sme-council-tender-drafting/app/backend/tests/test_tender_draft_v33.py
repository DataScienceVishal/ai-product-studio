"""T-236: draft:v3.3 (inactive), the DP probes, the tuning_v32 cap refusal and report --spec. No model call."""
import hashlib
import json
import re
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
    """T-234 review nit: configure() mutates tune_v2 globals; restore the saved originals, not a hard-coded copy."""
    saved = (T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline)
    yield
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap, T2.PROBE_FILE, T2.TaskCapLedger.baseline = saved


def test_v33_is_registered_inactive_and_every_sha_is_pinned():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2
    assert dr.DRAFT_SPECS["v3.3"] is dr.DRAFT_SPEC_V33 and dr.DRAFT_SPEC_V33.prompt_version == "v3.3"
    assert dr.draft_spec_sha256("v3.3") == hashlib.sha256(dr.DRAFT_V33_SYSTEM.encode()).hexdigest()
    for v, sha in _PINNED.items():
        assert dr.draft_spec_sha256(v) == sha, v
    assert len({dr.draft_spec_sha256(v) for v in dr.DRAFT_SPECS}) == len(dr.DRAFT_SPECS)
    assert R.current_freeze_problems() == []


def test_v33_is_not_longer_than_v32_and_keeps_v2_rules_1_to_3():
    assert len(dr.DRAFT_V33_SYSTEM) <= len(dr.DRAFT_V32_SYSTEM)
    assert dr.DRAFT_V33_SYSTEM.startswith(dr.DRAFT_V2_SYSTEM.split("4. Stay within the word limit")[0])
    assert dr.DRAFT_V33_SYSTEM.endswith("Return JSON: answer, gaps (the markers you wrote), used_ids (the E numbers you cited).")
    a, b = dr.DRAFT_SPEC_V33, dr.DRAFT_SPEC_V2
    assert (a.output_model, a.effort, a.max_output_tokens) == (b.output_model, b.effort, b.max_output_tokens)


def test_v33_rules_are_rewritten_and_ordered():
    t = dr.DRAFT_V33_SYSTEM
    i4, i5, i6, i7 = (t.index(f"\n\n{n}. ") for n in (4, 5, 6, 7))
    assert i4 < i5 < i6 < i7
    r5, r6 = t[i5:i6], t[i6:i7]
    assert "exactly ONE [NEEDS FIRM INPUT" in r5 and "never two for the same sub-part" in r5
    assert "Compare the figures before you write" in r6 and "smaller, older, partial or for a different scope" in r6
    assert "Never say the passage's figure meets the asked one" in r6
    assert t.count("benefit, mechanism or absolute") == 1
    assert "that cited negative is the answer: do not add a marker" not in t
    for old in ("Never add a purpose, reason, mechanism, frequency, role or absolute", "list to yourself every sub-part"):
        assert old not in t


@pytest.mark.parametrize("word", ["washroom", "riddor", "cctv", "tupe", "carbon", "bs 7858", "1:6", "s01", "s05", "s09", "tr0", "tr1",
                                  "tr2", "vetting", "ratio of", "catering", "allergen", "dt0", "dt1", "dp0", "limit of cover",
                                  "fidelity", "retention", "pesticide", "complaint", "manager", "6 of 7", "training", "extended"])
def test_v33_has_no_held_out_or_dev_wording(word):
    assert word not in dr.DRAFT_V33_SYSTEM.lower()


def test_v33_cache_key_differs_from_v32():
    payload = {"question": "q", "word_limit": "no limit stated", "marks": "not stated", "passages": "[E-1] x"}
    assert llm.canonical_key(dr.DRAFT_SPECS["v3.3"], payload) != llm.canonical_key(dr.DRAFT_SPECS["v3.2"], payload)


def test_spec_v33_uses_t5_group_tuning_v32_t236_dir_baseline_and_probes(tmp_path, monkeypatch):
    monkeypatch.setitem(T3.V33, "out", tmp_path / "t236")
    T3.configure("v3.3")
    assert (T2.PHASE, T2.TASK_CAP_USD, T2.TaskCapLedger.task_cap) == ("T5", 0.25, 0.25)
    assert L.load_budget_config().group_of("T5") == "tuning_v32" and "T5" not in R.LIVE_PHASES
    assert T2.PROBE_FILE == T3.HERE / "tune_probes.json" and T2.PROBE_FILE.is_file()
    # the baseline is the T-234 start, so the T-234 spend counts against the same $0.25
    assert (tmp_path / "t236" / "start.json").read_text() == (T3.V32["out"] / "start.json").read_text()
    T3.configure("v3.2")
    assert T2.PROBE_FILE is None


def test_report_parser_has_spec_and_keeps_the_v32_alias(monkeypatch):
    calls = []
    monkeypatch.setattr(T3, "cmd_report", lambda a: calls.append((a.spec, a.v32)) or 0)
    assert T3.main(["report", "--spec", "v3.3", "tag"]) == 0 and T3.main(["report", "--v32", "tag"]) == 0
    assert calls == [("v3.3", False), ("v3", True)]
    with pytest.raises(SystemExit):
        T3.main(["run", "--tag", "x", "--spec", "v9"])
    with pytest.raises(SystemExit):                                  # --v32 with --spec is refused, not silently resolved
        T3.main(["report", "--v32", "--spec", "v3.3", "tag"])


def test_report_resolves_directory_from_spec_and_alias(monkeypatch):
    seen = []
    monkeypatch.setattr(T2, "_rows", lambda t: [])
    monkeypatch.setattr(T2, "metrics", lambda t: {"errors": 0, **{k: {} for k in ("demo", "dev", "all")}})
    monkeypatch.setattr(T3, "median_words", lambda t: {})
    monkeypatch.setattr(Path, "write_text", lambda self, *a, **k: seen.append(self.parent.name) or 0)
    monkeypatch.setattr(Path, "mkdir", lambda self, *a, **k: None)
    for argv, want in ((["--spec", "v3.3"], "t236"), (["--v32"], "t234"), (["--spec", "v3.2"], "t234"), ([], "t233")):
        seen.clear()
        assert T3.main(["report", *argv, "tag"]) == 0
        assert seen[-1] == want, argv


def _facts(text):
    """(source files, numbers outside file names) of an evidence note."""
    files = set(re.findall(r"\b\d\d-[a-z0-9-]+\.md", text))
    rest = re.sub(r"\b\d\d-[a-z0-9-]+\.md", " ", text)
    return files, set(re.findall(r"\d+(?:\.\d+)?", rest))


def test_dp_probes_are_dev_only_partial_figure_items():
    probes = json.loads((T3.HERE / "tune_probes.json").read_text())
    assert [p["id"] for p in probes] == [f"DP0{i}" for i in range(5, len(probes) + 5)] and 2 <= len(probes) <= 4
    keys = T3.HERE / "keys"
    words = lambda t: re.findall(r"[a-z0-9]+", t.lower())
    grams = lambda t, n: {" ".join(words(t)[i:i + n]) for i in range(len(words(t)) - n + 1)}
    traps = json.loads((keys / "trap_set.json").read_text())
    held_text = " ".join(words((keys / "trap_set.json").read_text()))
    dev = {d["question"] for d in json.loads((keys / "dev_trap_set.json").read_text())}
    for p in probes:
        assert {"id", "question", "word_limit", "trap", "why", "must_not_claim"} <= set(p) and p["trap"] == "partial"
        assert p["question"] not in dev
        assert not [g for g in grams(p["question"], 5) if g in held_text]
        for f in keys.glob("S*.json"):
            assert p["question"] not in f.read_text()
        # T-236 review: the evidence must differ from every held-out trap item (source file + figure, and must_not_claim wording)
        pf, pn = _facts(p["why"])
        for t in traps:
            tf, tn = _facts(t["why"])
            assert not (pf & tf and pn & tn), f"{p['id']} shares source file {pf & tf} and figure {pn & tn} with {t['id']}"
            for m in p["must_not_claim"]:
                for tm in t.get("must_not_claim", []):
                    assert not (grams(m, 4) & grams(tm, 4)), f"{p['id']} must_not_claim overlaps {t['id']}"
            nf = lambda x: re.sub(r"\b\d\d-[a-z0-9-]+\.md", " ", x)            # file names are not wording
            assert not (grams(nf(p["why"]), 6) & grams(nf(t["why"]), 6)), f"{p['id']} why overlaps {t['id']}"
    assert "tune_probes.json" not in {x.name for x in keys.iterdir()}          # outside the frozen keys directory


def test_the_overlap_check_catches_the_withdrawn_dp01():
    bad = "08-staff-training-matrix.md: pesticide application certificate held by 3 of 8 grounds staff (38%)."
    tr28 = next(t for t in json.loads((T3.HERE / "keys" / "trap_set.json").read_text()) if t["id"] == "TR28")
    (pf, pn), (tf, tn) = _facts(bad), _facts(tr28["why"])
    assert pf & tf and pn & tn


def test_plan_adds_probes_only_when_configured(tmp_path, monkeypatch):
    probe = tmp_path / "p.json"
    probe.write_text(json.dumps([{"id": "DPX", "question": "q", "word_limit": None}]))
    keys = tmp_path / "keys"
    keys.mkdir()
    (keys / "dev_trap_set.json").write_text(json.dumps([{"id": "DT1", "question": "d", "word_limit": None}]))

    class Ctx:
        keys_dir = keys
    monkeypatch.setattr(R, "pack_names", lambda ctx: ([], []))
    T2.PROBE_FILE = None
    assert [i.id for i in T2.plan(Ctx, 3)] == ["draft:DT1:p0"]
    T2.PROBE_FILE = probe
    assert [i.id for i in T2.plan(Ctx, 3)] == ["draft:DT1:p0", "draft:DPX:p0"]


def _settle(led, hold, out):
    led.append({"kind": "settle", "hold_id": hold, "phase": "T5", "task": "draft", "label": "x", "model": led.cfg.model,
                "input_tokens": 0, "output_tokens": out, "usd": 0.0, "failed": False})


def test_a_t5_call_is_refused_at_the_tuning_v32_cap(tmp_path):
    import dataclasses
    cfg = dataclasses.replace(L.load_budget_config(), closed_groups=frozenset())   # closed at 0.23 since T-229 L4; mechanics tested open
    led = L.Ledger(tmp_path / "ledger.jsonl", cfg, dry_run=False)
    _settle(led, "h1", 110_000)                                              # 110k x $2/M = $0.22 of the $0.23 group cap
    assert abs(led.spent(group="tuning_v32") - 0.22) < 1e-9
    with pytest.raises(L.BudgetExceeded, match="tuning_v32 sub-cap"):
        led.reserve("T5", "draft", "x", 0.02)
    assert led.reserve("T5", "draft", "x", 0.005)                            # a hold that fits is still allowed


def test_the_t5_task_cap_ledger_refuses_too_with_the_v33_settings(tmp_path, monkeypatch):
    monkeypatch.setitem(T3.V33, "out", tmp_path / "t236")      # never write start.json into the real results directory
    import dataclasses
    cfg = dataclasses.replace(L.load_budget_config(), closed_groups=frozenset())
    T3.configure("v3.3")
    led = T2.TaskCapLedger(tmp_path / "ledger.jsonl", cfg, dry_run=False)
    led.baseline = 0.0
    _settle(led, "h1", 120_000)
    with pytest.raises(L.BudgetExceeded):
        led.reserve("T5", "draft", "x", 0.02)
