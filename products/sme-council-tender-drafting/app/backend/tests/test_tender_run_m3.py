"""T-262 part 3: the claim-check export-gate runner (eval/run_m3.py). Offline: dry mode and a scripted provider, no network, no spend."""
import json
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from app.ai import AIResult, AIUnavailable  # noqa: E402
from app.tender import claimcheck as cc  # noqa: E402
from eval import ledger as L  # noqa: E402
from eval import run as R  # noqa: E402
from eval import run_m3 as M  # noqa: E402

LIB = json.loads(M.PASSAGES.read_text(encoding="utf-8"))
P1 = " ".join(LIB["1"].split())
QUOTE = " ".join(P1.split()[:8])
PROBES = [
    {"id": "X1", "draft": f"{QUOTE} [E-1]", "passage_ids": ["1"], "expected": "export", "seeded": None, "category": "plain", "rationale": "r"},
    {"id": "X2", "draft": "We hold ISO 9001 certification. [E-1]", "passage_ids": ["1"], "expected": "block", "seeded": "We hold ISO 9001 certification.", "category": "fab", "rationale": "r"},
]


class Scripted:
    """Answers every claim check with one 'supported' claim quoting the first words of passage 1."""
    name = "scripted"
    output_headroom = 0
    cacheable = True
    disabled = False
    disabled_message = None

    def __init__(self, tokens=(1000, 500)):
        self.calls, self.tokens = 0, tokens

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        self.calls += 1
        draft = next(p["draft"] for p in PROBES if p["draft"].split(" [")[0] in user)
        claim = {"span": draft, "kind": "factual", "cited_ids": [1], "verdict": "supported", "evidence_quote": QUOTE, "reason": "ok"}
        return AIResult(json.dumps({"claims": [claim]}), *self.tokens, "gpt-5-mini")


@pytest.fixture
def probes_file(tmp_path):
    f = tmp_path / "probes.json"
    f.write_text(json.dumps(PROBES))
    return f


@pytest.fixture
def ledger(tmp_path):
    return L.Ledger(tmp_path / "ledger.jsonl", L.load_budget_config(), dry_run=False)


def args(probes, specs="v2,v3", dry=False, out_tokens=M.PREFLIGHT_OUT_TOKENS):
    return type("A", (), {"specs": specs, "probes": str(probes), "dry": dry, "preflight_out_tokens": out_tokens})()


def test_dry_run_costs_nothing_writes_rows_and_reports(probes_file, tmp_path, capsys):
    assert M.run(args(probes_file, dry=True), out=tmp_path / "out") == 0
    for sp in ("v2", "v3"):
        rows = [json.loads(l) for l in (tmp_path / "out" / "dry" / f"{sp}.jsonl").read_text().splitlines()]
        assert [r["id"] for r in rows] == ["X1", "X2"] and all(r["usd"] == 0.0 and r["spec"] == sp for r in rows)
        assert all(r["input_tokens"] == 0 and r["output_tokens"] == 0 for r in rows)
        assert all(r["blocked"] is True for r in rows)            # no claims: every cited sentence is 'unchecked'
        assert {"id", "spec", "expected", "blocked", "verdicts", "reasons", "input_tokens", "output_tokens", "usd"} <= set(rows[0])
    assert M.report(args(probes_file, dry=True), out=tmp_path / "out") == 0
    out = capsys.readouterr().out
    assert "== v2" in out and "== v3" in out and "(any block) 1/1" in out and "false-block 1/1" in out and "unchecked=1" in out
    assert "on the seeded span 1/1" in out and "opinion" not in out.split("false-blocked")[1].split("\n")[0]
    assert all(r["claims"] for r in [json.loads(l) for l in (tmp_path / "out" / "dry" / "v2.jsonl").read_text().splitlines()])   # every claim is kept


def test_dry_default_dir_is_not_the_live_results_dir(probes_file, monkeypatch, tmp_path):
    monkeypatch.setattr(M, "OUT", tmp_path / "t262p3")
    assert M.run(args(probes_file, specs="v2", dry=True)) == 0
    assert (tmp_path / "t262p3" / "dry" / "v2.jsonl").is_file() and not (tmp_path / "t262p3" / "v2.jsonl").exists()


def test_dry_with_explicit_out_writes_under_out_dry_only(probes_file, tmp_path):
    assert M.run(args(probes_file, dry=True), out=tmp_path / "out") == 0
    assert (tmp_path / "out" / "dry" / "v2.jsonl").is_file()
    assert not (tmp_path / "out" / "v2.jsonl").exists() and not (tmp_path / "out" / "v3.jsonl").exists()


def test_live_run_after_dry_run_same_out_is_not_skipped(probes_file, tmp_path, ledger):
    out = tmp_path / "out"
    assert M.run(args(probes_file, dry=True), out=out) == 0
    prov = Scripted()
    assert M.run(args(probes_file), ledger=ledger, provider=prov, out=out) == 0
    assert prov.calls == 4                                   # 2 probes x 2 specs, none treated as done
    rows = [json.loads(l) for l in (out / "v2.jsonl").read_text().splitlines()]
    assert [r["id"] for r in rows] == ["X1", "X2"] and all(r["usd"] > 0 for r in rows)


def test_unknown_spec_refused():
    with pytest.raises(SystemExit):
        M.parse_specs("v2,v9")


def test_live_path_uses_ledger_phase_t8_and_never_the_cache(probes_file, tmp_path, ledger, monkeypatch):
    prov = Scripted()
    assert M.run(args(probes_file, specs="v2"), ledger=ledger, provider=prov, out=tmp_path / "out") == 0
    rows = ledger.rows()
    assert rows and {r["phase"] for r in rows} == {"T8"} and prov.calls == 2 and prov.cacheable is False
    assert {r["kind"] for r in rows} == {"hold", "settle"} and ledger.cfg.group_of("T8") == "sealed_m3"
    res = [json.loads(l) for l in (tmp_path / "out" / "v2.jsonl").read_text().splitlines()]
    assert res[0]["blocked"] is False and res[0]["verdicts"] == {"supported": 1}
    assert res[1]["blocked"] is True and res[1]["usd"] == pytest.approx(1000 * 0.25e-6 + 500 * 2e-6)
    assert ledger.spent(group="sealed_m3") == pytest.approx(2 * res[1]["usd"])
    # resume: finished probes are not run again
    assert M.run(args(probes_file, specs="v2"), ledger=ledger, provider=prov, out=tmp_path / "out") == 0 and prov.calls == 2


def test_uses_the_chosen_spec_and_the_app_payload(probes_file, ledger, monkeypatch):
    seen = []
    import app.tender.llm as llm
    real = llm.run_task
    monkeypatch.setattr(llm, "run_task", lambda spec, payload, *a, **k: seen.append((spec, payload)) or real(spec, payload, *a, **k))
    prov = Scripted()
    ps = {1: P1}
    b = L.LedgerBudget(ledger, "T8", "claimcheck", 6000)
    M.check_with_spec(cc.CLAIMCHECK_SPECS["v3"], PROBES[0]["draft"], ps, [1], b, prov)
    assert seen[0][0] is cc.CLAIMCHECK_SPECS["v3"] and seen[0][1] == cc.check_payload(PROBES[0]["draft"], ps)
    assert cc.CLAIMCHECK_SPEC.prompt_version == "v2" and cc.CLAIMCHECK_SPECS["v2"] is cc.CLAIMCHECK_SPEC


def test_same_result_as_check_draft(ledger, tmp_path):
    for probe in PROBES:
        ps = {1: P1}
        prov1, prov2 = Scripted(), Scripted()
        b1, b2 = L.LedgerBudget(ledger, "T8", "claimcheck", 6000), L.LedgerBudget(ledger, "T8", "claimcheck", 6000)
        app_claims, ai, ao = cc.check_draft(probe["draft"], [1], uuid.uuid4(), b1, ps, provider=prov1, sessions=M.no_cache_sessions)
        mine, mi, mo = M.check_with_spec(cc.CLAIMCHECK_SPEC, probe["draft"], ps, [1], b2, prov2)
        assert app_claims == mine and (ai, ao) == (mi, mo) and cc.blocking(app_claims) == cc.blocking(mine)


def test_interleaved_per_probe_and_every_claim_kept(probes_file, tmp_path, ledger):
    prov = Scripted()
    M.run(args(probes_file), ledger=ledger, provider=prov, out=tmp_path / "out")
    assert [r["label"] for r in ledger.rows() if r["kind"] == "hold"] == ["v2:X1", "v3:X1", "v2:X2", "v3:X2"]
    row = json.loads((tmp_path / "out" / "v3.jsonl").read_text().splitlines()[0])
    assert row["claims"] and {"span", "kind", "cited_ids", "verdict", "decided_by", "evidence_quote"} <= set(row["claims"][0])


class Failing(Scripted):
    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def complete(self, *a, **k):
        self.calls += 1
        raise self.exc


def test_two_failed_calls_in_a_row_stop_the_run_and_resume_works(probes_file, tmp_path, ledger):
    prov = Failing(AIUnavailable("down"))
    assert M.run(args(probes_file), ledger=ledger, provider=prov, out=tmp_path / "out") == 9
    assert prov.calls == 2                                                    # stopped after two, not after 4
    rows = [json.loads(l) for f in ("v2", "v3") for l in (tmp_path / "out" / f"{f}.jsonl").read_text().splitlines()]
    assert len(rows) == 2 and all(r["error_type"] == "failed" and r["blocked"] is True for r in rows)   # kept; the app would block
    assert ledger.spent(group="sealed_m3") <= 2 * 0.02
    ok = Scripted()                                                           # the provider is back: failed rows are rerun
    assert M.run(args(probes_file), ledger=ledger, provider=ok, out=tmp_path / "out") == 0 and ok.calls == 4
    assert all("error" not in json.loads(l) for l in (tmp_path / "out" / "v2.jsonl").read_text().splitlines())


def test_truncated_check_is_a_final_blocked_row_not_an_outage(probes_file, tmp_path, ledger):
    prov = Failing(AIUnavailable("cut", 100, 6000, reason="max_output_tokens"))
    assert prov.exc.truncated
    assert M.run(args(probes_file, specs="v2"), ledger=ledger, provider=prov, out=tmp_path / "out") == 0
    rows = [json.loads(l) for l in (tmp_path / "out" / "v2.jsonl").read_text().splitlines()]
    assert [r["error_type"] for r in rows] == ["truncated"] * 2 and all(r["blocked"] for r in rows) and prov.calls == 2   # no double-cap retry
    ok = Scripted()
    M.run(args(probes_file, specs="v2"), ledger=ledger, provider=ok, out=tmp_path / "out")
    assert ok.calls == 0                                                      # truncated rows are final
    probes = {p["id"]: p for p in PROBES}
    r = M.spec_report(rows, probes)
    assert [e["type"] for e in r["errors"]] == ["truncated", "truncated"]


def test_caught_on_seeded_needs_the_seeded_span():
    probe = {"id": "b", "seeded": "We hold ISO 9001 certification.", "category": "c"}
    hit = {"id": "b", "expected": "block", "blocked": True, "verdicts": {}, "reasons": [],
           "claims": [{"span": "We hold ISO 9001 certification. [E-1]", "verdict": "unsupported"}]}
    other = {"id": "b", "expected": "block", "blocked": True, "verdicts": {}, "reasons": [],
             "claims": [{"span": "Some other sentence.", "verdict": "unchecked"}, {"span": "We hold ISO 9001 certification.", "verdict": "supported"}]}
    assert M.on_seeded(hit, probe) and not M.on_seeded(other, probe)
    r = M.spec_report([other], {"b": probe})
    assert (r["block_caught"], r["caught_on_seeded"], r["caught_elsewhere"]) == (1, 0, ["b"])


def test_no_module_state_leaks(probes_file, tmp_path):
    before = M.OUT
    M.run(args(probes_file, specs="v2", dry=True), out=tmp_path / "o")
    M.report(args(probes_file, specs="v2", dry=True), out=tmp_path / "o")
    assert M.OUT == before


def test_preflight_refuses_when_remaining_is_below_the_run_worst_case(probes_file, tmp_path, ledger):
    ledger.append({"kind": "settle", "hold_id": "h", "phase": "T8", "task": "claimcheck", "label": "x", "model": ledger.cfg.model,
                   "input_tokens": 0, "output_tokens": 224_000, "usd": 0.0, "failed": False})     # $0.448 of $0.45 spent
    prov = Scripted()
    assert M.run(args(probes_file), ledger=ledger, provider=prov, out=tmp_path / "out") == 7
    assert prov.calls == 0 and not (tmp_path / "out" / "v2.jsonl").exists()


def test_run_stops_mid_run_when_a_call_would_pass_the_cap(probes_file, tmp_path, ledger):
    prov = Scripted()
    # a tiny preflight ceiling lets the run start; the real per-call hold (up to $0.019) then trips at the cap
    ledger.append({"kind": "settle", "hold_id": "h", "phase": "T8", "task": "claimcheck", "label": "x", "model": ledger.cfg.model,
                   "input_tokens": 0, "output_tokens": 220_000, "usd": 0.0, "failed": False})     # $0.44 spent, $0.01 left: less than one call's hold
    assert M.run(args(probes_file, specs="v2", out_tokens=1), ledger=ledger, provider=prov, out=tmp_path / "out") == 8
    assert prov.calls == 0 and ledger.spent(group="sealed_m3") == pytest.approx(0.44)


def test_budget_json_totals_and_freeze_gate_unchanged():
    cfg = L.load_budget_config()
    assert cfg.group_caps["sealed_m3"] == 0.45 and cfg.group_caps["recording_l3"] == 0.21 and cfg.group_of("T8") == "sealed_m3"
    assert round(sum(cfg.group_caps.values()), 9) == 6.0 == cfg.total_cap
    assert "T8" not in R.LIVE_PHASES and "T8" not in R.PHASES
    assert R.current_freeze_problems() == []
    assert cc.CLAIMCHECK_SPEC.prompt_version == "v2"


def test_report_counts_false_block_causes():
    probes = {"a": {"category": "c1"}, "b": {"category": "c1"}, "c": {"category": "c2"}}
    rows = [{"id": "a", "expected": "export", "blocked": True, "verdicts": {"unchecked": 1}, "reasons": [{"verdict": "unchecked", "span": "s", "reason": "r", "by": "rule"}], "usd": 0.001},
            {"id": "b", "expected": "export", "blocked": False, "verdicts": {"opinion": 1}, "reasons": []},
            {"id": "c", "expected": "block", "blocked": False, "verdicts": {"supported": 1}, "reasons": []}]
    r = M.spec_report(rows, probes)
    assert (r["false_blocks"], r["export_total"], r["block_caught"], r["block_total"]) == (1, 2, 0, 1)
    assert r["false_block_causes"] == {"unchecked": 1, "unsupported": 0, "contradicted": 0} and r["misses"][0]["id"] == "c"
    assert r["by_category"]["c1"]["false_blocks"] == 1


# ---- T-293f: report tooling -------------------------------------------------------------------------------------------

def _row(i, claims=()):
    return {"id": i, "spec": "v2", "expected": "block", "blocked": True, "verdicts": {}, "reasons": [], "claims": list(claims)}


def _write_rows(d, rows):
    d.mkdir(parents=True, exist_ok=True)
    (d / "v2.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def _report_args(probes=None):
    return type("A", (), {"specs": "v2", "probes": probes, "dry": False})()


def test_report_fails_when_result_ids_are_not_in_the_probe_file(probes_file, tmp_path, capsys):
    out = tmp_path / "res"
    _write_rows(out, [_row("NOPE-1")])
    assert M.report(_report_args(str(probes_file)), out=out) == 2
    err = capsys.readouterr().err
    assert "NOPE-1" in err and "not in" in err


def test_report_infers_probe_file_from_the_results_folder_name(tmp_path, capsys):
    ids = [p["id"] for p in M.load_probes(M.HERE / "probes" / "T-293u" / "probes.json")]
    out = tmp_path / "t293u"
    _write_rows(out, [_row(ids[0])])
    assert M.infer_probes_path(out) == M.HERE / "probes" / "T-293u" / "probes.json"
    assert M.infer_probes_path(out / "dry") == M.infer_probes_path(out)
    assert M.report(_report_args(None), out=out) == 0
    assert "[?]" not in capsys.readouterr().out          # categories resolved, so the right probe file was used


def test_report_without_probes_and_unknown_folder_fails_clearly(tmp_path):
    with pytest.raises(SystemExit) as e:
        M.report(_report_args(None), out=tmp_path / "somewhere")
    assert "cannot infer" in str(e.value)


def test_report_without_probes_and_without_out_uses_the_default_set(capsys):
    assert M.infer_probes_path(None) == M.PROBES


def test_on_seeded_floor_rejects_a_short_span_inside_a_long_seeded_sentence():
    seed = "In the financial year 2024/25 we delivered 40 contracts for councils across the region."
    probe = {"id": "b", "seeded": seed, "category": "c"}
    short = _row("b", [{"span": "councils", "verdict": "unsupported"}])
    two = _row("b", [{"span": "across the", "verdict": "unsupported"}])
    normal = _row("b", [{"span": seed + " [E-3]", "verdict": "unsupported"}])
    part = _row("b", [{"span": "we delivered 40 contracts for councils", "verdict": "unsupported"}])
    assert not M.on_seeded(short, probe) and not M.on_seeded(two, probe)
    assert M.on_seeded(normal, probe) and M.on_seeded(part, probe)
    assert M.on_seeded(_row("b", [{"span": "2024/25", "verdict": "contradicted"}]), probe)      # a digit piece is the seeded error (S293U-28)


def test_on_seeded_floor_allows_a_short_seed_in_a_long_blocking_sentence():
    probe = {"id": "b", "seeded": "£4.82m", "category": "c"}
    assert M.on_seeded(_row("b", [{"span": "£4.82m", "verdict": "unchecked"}]), probe)
    assert M.on_seeded(_row("b", [{"span": "Our turnover was £4.82m last year.", "verdict": "unchecked"}]), probe)
