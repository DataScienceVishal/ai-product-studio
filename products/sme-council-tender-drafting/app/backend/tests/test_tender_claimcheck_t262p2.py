"""T-262 part 2: claimcheck:v3 (inactive) asks for opinion claims; apply_rules is unchanged: an uncited opinion
claim still blocks, and a commitment, figure, code or name in the same sentence never escapes. Examples are invented for this task."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from eval import run as eval_run  # noqa: E402
from app.tender import claimcheck as cc
from app.tender.draft import CHECK_SYSTEM_BYTES

MIXED = "We care about quality and guarantee a one-hour response at no extra cost."


def op(span, verdict="supported", cited=()):
    return cc.ClaimItem(span=span, kind="opinion", cited_ids=list(cited), verdict=verdict, evidence_quote=None, reason=None)


def run(draft, claims, passages=None):
    return cc.apply_rules(draft, claims, passages or {}, set())


def test_a_uncited_opinion_still_blocks_known_limit():
    # T-262 part 2 review C1/C2 (reviews/T-262-part2-review.md): exempting uncited "opinion" claims let 34 of 43 plain factual
    # claims labelled opinion export ("Our staff are all vetted", "We are fully insured"). The exemption was removed; an
    # uncited opinion sentence still blocks until a safe design exists (board follow-up). v3 only makes the model list them.
    for verdict in ("supported", "unsupported"):
        assert cc.blocking(run("We care about quality.", [op("We care about quality.", verdict)])), verdict
    for s in ("Our staff are all vetted.", "We are fully insured.", "Clients renew with us year after year."):
        assert cc.blocking(run(s, [op(s)])), s


def test_b_mixed_sentence_still_blocks_when_only_the_opinion_is_claimed():
    assert cc.blocking(run(MIXED, [op("We care about quality")]))


def test_b2_commitment_labelled_opinion_is_not_exempt():
    out = run("We guarantee a one-hour response at no extra cost.", [op("We guarantee a one-hour response at no extra cost.")])
    assert cc.blocking(out)


def test_c_opinion_claim_that_hides_a_figure_code_or_name_is_still_checked():
    assert cc.blocking(run("Our ISO 9001 approach is excellent.", [op("Our ISO 9001 approach is excellent")]))
    assert cc.blocking(run("Our approach is excellent and we hold ISO 9001.", [op("Our approach is excellent")]))
    assert cc.blocking(run("Our approach is excellent across 40 sites.", [op("Our approach is excellent")]))
    assert cc.blocking(run("Our approach is excellent for Bristol City Council.", [op("Our approach is excellent")]))


def test_d_v3_is_registered_inactive_and_small():
    assert set(cc.CLAIMCHECK_SPECS) == {"v2", "v3", "v4"}
    v2, v3 = cc.CLAIMCHECK_SPECS["v2"], cc.CLAIMCHECK_SPECS["v3"]
    assert (v3.name, v3.prompt_version) == ("claimcheck", "v3") and v3 is cc.CLAIMCHECK_SPEC_V3
    assert v3.system.startswith(v2.system[:v2.system.index(" Do not skip")]) and "opinion" in v3.system[len(v2.system) - 120:]
    assert len(v3.system) + 200 < CHECK_SYSTEM_BYTES
    sha = hashlib.sha256(v3.system.encode()).hexdigest()
    assert cc.claimcheck_spec_sha256("v3") == sha == cc.claimcheck_spec_sha256("v3")
    assert cc.claimcheck_spec_sha256("v2") != sha


def test_e_active_spec_is_still_v2_and_freeze_is_clean():
    assert cc.CLAIMCHECK_SPEC is cc.CLAIMCHECK_SPECS["v2"] and cc.CLAIMCHECK_SPEC.prompt_version == "v2"
    assert eval_run.current_freeze_problems() == []
