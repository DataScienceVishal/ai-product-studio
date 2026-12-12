"""T-398c / TESTPLAN L2: Hindi, Tamil and Urdu evidence as .txt and .docx is accepted, kept intact and found by search in its own script."""
import io

import docx
import pytest

from .conftest import sign_up, verify_email

SAMPLES = {
    "hindi": ("हमारी सुरक्षा नीति और कर्मचारी प्रशिक्षण 2025 में मंज़ूर हुआ और सभी 42 कर्मचारी हर साल प्रशिक्षण पूरा करते हैं", "सुरक्षा प्रशिक्षण"),
    "tamil": ("எங்கள் சமூக மதிப்பு உறுதிமொழிகள் 12 பயிற்சிகளை உள்ளடக்கியவை", "சமூக மதிப்பு"),
    "urdu": ("ہماری حفاظتی پالیسی اور عملے کی تربیت 2025 میں منظور ہوئی اور تمام 42 ملازمین ہر سال تربیت مکمل کرتے ہیں", "حفاظتی پالیسی"),
}


@pytest.fixture
def client(new_client, outbox):
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    return c


def _docx(text: str) -> bytes:
    d = docx.Document()
    d.add_paragraph(text)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def _upload(client, name: str, data: bytes, mime: str):
    return client.post("/api/evidence/documents", files={"file": (name, io.BytesIO(data), mime)}, data={"category": "policy"})


@pytest.mark.parametrize("lang", sorted(SAMPLES))
@pytest.mark.parametrize("kind", ["txt", "docx"])
def test_indic_evidence_is_accepted_and_searchable(client, lang, kind):
    sentence, query = SAMPLES[lang]
    name = f"{lang}.{kind}"
    if kind == "txt":
        r = _upload(client, name, sentence.encode("utf-8"), "text/plain")
    else:
        r = _upload(client, name, _docx(sentence), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert r.status_code == 201, r.text
    res = client.get("/api/evidence/search", params={"q": query}).json()["results"]
    assert res, f"search for {query!r} found nothing in {name}"
    assert res[0]["document"] == name
    assert sentence in res[0]["text"], f"text not intact: {res[0]['text']!r}"
    docs = client.get("/api/evidence/documents").json()
    listed = docs["documents"] if isinstance(docs, dict) else docs
    row = next(d for d in listed if d["filename"] == name)
    assert row["page_count"] == 1 and row["status"] == "parsed", row


def test_each_script_ranks_its_own_document_first_in_one_tenant(client):
    """L2 (T-424): all three scripts in ONE tenant. Each query's top hit is its own document and no other script's
    document outranks it (a document of another script may be absent, never ahead)."""
    for lang, (sentence, _query) in SAMPLES.items():
        r = _upload(client, f"{lang}.txt", sentence.encode("utf-8"), "text/plain")
        assert r.status_code == 201, r.text
    for lang, (sentence, query) in SAMPLES.items():
        res = client.get("/api/evidence/search", params={"q": query}).json()["results"]
        assert res, f"search for {query!r} found nothing"
        assert res[0]["document"] == f"{lang}.txt", [r["document"] for r in res]
        assert sentence in res[0]["text"]
        own = [i for i, r in enumerate(res) if r["document"] == f"{lang}.txt"]
        assert own == [0], f"{lang}: own document appears at {own} in {[r['document'] for r in res]}"


def test_within_one_script_the_better_match_ranks_first(client):
    """S3 (T-425): two Hindi documents, uploaded weaker first. The query has two words; one document has both, the other
    only the first. The document with both must be ahead of the other."""
    weak = "हमारी सुरक्षा जाँच हर महीने होती है और रिपोर्ट प्रबंधक को भेजी जाती है"
    strong, query = SAMPLES["hindi"]
    for name, text in (("hindi_weak.txt", weak), ("hindi_strong.txt", strong)):
        assert _upload(client, name, text.encode("utf-8"), "text/plain").status_code == 201
    res = client.get("/api/evidence/search", params={"q": query}).json()["results"]
    names = [r["document"] for r in res]
    assert names and names[0] == "hindi_strong.txt", names
    assert names.count("hindi_strong.txt") == 1
