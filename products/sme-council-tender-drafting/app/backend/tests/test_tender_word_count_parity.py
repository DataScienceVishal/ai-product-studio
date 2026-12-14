"""T-489 (B-488-1): both backend counters give the counts in the fixture the editor's countWords is tested against."""
import json
from pathlib import Path

import pytest

from app.tender import draft, gate

CASES = json.loads((Path(__file__).resolve().parents[2] / "test-shared" / "word_count_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_counters_match_shared_fixture(case):
    assert gate.count_words(case["text"]) == case["count"]
    assert draft.count_words(case["text"]) == case["count"]
