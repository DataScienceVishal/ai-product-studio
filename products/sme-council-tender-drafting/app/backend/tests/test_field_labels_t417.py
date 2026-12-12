"""T-417: the backend and frontend FIELD_LABELS must not drift apart."""
import re
from pathlib import Path

from app.errors import FIELD_LABELS

API_TS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "api.ts"


def _frontend_labels() -> dict[str, str]:
    src = API_TS.read_text(encoding="utf-8")
    block = re.search(r"const FIELD_LABELS[^=]*=\s*\{(.*?)\};", src, re.S)
    assert block, "FIELD_LABELS not found in frontend/src/api.ts"
    pairs = re.findall(r'(\w+)\s*:\s*"([^"]*)"', block.group(1))
    return dict(pairs)


def test_field_labels_match_frontend():
    front = _frontend_labels()
    assert len(front) >= 5  # the parser found the real list
    assert front == FIELD_LABELS
