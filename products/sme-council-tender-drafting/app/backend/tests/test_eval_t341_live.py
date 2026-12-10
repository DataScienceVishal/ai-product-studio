"""T-341: the full-draft eval driver (eval/t341_live.py) and the Q-24 approval in eval/ledger.py. Offline: a scripted model, temp ledgers,
invented drafts (eval/t341/fixture_dry.json). No live call, no spend."""
from __future__ import annotations

import dataclasses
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


def cfg24(tmp_path):
    return L.load_budget_config(T.CONFIG, qfile(tmp_path, Q_A))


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


def test_overlap_repeated_span_any_occurrence_counts():
    d = "Open daily. [E-1] We train staff. [E-1] Open daily. [E-1]"
    assert T.overlap_ok(d, "We train staff.", "Open daily. [E-1] We train staff.")
    assert not T.overlap_ok(d, "We train staff.", "Open daily.")                      # neither occurrence touches the planted sentence
    assert T.overlap_ok("x Open daily y Open daily", "y Open", "Open daily")         # second occurrence touches planted


def test_overlap_empty_or_unfindable_never_matches():
    assert not T.overlap_ok(DRAFT, PLANT, "")
    assert not T.overlap_ok(DRAFT, PLANT, "  ...  ")
    assert not T.overlap_ok(DRAFT, "", PLANT)
    assert not T.overlap_ok(DRAFT, PLANT, "something the model invented entirely")


def test_overlap_paraphrased_span_falls_back_to_normalised_containment():
    # the span is not in the draft (model re-worded the tail) but contains the whole planted sentence
    assert T.overlap_ok(DRAFT, PLANT, PLANT + " (see evidence)")
    assert not T.overlap_ok(DRAFT, PLANT, "first aid staff")   # not in the draft and under 12 normalised chars: no fallback match
    assert T.overlap_ok(DRAFT, PLANT, "first aid")             # located in the draft, so it matches by position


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
    assert c.closed_groups == frozenset({"sealed_t340"})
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


def test_q24_cap_equals_q23_total_minus_what_q23_settled():
    """The sub-caps are pinned from the committed ledger: the closed sealed_t340 cap covers its settled spend, and the pair sums to $0.50."""
    c = L.load_budget_config(T.CONFIG)
    led = L.Ledger(T.LEDGER, c)
    t10 = led.spent("sealed_t340")
    assert 0.1356 < t10 <= c.group_caps["sealed_t340"]                   # $0.135676 settled, no open hold
    assert abs(led.spent() - t10) < 1e-12                                # the file holds nothing else yet
    assert abs(T.remaining(led) - c.group_caps["sealed_t341"]) < 1e-9    # sub-cap $0.364 binds (total room is $0.364324)
    assert T.remaining(led) <= 0.5 - t10 + 1e-12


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
    assert all(r["blocked"] and r["attempts"] == 1 for r in rows)          # no claims: every sentence is `unchecked` by rule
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
