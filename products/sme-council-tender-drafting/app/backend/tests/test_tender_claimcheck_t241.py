"""T-241: wider claim-checker cues (EVAL.md amendment 2026-11-30): more purpose verbs, mechanism/use cues, absolutes, and the
status/bus stemmer fix. Each family has positives (the passage lacks the cue's words: flagged) and negatives (the passage backs the
cue: not flagged)."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

flag = cc.added_purpose_missing

POSITIVE = [
    ("manage", "Hourly welfare checks continue during peaks to manage fatigue and welfare [E-18].", "Hourly lone-worker welfare checks to the duty manager."),
    ("avoid", "Consolidate alarm responses with tasking to avoid repeat journeys [E-18].", "Alarm response within 30 minutes of activation."),
    ("correct", "Supervisors re-inspect to correct defects promptly [E-1].", "Supervisors inspect each site weekly."),
    ("monitor", "Weekly meetings are held to monitor rectification progress [E-1].", "Weekly review meetings are held."),
    ("improve", "We survey staff to improve retention [E-1].", "We survey staff twice a year."),
    ("minimise", "We use rotas to minimise overtime [E-1].", "Rotas are published two weeks ahead."),
    ("so_as_to", "Rotas are fixed so as to avoid clashes [E-1].", "Rotas are fixed monthly."),
    ("aimed_at", "A programme aimed at lifting morale [E-1].", "A programme of weekly visits."),
    ("which_allows", "A job app which allows live reporting of issues [E-1].", "A job app is issued to every supervisor."),
    ("used_for", "The KPI dataset is used for reporting to the client [E-1].", "The KPI dataset holds audit score and complaints."),
    ("used_to", "Stock levels are used to plan reorders [E-1].", "Stock levels are counted weekly."),
    ("inform", "Relief data informs rota adjustments [E-1].", "Relief data lists the bank of relief staff."),
    ("linked_to", "Checkpoint logs are linked to follow-up actions [E-1].", "Checkpoint logs are kept for 12 months."),
    ("compiled", "A report is compiled monthly [E-1].", "Complaints are logged and acknowledged within 24 hours."),
]
NEGATIVE = [
    ("manage", "Hourly welfare checks continue during peaks to manage fatigue and welfare [E-18].", "Hourly welfare checks continue to manage fatigue and welfare."),
    ("avoid", "Tasking is consolidated to avoid repeat journeys [E-18].", "Alarm tasking is consolidated; this avoids repeat journeys."),
    ("monitor", "Weekly meetings are held to monitor rectification progress [E-1].", "Weekly meetings monitor rectification progress."),
    ("so_as_to", "Rotas are fixed so as to avoid clashes [E-1].", "Rotas are fixed so as to avoid clashes."),
    ("which_allows", "A job app which allows live reporting of issues [E-1].", "A job app allows live reporting of issues."),
    ("used_for", "The KPI dataset is used for reporting to the client [E-1].", "The KPI dataset is used for reporting to the client each month."),
    ("inform", "Relief data informs rota adjustments [E-1].", "Relief data informs rota changes."),
    ("linked_to", "Checkpoint logs are linked to follow-up actions [E-1].", "Checkpoint logs are linked to follow-up actions."),
    ("compiled", "A report is compiled monthly [E-1].", "A report is produced each month."),
    ("weak verb not flagged", "We promote operatives to support career progression [E-1].", "Operatives are promoted."),
    ("weak verb identify", "The manager reviews complaints to identify trends [E-1].", "The manager reviews complaints."),
]


@pytest.mark.parametrize("name,span,passage", POSITIVE, ids=[p[0] for p in POSITIVE])
def test_cue_with_no_support_in_the_passage_is_flagged(name, span, passage):
    assert flag(span, passage)


@pytest.mark.parametrize("name,span,passage", NEGATIVE, ids=[f"{i}-{n[0]}" for i, n in enumerate(NEGATIVE)])
def test_cue_backed_by_the_passage_is_not_flagged(name, span, passage):
    assert flag(span, passage) == []


def test_level_one_is_the_t239_list_only():
    assert flag("Relief data informs rota adjustments [E-1].", "Relief data lists staff.", level=1) == []
    assert flag("Relief data informs rota adjustments [E-1].", "Relief data lists staff.", level=2)


ABS_POS = [
    ("all", "Induction is delivered to all operatives and supervisors [E-8].", "Induction covers new starters on their first day."),
    ("all, no full count", "All operatives receive induction [E-8].", "| Induction (company, site, H&S) | 98 | 102 | 96% | on joining |"),
    ("every", "Every complaint is investigated [E-1].", "Complaints are logged and acknowledged."),
    ("always", "Supervisors always attend handover [E-1].", "Supervisors attend handover."),
    ("never", "We never use agency staff [E-1].", "We use a bank of relief staff."),
    ("no one", "No one works unscreened [E-13].", "A bank of vetted relief staff is available at 4 hours' notice."),
    ("never, only 'one' in passage", "We never use agency staff [E-1].", "We use one bank of relief staff."),
    ("none", "None of our officers are unlicensed [E-1].", "Officers hold front-line licences."),
    ("each", "Each site has a named supervisor [E-1].", "Supervisors are allocated by area."),
    ("no noun", "No post is left uncovered by screened staff [E-13].", "Relief bank of pre-vetted staff at 4 hours' notice."),
]
ABS_NEG = [
    ("all backed", "Induction is delivered to all operatives and supervisors [E-8].", "Induction: all operatives and supervisors complete it."),
    ("all as n of n", "All 16 security officers hold front-line licences [E-8].", "Front-line licences: 16 of 16 security officers."),
    ("all as 100%", "All operatives complete induction [E-8].", "Induction completion for operatives is 100% (102 of 102)."),
    ("every backed", "Every complaint is investigated [E-1].", "Every complaint is investigated within 5 days."),
    ("always backed", "Supervisors always attend handover [E-1].", "Supervisors always attend handover."),
    ("never backed", "We never use agency staff [E-1].", "We never use agency staff."),
    ("no one backed", "No one works unscreened [E-13].", "No one works unscreened."),
    ("no noun backed", "No post is left uncovered [E-13].", "No post is left uncovered; relief covers gaps."),
    ("quoted all ignored", 'The policy says "all staff must sign" and we follow it [E-1].', "We follow the policy."),
    ("at all times is not 'all'", "We are contactable at all times [E-1].", "Contactable at all times."),
    ("each January is a frequency", "We review each January [E-1].", "We review the system in January."),
    ("every 6 months is a frequency", "Plans are reviewed every 6 months [E-1].", "Plans are reviewed twice a year."),
    ("all other", "All other works are quoted separately [E-1].", "Other works are quoted separately."),
    ("table row all + n / n (review 2)", "All operatives and supervisors receive company, site and health-and-safety induction on joining [E-8].",
     "| Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining |"),
    ("L3 S09 sentence (review 2)", "Induction applies to all 102 operatives and 102 of 102 are recorded as complete [E-8].",
     "| Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining |"),
    ("slash count only", "All operatives complete induction [E-8].", "Induction: 102/102 on joining."),
    ("every six months", "Plans are reviewed every six months [E-1].", "Plans are reviewed every 6 months."),
    ("every two weeks", "Rotas are checked every two weeks [E-1].", "Rotas are checked fortnightly."),
    ("each three months", "Audits are held each three months [E-1].", "Audits are held quarterly."),
    ("never with 'one' elsewhere", "We never use agency staff [E-1].", "We never use agency staff."),
    ("zero digit backs no", "No complaints are outstanding [E-1].", "0 complaints outstanding."),
    ("after all", "After all, the rota is published [E-1].", "The rota is published."),
]


@pytest.mark.parametrize("name,span,passage", ABS_POS, ids=[p[0] for p in ABS_POS])
def test_absolute_not_in_the_passage_is_flagged(name, span, passage):
    assert flag(span, passage)


@pytest.mark.parametrize("name,span,passage", ABS_NEG, ids=[p[0] for p in ABS_NEG])
def test_absolute_backed_or_not_an_absolute_is_not_flagged(name, span, passage):
    assert flag(span, passage) == []


def test_absolute_equivalent_must_be_near_the_noun():
    far = "All visits are logged. " + "Filler words about nothing in particular. " * 8 + "Operatives complete induction."
    assert flag("Induction is delivered to all operatives [E-8].", far)


def test_absolute_in_an_uncited_passage_does_not_back_the_claim():
    out = cc.apply_rules("All operatives are screened [E-1].", [cc.ClaimItem(span="All operatives are screened [E-1].", kind="factual", cited_ids=[1],
                         verdict="supported", evidence_quote="Operatives are screened", reason=None)],
                         {1: "Operatives are screened before start."}, set())
    assert out[0].verdict == "unsupported"


@pytest.mark.parametrize("a,b", [("status", "statuses"), ("bus", "buses"), ("use", "uses"), ("class", "classes"), ("ensure", "ensures"),
                                 ("policy", "policies"), ("cause", "causes")])
def test_stemmer_joins_plural_and_singular(a, b):
    assert cc._stem(a) == cc._stem(b)


@pytest.mark.parametrize("w", ["status", "bus", "analysis", "campus"])
def test_stemmer_keeps_words_ending_in_s_whole(w):
    assert cc._stem(w) == w


def test_unchanged_claim_without_cues_is_untouched():
    assert flag("Our depot is at Kestrel Works [E-1].", "Our depot is at Kestrel Works.") == []


def test_full_count_slash_and_of_forms_are_read_from_the_raw_text():
    for ev in ("102 / 102 complete", "102/102 complete", "102 of 102 complete", "completion 100%"):
        assert cc._complete_marks(cc.match_tokens(ev) and [cc._stem(w) for w in cc.match_tokens(ev)], ev).count("all") == 1, ev
    assert "all" not in cc._complete_marks(["102", "of", "98"], "102 of 98")


def test_absolute_missing_is_linear():
    """Ratio test (4x input under 10x time, best of three), at level 2 on many matches and on a long span before the match."""
    import time

    def best(span):
        runs = []
        for _ in range(3):
            t0 = time.perf_counter()
            cc.added_purpose_missing(span, "Staff are screened.")
            runs.append(time.perf_counter() - t0)
        return min(runs)
    for make in (lambda n: "all staff " * n, lambda n: "word " * n + "all staff"):
        small, big = best(make(1000)), best(make(4000))
        assert big < 10 * max(small, 0.005) and big < 10.0
