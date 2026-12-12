"""T-397: low bugs from the T-384 bug hunt (B-6, B-9, B-12): plain validation and upload messages."""
import io

import pytest

from .conftest import sign_up, verify_email


@pytest.fixture
def client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


def _up(client, url, data, name):
    return client.post(url, files={"file": (name, io.BytesIO(data), "application/octet-stream")})


def test_b6_long_pack_title_and_buyer_name_the_field_and_the_limit(client):
    r = client.post("/api/packs", json={"title": "t" * 5000, "buyer": "b" * 5000})
    assert r.status_code == 422
    problems = {f["field"]: f["problem"] for f in r.json()["fields"]}
    assert problems["title"] == "Pack title is too long (at most 200 characters)."
    assert problems["buyer"] == "Buyer is too long (at most 200 characters)."


def test_b9_long_company_name_gives_one_friendly_message(new_client):
    r = new_client().post("/api/auth/signup", json={"company_name": "c" * 121, "email": "a@b.test", "password": "correct horse battery"})
    assert r.status_code == 422
    fields = r.json()["fields"]
    assert fields == [{"field": "company_name", "problem": "Company name is too long (at most 120 characters)."}]


def test_b12_whitespace_only_text_file_says_no_readable_text(client):
    r = _up(client, "/api/evidence/documents", b"   \n\t  \n", "blank.txt")
    assert r.status_code == 422 and r.json()["error"] == "no_text"
    assert "no readable text" in r.json()["message"]


def test_b12_tiny_text_file_is_not_called_a_scan(client):
    r = _up(client, "/api/evidence/documents", b"hello", "tiny.txt")
    assert r.status_code == 422 and r.json()["error"] == "no_text"
    assert "Scanned" not in r.json()["message"]


def test_b12_text_file_renamed_pdf_says_not_a_valid_pdf(client):
    r = _up(client, "/api/evidence/documents", b"just some words in a text file " * 5, "notes.pdf")
    assert r.status_code == 422 and r.json()["error"] == "not_a_pdf"
    assert "isn't a valid PDF" in r.json()["message"] and "Scanned" not in r.json()["message"]


def test_t405_field_label_humanizes_unknown_fields():
    from app.errors import field_label
    assert field_label("q") == "Search"
    assert field_label("title") == "Pack title"
    assert field_label("items.0.text") == "Item text"
    assert field_label("word_limit") == "Word limit"
    assert field_label("") == "This field" and field_label("0") == "This field"


def test_t405_long_search_query_names_the_search_field(client):
    r = client.get("/api/evidence/search", params={"q": "x" * 2001})
    assert r.status_code == 422
    assert r.json()["fields"] == [{"field": "q", "problem": "Search is too long (at most 2000 characters)."}]
