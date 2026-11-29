"""T-229 prompt v2: draft:v2 exists beside v1, is NOT active until the freeze, has a pinned SHA, selects through the draft path,
and carries no held-out wording. Tuning data rule: only the 3 demo packs and the 10-question dev trap set."""
import hashlib
import json
from pathlib import Path

import pytest
from sqlalchemy import select

from app.tender import draft as dr
from app.tender import llm
from app.tender_models import Draft

from .test_tender_draft import client, confirmed_pack, db, draft_now, latest  # noqa: F401  (fixtures)

PRODUCT = Path(__file__).resolve().parents[3]
V1_FROZEN_SHA = "b5ac0b81fdb9ec0a6ea698d54a0ad4ea31b8091010f91693ad8caff67d29e847"   # EVAL.md Run configuration
V2_SHA = hashlib.sha256(dr.DRAFT_V2_SYSTEM.encode()).hexdigest()
_PINNED_V2_SHA = "c87c456a603a45302b2081a1d638e258aaa57f747a69ed7e084d102627013d1b"


def test_v1_is_unchanged_and_no_longer_the_active_prompt():
    assert dr.DRAFT_SPEC is dr.DRAFT_SPEC_V2 and dr.DRAFT_SPEC_V1.prompt_version == "v1"      # L3 freeze (T-229 step 5): v2 is active
    assert dr.draft_spec_sha256("v1") == V1_FROZEN_SHA          # the frozen L2 prompt, byte for byte (reproducibility of L2)


def test_v2_is_registered_with_the_same_schema_effort_and_cap():
    v1, v2 = dr.DRAFT_SPECS["v1"], dr.DRAFT_SPECS["v2"]
    assert (v2.name, v2.prompt_version) == ("draft", "v2")
    assert (v2.output_model, v2.max_output_tokens, v2.effort, v2.model) == (v1.output_model, v1.max_output_tokens, v1.effort, v1.model)
    assert v2.system != v1.system
    assert dr.draft_spec_sha256("v2") == V2_SHA and len(V2_SHA) == 64


def test_v2_sha_is_pinned():
    # a deliberate edit of the v2 text changes this; update it together with the tuning note (reviews/T-229-prompt-v2-tuning.md)
    assert V2_SHA == dr.draft_spec_sha256("v2") == _PINNED_V2_SHA


def test_v2_and_v1_cache_keys_differ():
    payload = {"question": "q", "word_limit": "no limit stated", "marks": "not stated", "passages": "[E-1] x"}
    assert llm.canonical_key(dr.DRAFT_SPECS["v1"], payload) != llm.canonical_key(dr.DRAFT_SPECS["v2"], payload)


@pytest.mark.parametrize("fragment", [
    "one id per bracket", "[NEEDS FIRM INPUT:", "never [E-12, E-4]", "Never write \"what is missing\"", "for example",
    "Return JSON: answer, gaps", "used_ids"])
def test_v2_text_has_the_rules(fragment):
    assert fragment in dr.DRAFT_V2_SYSTEM


@pytest.mark.parametrize("word", ["washroom", "play area", "play-area", "RIDDOR", "CCTV", "TUPE", "carbon", "volunteer",
                                  "apprentice", "uncovered", "funeral", "Risk:", "touch point",
                                  "SLA", "S01", "S05", "S09", "TR0", "TR1", "TR2", "TR3"])
def test_v2_has_no_held_out_or_sheet_wording(word):
    # curated from the held-out packs, the trap set TR01-TR30 and the E2 review sheet: none may appear in the prompt
    assert word.lower() not in dr.DRAFT_V2_SYSTEM.lower()


def test_tuning_items_are_only_demo_packs_and_the_dev_trap_set():
    keys = PRODUCT / "eval" / "keys"
    demo = set(json.loads((keys / "retrieval_labels.json").read_text())["packs"])
    manifest = json.loads((PRODUCT / "demo-data" / "packs" / "manifest.json").read_text())
    held = {Path(n).stem for n in manifest["drafting_heldout"]}
    assert {n.split("-")[0] for n in demo} == {"S04", "S08", "S12"}
    assert not {Path(n).stem for n in demo} & held
    dev = json.loads((keys / "dev_trap_set.json").read_text())
    assert [d["id"] for d in dev] == [f"DT{i:02d}" for i in range(1, 11)]
    trap = json.loads((keys / "trap_set.json").read_text())
    assert not {d["question"] for d in dev} & {t["question"] for t in trap}       # no dev question is a held-out trap question


def test_draft_path_uses_the_selected_spec_and_records_its_version(client, app, db, monkeypatch):
    monkeypatch.setattr(dr, "DRAFT_SPEC", dr.DRAFT_SPECS["v2"])
    pid, rid = confirmed_pack(client, app)
    draft_now(client, app, pid)
    row = db.scalars(select(Draft).where(Draft.requirement_id == rid)).first()
    assert row.prompt_version == "v2"


def test_default_draft_path_records_v2(client, app, db):
    pid, rid = confirmed_pack(client, app)
    draft_now(client, app, pid)
    assert db.scalars(select(Draft).where(Draft.requirement_id == rid)).first().prompt_version == "v2"


def test_fit_to_limit_keeps_trailing_needs_firm_input_marker():
    """v2-style answer: cited sentences, then a trailing gap marker. Shortening must not drop the marker."""
    from app.tender.draft import _GAP, count_words, fit_to_limit
    answer = ("We hold ISO 9001 certification [E-1]. We clean daily [E-2]. Supervisors inspect weekly [E-3]. "
              "Records are kept for a year [E-4]. [NEEDS FIRM INPUT: Gold membership number]")
    out = fit_to_limit(answer, 14)
    assert _GAP.search(out), out
    assert count_words(out) <= 14
    assert out.rstrip().endswith("]")
