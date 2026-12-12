"""T-417: the backend and frontend FIELD_LABELS must not drift apart."""
import re
from pathlib import Path

import pytest

from app.errors import FIELD_LABELS

API_TS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "api.ts"

# One entry: a bare key, or a key in double or single quotes, then a label in double or single quotes.
_ENTRY = re.compile(r"""(?:"([^"\\]*)"|'([^'\\]*)'|([A-Za-z_$][\w$]*))\s*:\s*(?:"([^"\\]*)"|'([^'\\]*)')""")


def _parse_block(body: str) -> dict[str, str]:
    """Parse an object-literal body. Every entry must be understood: anything left after removing the parsed pairs
    other than commas and whitespace fails the test, so an entry in a form we do not parse cannot hide drift."""
    pairs: dict[str, str] = {}
    for m in _ENTRY.finditer(body):
        key = next(g for g in m.group(1, 2, 3) if g is not None)
        label = next(g for g in m.group(4, 5) if g is not None)
        assert key not in pairs, f"duplicate key {key!r} in FIELD_LABELS"
        pairs[key] = label
    leftover = _ENTRY.sub("", body)
    assert re.fullmatch(r"[\s,]*", leftover), f"unparsed text in FIELD_LABELS: {leftover.strip()!r}"
    return pairs


def _frontend_labels() -> dict[str, str]:
    src = API_TS.read_text(encoding="utf-8")
    block = re.search(r"const FIELD_LABELS[^=]*=\s*\{(.*?)\};", src, re.S)
    assert block, "FIELD_LABELS not found in frontend/src/api.ts"
    return _parse_block(block.group(1))


def test_parser_reads_every_entry_form():
    body = """\n  a: "A", 'b_c': 'B c', "items.0.text": "Item text",\n  $d: 'D',\n"""
    assert _parse_block(body) == {"a": "A", "b_c": "B c", "items.0.text": "Item text", "$d": "D"}


@pytest.mark.parametrize("body", ['a: "A", b: label', 'a: "A", ...OTHER', 'a: "A", // note', 'a: `A`', 'a: "A", a: "B"'])
def test_parser_refuses_unparsed_entries(body):
    with pytest.raises(AssertionError):
        _parse_block(body)


def test_field_labels_match_frontend():
    front = _frontend_labels()
    assert len(front) >= 5  # the parser found the real list
    assert front == FIELD_LABELS
