"""T-425: pydantic min-length errors (string_too_short, too_short) become plain sentences on the server, like string_too_long."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app import errors


class Body(BaseModel):
    title: str = Field(min_length=1)
    password: str = Field(min_length=12)
    items: list[int] = Field(min_length=1)
    pairs: list[int] = Field(min_length=2)


@pytest.fixture(scope="module")
def tiny() -> TestClient:
    app = FastAPI()
    errors.install(app)

    @app.post("/x")
    def x(body: Body):
        return {}

    return TestClient(app)


def _problems(tiny, payload) -> dict[str, str]:
    r = tiny.post("/x", json=payload)
    assert r.status_code == 422 and r.json()["error"] == "invalid_input"
    return {f["field"]: f["problem"] for f in r.json()["fields"]}


def test_real_pydantic_types_are_the_ones_we_map(tiny):
    # Guards the premise: if pydantic renames these types or their ctx key, this fails before the mapping silently stops.
    from pydantic import ValidationError
    with pytest.raises(ValidationError) as ei:
        Body(title="", password="short", items=[], pairs=[1])
    kinds = {(e["loc"][0], e["type"], e["ctx"]["min_length"]) for e in ei.value.errors()}
    assert kinds == {("title", "string_too_short", 1), ("password", "string_too_short", 12),
                     ("items", "too_short", 1), ("pairs", "too_short", 2)}


def test_too_short_is_a_plain_sentence_with_the_field_label(tiny):
    got = _problems(tiny, {"title": "", "password": "short", "items": [], "pairs": [1]})
    assert got == {
        "title": "Pack title can't be empty.",
        "password": "Password is too short (at least 12 characters).",
        "items": "Items can't be empty.",
        "pairs": "Pairs is too short (at least 2 items).",
    }
    assert not any("should have" in p for p in got.values())


def test_a_real_route_says_pack_title_cannot_be_empty(new_client, outbox):
    from .conftest import sign_up, verify_email
    c = new_client()
    sign_up(c)
    verify_email(c, outbox)
    r = c.post("/api/packs", json={"title": ""})
    assert r.status_code == 422
    assert {"field": "title", "problem": "Pack title can't be empty."} in r.json()["fields"]
