"""T-340: claimcheck:v4 (inactive) asks the model to check every scope noun, quantity word, method, purpose and commitment against
the quote and answer 'added: <words>'. Offline: a scripted model answers; no live call. Examples are invented for this task."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from eval import run as eval_run  # noqa: E402
from eval import run_m3 as M      # noqa: E402
from app.ai import AIResult
from app.tender import claimcheck as cc
from app.tender.draft import CHECK_SYSTEM_BYTES
from app.tender.scripted_ai import ScriptedFakeAI, parse_blocks

V2_SHA = hashlib.sha256(cc.CLAIMCHECK_SPEC.system.encode()).hexdigest()
PASSAGE = "Our team cleans ground and first floor glazing every month."
CLAIM = "We clean all glazing every month."


class Scripted(ScriptedFakeAI):
    """Answers the claim check with a fixed claim list and records the system text it was given."""
    def __init__(self, claims):
        super().__init__()
        self.claims, self.systems = claims, []

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        if (json_schema or {}).get("title") == "ClaimcheckOutput":
            self.systems.append(system)
            text = json.dumps({"claims": self.claims})
            return AIResult(text, len(user.split()), len(text.split()), "fake")
        return super().complete(system, user, max_output_tokens, json_schema=json_schema, effort=effort)


class NoBudget:
    def hold(self, estimate):
        return 1

    def settle(self, *a, **k):
        pass


def added_claim(reason="added: all glazing", verdict="unsupported"):
    return {"span": "We clean all glazing every month.", "kind": "factual", "cited_ids": [1], "verdict": verdict,
            "evidence_quote": None, "reason": reason}


def test_v4_registered_inactive_and_small():
    assert set(cc.CLAIMCHECK_SPECS) == {"v2", "v3", "v4"}
    v4 = cc.CLAIMCHECK_SPECS["v4"]
    assert v4 is cc.CLAIMCHECK_SPEC_V4 and (v4.name, v4.prompt_version) == ("claimcheck", "v4")
    assert len(v4.system) + 200 < CHECK_SYSTEM_BYTES
    assert cc.claimcheck_spec_sha256("v4") == hashlib.sha256(v4.system.encode()).hexdigest() != V2_SHA


def test_v4_text_has_the_clause_instruction_and_keeps_v2_intact():
    v2, v4 = cc.CLAIMCHECK_SPEC.system, cc.CLAIMCHECK_SPEC_V4.system
    for word in ("clause by clause", "scope noun", "quantity word", "all, every, any", "method or mechanism", "purpose",
                 "commitment or promise", "must be stated in the quote", "added: "):
        assert word in v4, word
    head, tail = v2.split(" Do not skip a claim because it looks minor.")
    assert v4.startswith(head) and v4.endswith(" Do not skip a claim because it looks minor.") and not tail
    assert "clause by clause" not in v2


def test_v2_is_still_active_and_its_sha_unchanged():
    # Pinned at T-340 from the committed v2 text: any edit to the active prompt breaks this (and the freeze gate).
    assert cc.CLAIMCHECK_SPEC is cc.CLAIMCHECK_SPECS["v2"] and cc.CLAIMCHECK_SPEC.prompt_version == "v2"
    assert V2_SHA == cc.claimcheck_spec_sha256("v2") == EXPECTED_V2_SHA
    assert eval_run.current_freeze_problems() == []


def test_check_draft_still_uses_v2_not_v4():
    p = Scripted([added_claim()])
    cc.check_draft(CLAIM + " [E-1]", [1], None, NoBudget(), {1: PASSAGE}, provider=p, sessions=M.no_cache_sessions)
    assert len(p.systems) == 1
    assert cc.CLAIMCHECK_SPEC.system in p.systems[0] and cc.CLAIMCHECK_SPEC_V4.system not in p.systems[0]
    assert "clause by clause" not in p.systems[0]


def test_harness_path_sends_v4_text_when_asked():
    p = Scripted([added_claim()])
    M.check_with_spec(cc.CLAIMCHECK_SPEC_V4, CLAIM + " [E-1]", {1: PASSAGE}, [1], NoBudget(), p)
    assert cc.CLAIMCHECK_SPEC_V4.system in p.systems[0]


def test_model_added_verdict_blocks_like_any_unsupported_claim():
    draft = CLAIM + " [E-1]"
    out = cc.apply_rules(draft, [cc.ClaimItem(**added_claim())], {1: PASSAGE}, set())
    plain = cc.apply_rules(draft, [cc.ClaimItem(**added_claim(reason="The quote does not say this."))], {1: PASSAGE}, set())
    assert cc.blocking(out) and cc.blocking(plain)
    assert [c.verdict for c in out] == [c.verdict for c in plain] == ["unsupported"]
    assert out[0].decided_by == plain[0].decided_by == "model" and out[0].reason.startswith("added: ")
    assert out[0].evidence_quote is None


def test_added_verdict_flows_through_the_whole_app_path_and_an_honest_one_exports():
    p = Scripted([added_claim()])
    claims, _, _ = M.check_with_spec(cc.CLAIMCHECK_SPEC_V4, CLAIM + " [E-1]", {1: PASSAGE}, [1], NoBudget(), p)
    assert cc.blocking(claims) and claims[0].reason.startswith("added: ")
    honest = {"span": "Ground and first floor glazing is cleaned every month.", "kind": "factual", "cited_ids": [1],
              "verdict": "supported", "evidence_quote": "ground and first floor glazing every month", "reason": None}
    p2 = Scripted([honest])
    claims2, _, _ = M.check_with_spec(cc.CLAIMCHECK_SPEC_V4, "Ground and first floor glazing is cleaned every month. [E-1]",
                                      {1: PASSAGE}, [1], NoBudget(), p2)
    assert not cc.blocking(claims2)


EXPECTED_V2_SHA = "cdfda5647c84a8b006d73920ab334cd83e627a42cdd4b68c70705320bf84299a"
