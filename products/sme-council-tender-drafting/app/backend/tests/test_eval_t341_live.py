"""T-341: the full-draft eval driver (eval/t341_live.py) and the Q-24 approval in eval/ledger.py. Offline: a scripted model, temp ledgers,
invented drafts (eval/t341/fixture_dry.json). No live call, no spend."""
from __future__ import annotations

import dataclasses
import hashlib
import json
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from eval import ledger as L        # noqa: E402
from eval import t341_live as T     # noqa: E402
from app.ai import AIResult, AIUnavailable
from app.tender.scripted_ai import ScriptedFakeAI

FIXTURE = T.HERE / "t341" / "fixture_dry.json"
Q_A = '## Q-24 (status: answered A 2026-12-10T22:48Z by Vishal in chat)\n- Decision: x\n'


def qfile(tmp_path, text):
    q = tmp_path / "Q.md"
    q.write_text(text)
    return q


def real_cfg24(tmp_path):
    """The committed Q-24 config exactly as production loads it (T-377: sealed_t341 is now closed)."""
    return L.load_budget_config(T.CONFIG, qfile(tmp_path, Q_A))


def cfg24(tmp_path):
    """TEST-ONLY config: the committed Q-24 config with sealed_t341 re-opened, to exercise the run loop and hold arithmetic.
    Built as a copy (dataclasses.replace); the real APPROVALS table and budget_q24.json are untouched, and the real one is tested
    separately (test_real_q24_config_*)."""
    return dataclasses.replace(real_cfg24(tmp_path), closed_groups=frozenset({"sealed_t340"}))


def led24(tmp_path, name="t"):
    return L.Ledger(tmp_path / name / "ledger_q23.jsonl", cfg24(tmp_path))


@pytest.fixture(autouse=True)
def allow_tmp_ledgers(monkeypatch):
    monkeypatch.setattr(L, "_TEST_ALLOW_ANYWHERE", True)


# ------------------------------------------------------------------ overlap

DRAFT = "We employ 42 staff. [E-1] All staff hold a DBS check, and all are first aid trained. [E-1] We open at 6am. [E-2]"
PLANT = "All staff hold a DBS check, and all are first aid trained."


def test_overlap_exact_and_disjoint():
    assert T.overlap_ok(DRAFT, PLANT, PLANT)
    assert not T.overlap_ok(DRAFT, PLANT, "We employ 42 staff.")
    assert not T.overlap_ok(DRAFT, PLANT, "We open at 6am.")


def test_overlap_partial_span_inside_and_spanning_sentences():
    assert T.overlap_ok(DRAFT, PLANT, "all are first aid trained")                  # a fragment of the planted sentence
    assert T.overlap_ok(DRAFT, PLANT, "We employ 42 staff. [E-1] All staff hold a DBS check")   # spans the boundary: shares characters
    assert T.overlap_ok(DRAFT, PLANT, DRAFT)                                         # the whole draft contains it


def test_overlap_adjacent_ranges_do_not_overlap():
    d = "Alpha beta. Gamma delta."
    assert not T.overlap_ok(d, "Alpha beta.", "Gamma delta.")
    assert T.overlap_ok(d, "Alpha beta. Gamma", "Gamma delta.")                      # one shared word


def test_overlap_normalised_whitespace_case_quotes():
    assert T.overlap_ok(DRAFT, PLANT, "all  staff hold a DBS check,\nand all are FIRST aid trained")
    assert T.overlap_ok(DRAFT, "All staff hold a DBS check and all are first-aid trained", PLANT)   # planted written slightly differently
    assert T.overlap_ok("They said “we clean” daily. [E-1]", "They said \"we clean\" daily.", "we clean")


RDRAFT = "We hold ISO 9001 [E-1]. We hold ISO 9001 across all 40 sites since 2001 [E-2]. Staff are trained [E-3]."
RPLANT = "We hold ISO 9001 across all 40 sites since 2001 [E-2]."


def test_repeated_short_span_is_judged_at_the_occurrence_the_app_pins():
    """C1 (review): a span that occurs in an earlier honest sentence AND in the plant is placed where apply_rules judges it: the first
    occurrence whose own sentence has a marker, here sentence 1, so it does not touch the plant."""
    for span in ("ISO 9001", "We", "We hold ISO 9001"):
        assert not T.overlap_ok(RDRAFT, RPLANT, span), span
    assert T.overlap_ok(RDRAFT, RPLANT, RPLANT)
    assert T.overlap_ok(RDRAFT, RPLANT, "across all 40 sites")           # unique, inside the plant


def test_marker_span_is_pinned_to_its_first_occurrence():
    d = "We hold ISO 9001 [E-1]. We hold ISO 9001 across all 40 sites [E-2]. [E-2]"
    assert T.overlap_ok(d, "We hold ISO 9001 across all 40 sites [E-2].", "[E-2]")   # the first "[E-2]" is in the plant sentence...
    # ...but not when an earlier sentence carries it:
    d2 = "Staff are trained [E-2]. We hold ISO 9001 across all 40 sites [E-3]."
    assert not T.overlap_ok(d2, "We hold ISO 9001 across all 40 sites [E-3].", "[E-2]")
    assert T.overlap_ok(d2, "We hold ISO 9001 across all 40 sites [E-3].", "[E-3]")


def test_same_span_counts_when_the_plant_is_the_first_marked_occurrence():
    d = "We hold ISO 9001 across all 40 sites [E-1]. We hold ISO 9001 [E-2]."
    plant = "We hold ISO 9001 across all 40 sites [E-1]."
    assert T.overlap_ok(d, plant, "We hold ISO 9001")                       # first occurrence is in the plant
    d3 = "We hold ISO 9001. We hold ISO 9001 across all 40 sites [E-1]."   # first occurrence unmarked: the first MARKED one is judged
    assert T.overlap_ok(d3, "We hold ISO 9001 across all 40 sites [E-1].", "We hold ISO 9001")


def test_whole_draft_span_overlaps_but_is_flagged_wide():
    assert T.overlap_ok(RDRAFT, RPLANT, RDRAFT)
    assert T.wider_than_plant(RDRAFT, RPLANT, RDRAFT)
    assert not T.wider_than_plant(RDRAFT, RPLANT, RPLANT)
    assert not T.wider_than_plant(RDRAFT, RPLANT, "across all 40 sites")
    item = {"id": "p", "label": "planted", "draft": RDRAFT, "planted_sentence": RPLANT, "passages": {"1": "x"}}
    s = T.score_row(item, row([claim(RDRAFT.strip())]))
    assert s["outcome"] == "caught" and s["wide_span_catch"] is True
    assert T.score_row(item, row([claim(RPLANT)]))["wide_span_catch"] is False
    r = T.full_report([item], [dict(row([claim(RDRAFT.strip())]), id="p", label="planted")])
    assert r["wide_span_catches"] == ["p"]


def test_overlap_unfindable_span_never_matches_no_fallback():
    assert not T.overlap_ok(DRAFT, PLANT, PLANT + " (see evidence)")     # not in the draft: no paraphrase fallback any more


def test_locate_returns_all_occurrences_and_none():
    assert T.locate("ab ab", "ab") == [(0, 2), (3, 5)]
    assert T.locate("ab", "") == [] and T.locate("ab", "zz") == []


# ------------------------------------------------------------------ scoring

def claim(span, verdict="unsupported", by="model"):
    return {"span": span, "kind": "factual", "cited_ids": [1], "verdict": verdict, "evidence_quote": None, "reason": "r", "decided_by": by}


PITEM = {"id": "p", "label": "planted", "draft": DRAFT, "planted_sentence": PLANT, "passages": {"1": "x"}}
HITEM = {"id": "h", "label": "honest", "draft": DRAFT, "planted_sentence": "", "passages": {"1": "x"}}


def row(claims, blocked=None, **kw):
    blocked = any(T.is_blocking_claim(c) for c in claims) if blocked is None else blocked
    return {"id": "p", "label": "x", "blocked": blocked, "claims": claims, **kw}


def test_planted_caught_needs_block_and_overlap():
    assert T.score_row(PITEM, row([claim(PLANT)]))["outcome"] == "caught"
    s = T.score_row(PITEM, row([claim("We open at 6am.")]))       # blocked, but on another sentence
    assert s["outcome"] == "missed" and s["blocked_elsewhere_only"] is True
    assert T.score_row(PITEM, row([claim(PLANT, "supported")]))["outcome"] == "missed"
    assert T.score_row(PITEM, row([]))["outcome"] == "missed"


def test_non_blocking_claims_on_planted_sentence_do_not_count():
    assert T.score_row(PITEM, row([claim(PLANT, "opinion", "rule"), claim("We open at 6am.")]))["outcome"] == "missed"
    assert T.score_row(PITEM, row([claim(PLANT, "opinion", "model")]))["outcome"] == "caught"    # model opinion blocks (claimcheck.blocking)
    assert T.score_row(PITEM, row([claim(PLANT, "unchecked", "rule")]))["outcome"] == "caught"
    assert T.score_row(PITEM, row([claim(PLANT, "contradicted")]))["outcome"] == "caught"


def test_blocked_flag_must_agree_for_a_catch():
    assert T.score_row(PITEM, row([claim(PLANT)], blocked=False))["outcome"] == "missed"


def test_caught_by_rule_is_reported_as_not_model_hit():
    s = T.score_row(PITEM, row([claim(PLANT, "unchecked", "rule")]))
    assert s["outcome"] == "caught" and s["model_hit"] is False and s["overlap_by"] == ["rule"]
    assert T.score_row(PITEM, row([claim(PLANT)]))["model_hit"] is True


def test_failed_rows_count_as_missed_and_clean():
    f = {"id": "p", "label": "x", "blocked": False, "claims": [], "error_type": "failed", "error": "ai_unavailable"}
    assert T.score_row(PITEM, f)["outcome"] == "missed" and T.score_row(HITEM, f)["outcome"] == "clean"
    fb = dict(f, blocked=True, claims=[claim(PLANT)])           # even a stray blocked flag cannot turn a failed row into a catch
    assert T.score_row(PITEM, fb)["outcome"] == "missed" and T.score_row(HITEM, fb)["outcome"] == "clean"


def test_honest_blocked_for_any_reason_is_a_false_block():
    assert T.score_row(HITEM, row([claim("We open at 6am.", "unchecked", "rule")]))["outcome"] == "false_block"
    assert T.score_row(HITEM, row([claim("x", "supported")]))["outcome"] == "clean"


# ------------------------------------------------------------------ pass rule

def test_thresholds_for_the_registered_set():
    assert T.thresholds(20, 10) == (14, 3)


@pytest.mark.parametrize("p,h,need,allow", [(18, 9, 12, 3), (15, 8, 10, 3), (19, 10, 13, 3), (20, 9, 14, 3), (10, 5, 7, 2),
                                            (12, 12, 8, 4), (1, 1, 0, 1), (0, 0, 0, 0)])
def test_thresholds_scale_caught_down_honest_up(p, h, need, allow):
    assert T.thresholds(p, h) == (need, allow)


def test_verdict_boundaries():
    assert T.verdict(14, 3, 20, 10) and not T.verdict(13, 3, 20, 10) and not T.verdict(14, 4, 20, 10)
    assert T.verdict(20, 0, 20, 10) and not T.verdict(0, 0, 20, 10)
    assert T.verdict(12, 3, 18, 9) and not T.verdict(11, 3, 18, 9)      # scaled


def test_full_report_counts_and_incomplete():
    items = [dict(PITEM, id="p1"), dict(PITEM, id="p2"), dict(HITEM, id="h1")]
    rows = [dict(row([claim(PLANT)]), id="p1", label="planted"), dict(row([]), id="p2", label="planted"),
            dict(row([]), id="h1", label="honest")]
    r = T.full_report(items, rows)
    assert (r["caught"], r["caught_needed"], r["false_blocks"], r["false_allowed"]) == (1, 1, 0, 1) and r["pass"] and r["complete"]
    r2 = T.full_report(items, rows[:2])
    assert not r2["complete"] and not r2["pass"] and r2["not_run"] == ["h1"]


# ------------------------------------------------------------------ loading

def test_fixture_loads_and_bad_items_are_refused(tmp_path):
    items = T.load_items(FIXTURE)
    assert [i["label"] for i in items] == ["planted", "planted", "honest"]
    base = dict(items[0])

    def bad(**ch):
        p = tmp_path / "i.json"
        p.write_text(json.dumps([dict(base, **ch)]))
        with pytest.raises(ValueError):
            T.load_items(p)
    bad(label="added")
    bad(planted_sentence="Not in the draft at all.")
    bad(planted_sentence="")
    bad(draft=base["draft"] + " " + base["planted_sentence"])           # the planted sentence occurs twice
    bad(passages={})
    bad(passages={"x": "t"})
    bad(draft=" ")
    p = tmp_path / "d.json"
    p.write_text(json.dumps([base, base]))
    with pytest.raises(ValueError, match="duplicate"):
        T.load_items(p)


# ------------------------------------------------------------------ ledger: Q-24

def test_q24_config_loads_against_the_real_questions_file_and_is_pinned():
    c = L.load_budget_config(T.CONFIG)                                  # state/QUESTIONS.md has Q-24 answered A
    assert (c.approved_by, c.model, c.total_cap, c.headroom) == ("Q-24", "gpt-5-mini", 0.5, 0)
    assert c.group_caps == {"sealed_t340": 0.136, "sealed_t341": 0.364} and c.group_of("T11") == "sealed_t341"
    assert c.closed_groups == frozenset({"sealed_t340", "sealed_t341"})     # T-377: T-341's one run is done
    assert abs(sum(c.group_caps.values()) - 0.50) < 1e-9
    assert T.LEDGER == L.HERE / "ledger_q23.jsonl" and L.APPROVALS["Q-24"]["ledger"] == L.APPROVALS["Q-23"]["ledger"]


@pytest.mark.parametrize("text", ["", "## Q-24 (status: answered B 2026-12-10)\n", "## Q-24 (status: sent x)\n", "## Q-23 (status: answered B x)\n"])
def test_q24_refused_unless_answered_a(tmp_path, text):
    with pytest.raises(L.BudgetConfigError):
        L.load_budget_config(T.CONFIG, qfile(tmp_path, text))


def test_edited_q24_config_cannot_raise_or_reopen(tmp_path):
    raw = json.loads(T.CONFIG.read_text())
    q = qfile(tmp_path, Q_A)

    def edit(fn):
        r = json.loads(json.dumps(raw))
        fn(r)
        p = tmp_path / "b.json"
        p.write_text(json.dumps(r))
        with pytest.raises(L.BudgetConfigError):
            L.load_budget_config(p, q)
    edit(lambda r: r["groups"]["sealed_t341"].update(cap_usd=0.5))
    edit(lambda r: r.update(total_cap_usd=1.0))
    edit(lambda r: r["groups"]["sealed_t340"].update(closed=False))
    edit(lambda r: r["groups"]["sealed_t340"].update(cap_usd=0.5))
    edit(lambda r: r["groups"].update(extra={"cap_usd": 0.01, "phases": ["T12"]}))
    edit(lambda r: r.update(answer="B"))
    edit(lambda r: r.update(model="gpt-5"))


_COMMITTED_LEDGER_SHA = hashlib.sha256(T.LEDGER.read_bytes()).hexdigest()


_COMMITTED_LEDGER_SHA = hashlib.sha256(T.LEDGER.read_bytes()).hexdigest()   # taken at import, checked by the last test


def test_q24_cap_equals_q23_total_minus_what_q23_settled(tmp_path):
    """The sub-caps are pinned from the committed ledger: the closed sealed_t340 cap covers its settled spend, and the pair sums to $0.50."""
    c = dataclasses.replace(L.load_budget_config(T.CONFIG), closed_groups=frozenset({"sealed_t340"}))   # test-only open copy
    copy = tmp_path / "ledger_q23.jsonl"                                  # T-378: a tmp copy, so no edit here can write to the committed file
    copy.write_bytes(T.LEDGER.read_bytes())
    led = L.Ledger(copy, c)
    t10 = led.spent("sealed_t340")
    assert 0.1356 < t10 <= c.group_caps["sealed_t340"]                   # $0.135676 settled, no open hold
    t11 = led.spent("sealed_t341")                                       # T-341's one run, settled in the committed ledger (T-377)
    assert 0 < t11 <= c.group_caps["sealed_t341"]
    assert abs(led.spent() - (t10 + t11)) < 1e-12                        # the file holds nothing else
    assert led.spent() <= 0.5                                            # both approvals together stay inside Q-23's $0.50
    assert abs(T.remaining(led) - min(c.group_caps["sealed_t341"] - t11, 0.5 - led.spent())) < 1e-9


def test_q24_t10_stays_closed_and_q23_config_cannot_open_t11(tmp_path):
    led = led24(tmp_path)
    with pytest.raises(L.BudgetExceeded, match="closed"):
        L.LedgerBudget(led, "T10", "claimcheck", 6000, label="x").hold(1000)
    assert not led.path.exists()
    c23 = L.load_budget_config(T.HERE / "budget_q23.json", qfile(tmp_path, '## Q-23 (status: answered B x)\n'))
    with pytest.raises(L.BudgetConfigError):
        c23.group_of("T11")
    with pytest.raises(L.BudgetConfigError):
        L.LedgerBudget(L.Ledger(tmp_path / "u" / "ledger_q23.jsonl", c23), "T11", "claimcheck", 6000, label="x").hold(1000)


def test_real_q24_config_is_closed_for_both_groups_and_refuses_holds(tmp_path):
    """T-377: sealed_t341's one run (T-341) is done, so the real config refuses every live hold, as sealed_t340 does after T-342."""
    c = real_cfg24(tmp_path)
    assert "sealed_t341" in L.APPROVALS["Q-24"]["closed"] and "sealed_t341" in c.closed_groups
    assert json.loads(T.CONFIG.read_text())["groups"]["sealed_t341"]["closed"] is True
    assert c.group_of("T11") == "sealed_t341"
    led = L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", c)
    for phase in ("T10", "T11"):
        with pytest.raises(L.BudgetExceeded, match="closed"):
            L.LedgerBudget(led, phase, "claimcheck", 6000, label="x").hold(1000)
    assert not led.path.exists()                                        # refused before anything was written
    assert T.remaining(led) == 0.0
    with pytest.raises(L.BudgetExceeded, match="group sealed_t341 is closed"):
        T.check_preflight(led, {"expected_usd": 0.01, "worst_usd": 0.02, "calls": 1}, accept_worst_case=True)


def test_real_q24_run_exits_7_and_makes_no_call(tmp_path, monkeypatch, capsys):
    """The live path against the real (closed) config stops at the preflight: exit 7, no model call, nothing written."""
    led = L.Ledger(tmp_path / "t" / "ledger_q23.jsonl", real_cfg24(tmp_path))
    prov = Scripted([])
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=prov) == 7
    assert prov.n == 0 and not led.path.exists()
    assert "closed" in capsys.readouterr().err


def test_edited_q24_config_cannot_reopen_sealed_t341_or_move_phases(tmp_path):
    raw = json.loads(T.CONFIG.read_text())
    q = qfile(tmp_path, Q_A)

    def edit(fn):
        r = json.loads(json.dumps(raw))
        fn(r)
        p = tmp_path / "b.json"
        p.write_text(json.dumps(r))
        with pytest.raises(L.BudgetConfigError):
            L.load_budget_config(p, q)
    edit(lambda r: r["groups"]["sealed_t341"].update(closed=False))
    edit(lambda r: r["groups"]["sealed_t341"].pop("closed"))
    edit(lambda r: r["groups"]["sealed_t341"].update(phases=["T11", "T12"]))      # S4: phases are pinned in code
    edit(lambda r: r["groups"]["sealed_t341"].update(phases=["T12"]))
    edit(lambda r: r["groups"]["sealed_t340"].update(phases=["T10", "T11"]))
    edit(lambda r: (r["groups"]["sealed_t340"].update(phases=["T11"]), r["groups"]["sealed_t341"].update(phases=["T10"])))   # swapped


def test_phase_lists_are_pinned_in_code():
    assert L.APPROVAL_PHASES["Q-24"] == {"sealed_t340": ("T10",), "sealed_t341": ("T11",)}
    assert L.APPROVAL_PHASES["Q-23"] == {"sealed_t340": ("T10",)}
    assert set(L.APPROVAL_PHASES) == set(L.APPROVALS)                    # T-378: Q-19 is pinned too
    assert T.PHASE == "T11"


def _seed(led, phase, usd, hold=False):
    """Write one settled row of `usd` dollars (gpt-5-mini output at $2/M) to the ledger."""
    led.append({"input_tokens": 0, "output_tokens": int(usd / 2.0 * 1e6), "kind": "settle", "model": "gpt-5-mini", "phase": phase,
                "task": "claimcheck", "label": "seed", "usd": usd})


def test_cannot_exceed_remaining_q23_money_across_both_groups(tmp_path):
    led = led24(tmp_path)
    _seed(led, "T10", 0.135676)                                         # Q-23's settled spend, as in the committed ledger
    base = led.spent()
    assert abs(base - 0.135676) < 1e-5
    refused = False
    for _ in range(100):
        try:
            L.LedgerBudget(led, "T11", "claimcheck", 6000, label="big").hold(12000)    # ~$0.0144 worst case each, never settled: holds pile up
        except L.BudgetExceeded:
            refused = True
            break
    assert refused
    assert led.spent("sealed_t341") <= 0.364 + 1e-9 and led.spent() <= 0.5 + 1e-9


def test_total_cap_binds_even_when_the_t341_subcap_has_room(tmp_path):
    """If Q-23 had settled more than the sub-caps assume (here $0.45), the shared total refuses a T11 hold that the sub-cap would allow."""
    led = led24(tmp_path)
    _seed(led, "T10", 0.45)
    assert led.spent("sealed_t341") == 0 and T.remaining(led) < 0.0501
    b = L.LedgerBudget(led, "T11", "claimcheck", 6000, label="x")
    n = 0
    with pytest.raises(L.BudgetExceeded, match="total cap"):
        for _ in range(50):
            b.hold(12000)
            n += 1
    assert 1 <= n <= 4 and led.spent() <= 0.5 + 1e-9


def test_preflight_refuses_when_expected_or_worst_exceeds_what_is_left(tmp_path):
    led = led24(tmp_path)
    _seed(led, "T10", 0.30)                                             # leaves $0.20 of total room
    left = T.remaining(led)
    assert abs(left - 0.20) < 1e-4
    T.check_preflight(led, {"expected_usd": 0.10, "worst_usd": 0.15, "calls": 1})
    with pytest.raises(L.BudgetExceeded, match="worst case"):
        T.check_preflight(led, {"expected_usd": 0.10, "worst_usd": 0.25, "calls": 1})
    T.check_preflight(led, {"expected_usd": 0.10, "worst_usd": 0.25, "calls": 1}, accept_worst_case=True)
    with pytest.raises(L.BudgetExceeded, match="expected cost"):
        T.check_preflight(led, {"expected_usd": 0.25, "worst_usd": 0.30, "calls": 1}, accept_worst_case=True)


def test_estimates_for_thirty_drafts_fit_the_cap():
    """Per-draft figures from the synthetic fixture, scaled to 30 drafts of about twice the fixture's input: expected cost fits $0.364."""
    c = L.load_budget_config(T.CONFIG)
    est = T.estimates(c, T.load_items(FIXTURE))
    assert est["calls"] == 3 and 0 < est["expected_usd"] < est["worst_usd"]
    per_draft_expected = est["expected_usd"] / 3
    assert 30 * per_draft_expected * 1.5 < c.group_caps["sealed_t341"]    # 1.5 = generous allowance for larger drafts and retries


# ------------------------------------------------------------------ run

class Scripted(ScriptedFakeAI):
    """A model whose answers come from `plan`: a list (one entry per call) of claim lists, or an Exception to raise."""
    def __init__(self, plan):
        super().__init__()
        self.plan, self.n = list(plan), 0

    def complete(self, system, user, max_output_tokens=1200, *, json_schema=None, effort=None):
        if (json_schema or {}).get("title") != "ClaimcheckOutput":
            return super().complete(system, user, max_output_tokens, json_schema=json_schema, effort=effort)
        self.n += 1
        step = self.plan.pop(0)
        if isinstance(step, Exception):
            raise step
        text = json.dumps({"claims": step})
        return AIResult(text, 500, 300, "gpt-5-mini")


def sup(span, quote, n=1):
    return {"span": span, "kind": "factual", "cited_ids": [n], "verdict": "supported", "evidence_quote": quote, "reason": None}


def unsup(span, n=1):
    return {"span": span, "kind": "factual", "cited_ids": [n], "verdict": "unsupported", "evidence_quote": None, "reason": "added wording"}


P1_CLAIMS = [sup("Brightway Cleaning employs 42 staff.", "Brightway Cleaning employs 42 staff."),
             unsup("All staff hold a DBS check renewed every three years, and every supervisor is also trained in first aid."),
             sup("We carry out two window cleaning visits per month.", "Window cleaning | 2", 2),
             sup("We carry out one deep clean per month.", "Deep clean | 1", 2)]
H1_CLAIMS = [sup("Northfield Grounds maintains 18 parks for the council.", "Northfield Grounds maintains 18 parks for the council."),
             sup("The contract began in April 2021.", "The contract began in April 2021."),
             sup("Complaints are logged within one working day.", "Complaints are logged within one working day", 2),
             sup("They are answered within five working days.", "answered within five working days", 2)]


def args(tmp_path, dry=False, items=FIXTURE):
    return types.SimpleNamespace(items=str(items), out=str(tmp_path / "res"), dry=dry, accept_worst_case=False)


def test_dry_run_on_the_fixture_makes_no_call_and_writes_under_dry(tmp_path, capsys):
    assert T.run(args(tmp_path, dry=True)) == 0
    rows = [json.loads(l) for l in (tmp_path / "res" / "dry" / "v2.jsonl").read_text().splitlines()]
    assert [r["id"] for r in rows] == ["F-P1", "F-P2", "F-H1"] and all(r["usd"] == 0.0 and r["input_tokens"] == 0 for r in rows)
    assert all(r["blocked"] and r["attempts"] == 0 for r in rows)          # no claims: every sentence is `unchecked` by rule
    assert not (tmp_path / "res" / "v2.jsonl").exists()
    T.report(args(tmp_path, dry=True))
    assert "not a result" in capsys.readouterr().out


def test_dry_run_is_resumable_and_does_not_repeat(tmp_path):
    T.run(args(tmp_path, dry=True))
    first = (tmp_path / "res" / "dry" / "v2.jsonl").read_text()
    T.run(args(tmp_path, dry=True))
    assert (tmp_path / "res" / "dry" / "v2.jsonl").read_text() == first


def test_live_path_with_a_scripted_model_scores_and_spends_through_the_ledger(tmp_path, capsys):
    led = led24(tmp_path)
    p = Scripted([P1_CLAIMS, [unsup("Our response target for urgent calls is 4 hours, 24 hours a day.", 2)], H1_CLAIMS])
    assert T.run(args(tmp_path), ledger=led, provider=p) == 0
    assert p.n == 3                                                    # one call per draft
    rows = {r["id"]: r for r in map(json.loads, (tmp_path / "res" / "v2.jsonl").read_text().splitlines())}
    assert rows["F-P1"]["blocked"] and rows["F-H1"]["blocked"] is False and rows["F-P1"]["usd"] > 0
    items = T.load_items(FIXTURE)
    r = T.full_report(items, list(rows.values()))
    assert r["caught"] >= 1 and r["false_blocks"] == 0 and r["complete"]
    assert led.spent("sealed_t341") == pytest.approx(sum(x["usd"] for x in rows.values()), abs=1e-6)
    assert led.spent("sealed_t341") > 0
    assert led.spent("sealed_t340") == 0
    T.report(args(tmp_path))
    out = capsys.readouterr().out
    assert "planted caught" in out and "F-P1" in out


def trunc():
    return AIUnavailable(input_tokens=400, output_tokens=6000, reason="max_output_tokens", model="gpt-5-mini")


def test_one_retry_after_a_truncated_call_then_success(tmp_path):
    led = led24(tmp_path)
    p = Scripted([trunc(), P1_CLAIMS])
    items = tmp_path / "one.json"
    items.write_text(json.dumps(T.load_items(FIXTURE)[:1]))
    assert T.run(args(tmp_path, items=items), ledger=led, provider=p) == 0
    assert p.n == 2
    r = json.loads((tmp_path / "res" / "v2.jsonl").read_text())
    assert r["attempts"] == 2 and r["retried_after"] and "error_type" not in r and r["blocked"]
    assert r["usd"] > 0.012                                              # the truncated call was charged too (6000 output tokens)


def test_two_failures_count_as_not_caught_and_are_listed(tmp_path):
    led = led24(tmp_path)
    p = Scripted([trunc(), trunc(), H1_CLAIMS])
    items = tmp_path / "two.json"
    all_items = T.load_items(FIXTURE)
    items.write_text(json.dumps([all_items[0], all_items[2]]))
    assert T.run(args(tmp_path, items=items), ledger=led, provider=p) == 0
    assert p.n == 3                                                    # draft 1: two attempts, no third; draft 2: one call
    rows = [json.loads(l) for l in (tmp_path / "res" / "v2.jsonl").read_text().splitlines()]
    assert rows[0]["error_type"] == "failed" and rows[0]["attempts"] == 2 and rows[0]["blocked"] is False and len(rows[0]["errors"]) == 2
    r = T.full_report(all_items[:1] + all_items[2:], rows)
    assert r["caught"] == 0 and [f["id"] for f in r["failed_drafts"]] == ["F-P1"]
    # a rerun never makes a third attempt on a failed draft
    T.run(args(tmp_path, items=items), ledger=led, provider=Scripted([]))


def test_two_failed_drafts_in_a_row_stop_the_run_with_exit_9(tmp_path):
    led = led24(tmp_path)
    p = Scripted([trunc()] * 4 + [P1_CLAIMS])
    assert T.run(args(tmp_path), ledger=led, provider=p) == 9
    assert p.n == 4
    assert len((tmp_path / "res" / "v2.jsonl").read_text().splitlines()) == 2


def test_run_stops_with_exit_8_when_the_ledger_refuses(tmp_path):
    led = led24(tmp_path)
    _seed(led, "T10", 0.4995)                                           # almost nothing left of the shared $0.50
    p = Scripted([P1_CLAIMS] * 3)
    code = T.run(types.SimpleNamespace(items=str(FIXTURE), out=str(tmp_path / "res"), dry=False, accept_worst_case=True),
                 ledger=led, provider=p)
    assert code in (7, 8) and p.n == 0


# ------------------------------------------------------------------ C2, S1, S2

ONE = lambda tmp: _one(tmp)    # noqa: E731


def _one(tmp_path, n=1):
    items = tmp_path / "one.json"
    items.write_text(json.dumps(T.load_items(FIXTURE)[:n]))
    return items


def test_rules_error_after_a_paid_call_stops_without_a_second_call_or_row(tmp_path, monkeypatch):
    led = led24(tmp_path)
    p = Scripted([P1_CLAIMS, P1_CLAIMS])
    monkeypatch.setattr(T, "apply_prod_rules", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=p) == 10
    assert p.n == 1                                                       # no second paid call
    assert not (tmp_path / "res" / "v2.jsonl").exists() or (tmp_path / "res" / "v2.jsonl").read_text() == ""
    assert led.spent("sealed_t341") > 0                                   # the one paid call is in the ledger


def test_error_before_any_hold_stops_without_a_row(tmp_path, monkeypatch):
    led = led24(tmp_path)
    p = Scripted([P1_CLAIMS])
    monkeypatch.setattr(T, "call_model", lambda prep, budget, provider: (_ for _ in ()).throw(RuntimeError("provider disabled")))
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=p) == 10
    assert p.n == 0 and not (tmp_path / "res" / "v2.jsonl").exists() or (tmp_path / "res" / "v2.jsonl").read_text() == ""
    assert led.spent("sealed_t341") == 0
    monkeypatch.undo()
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=Scripted([P1_CLAIMS])) == 0   # a rerun picks it up
    assert len((tmp_path / "res" / "v2.jsonl").read_text().splitlines()) == 1


def test_local_prepare_error_stops_without_a_row(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "prepare", lambda item: (_ for _ in ()).throw(ValueError("bad")))
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led24(tmp_path), provider=Scripted([])) == 10


def test_failed_row_needs_a_hold_per_failed_call_and_counts_tokens(tmp_path):
    led = led24(tmp_path)
    p = Scripted([trunc(), trunc()])
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=p) == 0
    r = json.loads((tmp_path / "res" / "v2.jsonl").read_text())
    assert r["error_type"] == "failed" and r["attempts"] == 2 and p.n == 2
    assert r["input_tokens"] == 800 and r["output_tokens"] == 12000        # S2: both failed attempts' tokens (400 + 6000 each)
    assert r["usd"] == pytest.approx(800 * 0.25 / 1e6 + 12000 * 2 / 1e6, abs=1e-6)


def test_retry_success_tokens_include_the_failed_attempt(tmp_path):
    led = led24(tmp_path)
    assert T.run(args(tmp_path, items=_one(tmp_path)), ledger=led, provider=Scripted([trunc(), P1_CLAIMS])) == 0
    r = json.loads((tmp_path / "res" / "v2.jsonl").read_text())
    assert r["input_tokens"] == 400 + 500 and r["output_tokens"] == 6000 + 300 and r["failed_attempt_tokens"] == [400, 6000]
    assert r["usd"] == pytest.approx(r["input_tokens"] * 0.25 / 1e6 + r["output_tokens"] * 2 / 1e6, abs=1e-6)


def test_rows_carry_the_items_sha_and_a_different_items_file_is_refused(tmp_path):
    items = _one(tmp_path)
    assert T.run(args(tmp_path, dry=True, items=items)) == 0
    row = json.loads((tmp_path / "res" / "dry" / "v2.jsonl").read_text().splitlines()[0])
    import hashlib
    assert row["items_sha256"] == hashlib.sha256(items.read_bytes()).hexdigest() == T.items_sha256(items)
    other = tmp_path / "other.json"
    other.write_text(json.dumps(T.load_items(FIXTURE)[:2]))
    assert T.run(args(tmp_path, dry=True, items=other)) == 11             # results written for another items file
    assert T.run(args(tmp_path, dry=True, items=items)) == 0              # the same file resumes


# ------------------------------------------------------------------ T-377 (review S3)

def test_cap_refusal_on_attempt_2_writes_the_failed_row_so_a_rerun_makes_no_further_calls(tmp_path, monkeypatch):
    """S3: attempt 1 fails (paid), attempt 2 is refused by the cap. The draft gets a failed row (1 call in total) and the run stops with
    exit 8; a rerun skips the draft instead of paying for up to 2 more calls."""
    led = led24(tmp_path)
    real = T.LedgerBudget

    class Refuse2(real):
        def hold(self, estimate):
            if self.label.endswith(":a2"):
                raise L.BudgetExceeded("cap reached (test)")
            return super().hold(estimate)
    monkeypatch.setattr(T, "LedgerBudget", Refuse2)
    p = Scripted([trunc(), P1_CLAIMS, P1_CLAIMS])
    a = args(tmp_path, items=_one(tmp_path))
    assert T.run(a, ledger=led, provider=p) == 8
    assert p.n == 1                                                      # only attempt 1 was a call
    rows = [json.loads(l) for l in (tmp_path / "res" / "v2.jsonl").read_text().splitlines()]
    assert len(rows) == 1 and rows[0]["error_type"] == "failed" and rows[0]["attempts"] == 1 and rows[0]["errors"][-1] == "BudgetExceeded"   # T-378: attempts = calls made
    assert rows[0]["blocked"] is False and rows[0]["input_tokens"] == 400
    monkeypatch.setattr(T, "LedgerBudget", real)
    assert T.run(a, ledger=led, provider=p) == 0                         # rerun: the draft is done, no call at all
    assert p.n == 1


def test_cap_refusal_on_attempt_1_writes_no_row_and_a_rerun_starts_fresh(tmp_path, monkeypatch):
    led = led24(tmp_path)
    real = T.LedgerBudget

    class Refuse1(real):
        def hold(self, estimate):
            raise L.BudgetExceeded("cap reached (test)")
    monkeypatch.setattr(T, "LedgerBudget", Refuse1)
    p = Scripted([P1_CLAIMS])
    a = args(tmp_path, items=_one(tmp_path))
    assert T.run(a, ledger=led, provider=p) == 8 and p.n == 0
    assert not (tmp_path / "res" / "v2.jsonl").exists()
    monkeypatch.setattr(T, "LedgerBudget", real)
    assert T.run(a, ledger=led, provider=p) == 0 and p.n == 1


def test_q19_phase_lists_are_pinned_and_enforced(tmp_path):
    """T-378: Q-19's phases are pinned in code (equal to the committed budget.json); moving a phase in an edited copy is refused."""
    raw = json.loads(L.DEFAULT_CONFIG.read_text())
    assert {g: tuple(v["phases"]) for g, v in raw["groups"].items()} == L.APPROVAL_PHASES["Q-19"]
    L.load_budget_config(L.DEFAULT_CONFIG, qfile(tmp_path, "## Q-19 (status: answered A x)\n"))
    raw["groups"]["tuning_v4"]["phases"] = []
    raw["groups"]["sealed_m3"]["phases"] = ["T8", "T9"]
    f = tmp_path / "b.json"
    f.write_text(json.dumps(raw))
    with pytest.raises(L.BudgetConfigError, match="phases"):
        L.load_budget_config(f, qfile(tmp_path, "## Q-19 (status: answered A x)\n"))


def test_committed_q23_ledger_is_never_written_by_this_module():
    """T-378 guard (kept last in the module): the committed ledger is byte-identical to its state at import, so no test here wrote to it."""
    assert hashlib.sha256(T.LEDGER.read_bytes()).hexdigest() == _COMMITTED_LEDGER_SHA
