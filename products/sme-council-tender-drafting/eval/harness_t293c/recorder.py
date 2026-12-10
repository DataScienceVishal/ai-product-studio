"""pytest plugin: record every distinct apply_rules input the test suite makes (the 'recorded test inputs' set).

    cd app/backend && REC_OUT=/path/rec.jsonl PYTHONPATH=<this dir> python3 -m pytest -p recorder -o addopts="" -q tests/test_tender_claimcheck*.py

Writes REC_OUT.<pid> (one per worker); gen_cases.py merges them and removes duplicates."""
import json
import os

_seen: set[str] = set()


def pytest_configure(config):
    from app.tender import claimcheck as cc
    real = cc.apply_rules
    path = os.environ["REC_OUT"]

    def wrapped(draft, model_claims, passages, outside_ids, *rest):   # T-301b: apply_rules grew a 5th arg (kept)
        try:
            claims = [{k: getattr(m, k) for k in ("span", "kind", "cited_ids", "verdict", "evidence_quote", "reason")} for m in model_claims]
            rec = json.dumps({"draft": draft, "claims": claims, "passages": {str(k): v for k, v in passages.items()},
                              "outside": sorted(outside_ids)}, sort_keys=True)
            if rec not in _seen:
                _seen.add(rec)
                with open(f"{path}.{os.getpid()}", "a", encoding="utf-8") as f:   # one file per xdist worker
                    f.write(rec + "\n")
        except Exception:
            pass
        return real(draft, model_claims, passages, outside_ids, *rest)

    cc.apply_rules = wrapped
