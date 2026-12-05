"""Offline tests for the T-229 tuning driver (no network, no ledger file, no spend)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from app.tender import draft as dr  # noqa: E402
from eval import tune_v2 as T  # noqa: E402
from eval.ledger import BudgetExceeded  # noqa: E402


@pytest.fixture
def restore_draft():
    saved = (dr.Limits, dr.APP_PASSAGES)
    yield
    dr.Limits, dr.APP_PASSAGES = saved


def test_override_passages_changes_what_the_drafter_shows(restore_draft):
    T.override_passages(dr, 8)
    assert dr.Limits().passages == 8
    hits = [type("H", (), {"display_no": i + 1, "text": f"text {i}"})() for i in range(10)]
    assert len(dr.passage_block(hits, dr.Limits()).splitlines()) == 8
    assert dr.Limits().passage_chars == dr.APP_PASSAGE_CHARS


def test_override_passages_back_to_six(restore_draft):
    T.override_passages(dr, 8)
    T.override_passages(dr, 6)
    assert dr.Limits().passages == 6


def test_bare_subclass_would_not_have_worked():
    """The original bug: a subclass without @dataclass keeps the parent's __init__ default."""
    class Bad(dr.Limits):
        passages: int = 8
    assert Bad().passages == dr.Limits().passages != 8


def _row(n, ids):
    return {"item": n, "result": {"retrieved_ids": ids}}


def test_check_passage_counts_accepts_k_and_rejects_other():
    T.check_passage_counts([_row("a", list("123456")), {"item": "e", "result": {"error": "x"}}], 6)
    with pytest.raises(AssertionError, match="k=8"):
        T.check_passage_counts([_row("a", list("123456"))], 8)


def test_task_cap_ledger_refuses_hold_over_the_cap(tmp_path):
    from eval.ledger import load_budget_config
    import dataclasses
    led = T.TaskCapLedger(tmp_path / "ledger.jsonl", dataclasses.replace(load_budget_config(), closed_groups=frozenset()), dry_run=False)
    led.baseline = led.spent()
    led.task_cap = 0.01
    with pytest.raises(BudgetExceeded, match="task cap"):
        led.reserve("T3", "x", "t", 0.02)
