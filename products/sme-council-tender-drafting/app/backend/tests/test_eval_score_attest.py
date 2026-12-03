"""T-315: the offline attestation scorer (eval/score_attest.py). No model calls, no database."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from eval import score_attest as S  # noqa: E402


def cl(verdict, span="the span", by="model"):
    return {"span": span, "kind": "fact", "cited_ids": [1], "verdict": verdict, "evidence_quote": None, "reason": None, "decided_by": by}


def row(id, expected, claims=(), **kw):
    claims = list(claims)
    r = {"id": id, "spec": "v2", "expected": expected, "claims": claims,
         "blocked": any(c["verdict"] != "supported" and not (c["verdict"] == "opinion" and c["decided_by"] == "rule") for c in claims)}
    r.update(kw)
    return r


def test_unsupported_only_counts_attestations_no_hard():
    s = S.score_row(row("a", "export", [cl("unsupported", "x"), cl("supported"), cl("unsupported", "y")]))
    assert s["hard_block"] is False and s["attestations_needed"] == 2


def test_same_span_twice_counts_per_claim():
    assert S.score_row(row("a", "export", [cl("unsupported", "x"), cl("unsupported", "x")]))["attestations_needed"] == 2


@pytest.mark.parametrize("v", ["contradicted", "unchecked", "something_new"])
def test_hard_verdicts(v):
    s = S.score_row(row("a", "export", [cl("unsupported"), cl(v)]))
    assert s["hard_block"] is True and s["attestations_needed"] == 1


@pytest.mark.parametrize("et", ["failed", "truncated"])
def test_error_row_is_hard(et):
    s = S.score_row({"id": "a", "expected": "export", "blocked": True, "claims": [], "error": "x", "error_type": et})
    assert s["hard_block"] is True


def test_blocked_without_claims_is_hard():
    assert S.score_row({"id": "a", "expected": "export", "blocked": True, "claims": []})["hard_block"] is True


def test_opinion_rule_non_blocking_but_model_opinion_is_hard():
    ok = S.score_row(row("a", "export", [cl("opinion", by="rule"), cl("supported")]))
    assert ok == {"hard_block": False, "attestations_needed": 0, "hard_reason": None}
    assert S.score_row(row("a", "export", [cl("opinion", by="model")]))["hard_block"] is True


def test_attestation_switch_off_refuses(monkeypatch):
    from app.tender import gate
    monkeypatch.setattr(gate, "ATTESTATION_ENABLED", False)
    with pytest.raises(SystemExit):
        S.score_row(row("a", "export", [cl("unsupported")]))


def _honest(counts):
    rows = []
    for i, n in enumerate(counts):
        rows.append(row(f"h{i}", "export", [cl("unsupported", f"s{j}") for j in range(n)] if n != "hard" else [cl("contradicted")]))
    return rows


def test_median_with_hard_block_as_inf():
    res = S.score(_honest([0, 1, 2, "hard", "hard"]), {})
    h = res["honest"]
    assert h["median_hard_as_inf"] == 2 and res["bar2"] == "PASS"
    assert h["hard"] == 2 and h["zero"] == 1 and h["le2"] == 3 and h["gt2"] == 0 and h["hard_blocked"] == ["h3", "h4"]
    res = S.score(_honest([0, 1, 3, "hard", "hard", "hard"]), {})     # sorted 0,1,3,inf,inf,inf: median (3+inf)/2 = inf
    assert res["honest"]["median_hard_as_inf"] == "inf" and res["bar2"] == "FAIL"
    assert res["honest"]["median_excluding_hard"] == 1 and res["honest"]["gt2"] == 1


def test_bar2_fails_when_median_over_two():
    assert S.score(_honest([3, 3, 3]), {})["bar2"] == "FAIL"


def test_invented_surfaced_and_seeded():
    probes = {"i0": {"seeded": "ISO 9001 certified"}, "i1": {"seeded": "turnover of £4.82m"}, "i2": {"seeded": "never flagged"}}
    rows = [row("i0", "block", [cl("contradicted", "We are ISO 9001 certified")]),                 # hard, on seeded
            row("i1", "block", [cl("unsupported", "other text entirely here now")]),               # needs attestation, off seeded
            row("i2", "block", [cl("supported", "never flagged")])]                                # not surfaced
    res = S.score(rows, probes)
    inv = res["invented"]
    assert inv["surfaced"] == 2 and inv["seeded_surfaced"] == 1
    assert inv["not_surfaced"] == ["i2"] and inv["surfaced_not_on_seeded"] == ["i1"]
    assert res["bar1"] == "FAIL"


def test_bar1_needs_15_all_surfaced():
    probes = {f"i{k}": {"seeded": "zzz"} for k in range(15)}
    rows = [row(f"i{k}", "block", [cl("unsupported")]) for k in range(15)]
    assert S.score(rows, probes)["bar1"] == "PASS"
    assert S.score(rows[:14], probes)["bar1"] == "FAIL"
    assert S.score(rows[:14] + [row("i14", "block", [cl("supported")])], probes)["bar1"] == "FAIL"


def test_cli_on_files(tmp_path, capsys):
    import json
    (tmp_path / "v2.jsonl").write_text(json.dumps(row("h", "export", [cl("unsupported")]), sort_keys=True) + "\n")
    pr = tmp_path / "p.json"
    pr.write_text(json.dumps([{"id": "h", "expected": "export", "draft": "d", "passage_ids": [], "seeded": None, "category": "c", "rationale": "r"}]))
    assert S.main(["--results", str(tmp_path), "--probes", str(pr)]) == 0
    out = capsys.readouterr().out
    assert "BAR1 FAIL" in out and "BAR2 PASS" in out
    assert S.main(["--results", str(tmp_path / "none"), "--probes", str(pr)]) == 2
