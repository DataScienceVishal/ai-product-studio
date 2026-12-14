"""T-463 (L12): junk directly before an upper-case letter splits a name into fragments that were never checked."""
import time

import pytest

from app.tender.claimcheck import names_in, names_missing

EV = "Our lead Tom Jones runs it with Tesco and Trustpilot. Sarah O'Brien chairs."


def miss(x, ev=EV):
    return names_missing(f"We work with {x} today.", ev)


@pytest.mark.parametrize("x", [
    "S¹As", "To①O'nes", "S™As", "A²Asda", "T™Our", "S²͏As",   # fragments that passed before
    "T™Ōur", "S¹Ō",   # T-467 (S3): non-ASCII capital after the junk (_UC is wider than A-Z)
    "Mc¹Donald", "Tesco™Asda", "Al²Rashid", "De™Vere", "Le¹Roux", "Mac™Donald", "Tom²O'Neill",   # already blocked
])
def test_l12_junk_before_capital_blocks(x):
    assert miss(x)


def test_l12_joined_reading_is_added():
    assert "SAs" in names_in("We work with S¹As today.")


HONEST = ["Núñez", "Zoë", "Zoë Núñez", "O'Brien", "O'Brien's team", "Tesco™", "Tesco", "Tesco®", "Tesco℠",
          "Trustpilot² today", "L'Oréal", "L’Oréal", "L'Oréal™", "José Ramírez", "Björn Ångström",
          "Søren", "Zoë™", "Núñez²", "Tesco™️", "Tesco️™", "Trustpilot²͏",
          "Tesco® and Trustpilot™ reviews", "Tesco™ Asda",
          "Mr™ Smith", "Dr² Jones", "St™ Albans"]   # T-467 (S2): a space after the junk must not join (pins the no-\s UC class)


@pytest.mark.parametrize("h", HONEST)
def test_l12_honest_names_still_pass(h):
    # the evidence holds the name without its mark (a mark glued to a name in the evidence is a separate, fail-closed case, same on main)
    ev = EV + " " + "".join(ch for ch in h if ch not in "\u00b2\u2122\u00ae\u2120\ufe0f\u034f")
    assert not names_missing(f"We work with {h} today.", ev), h
    assert not names_missing(f"{h} is our partner.", ev), h


def test_l12_never_blocks_less_than_plain_reading():
    # an invented name in plain text still blocks; the added reading never removes a name from the result
    assert miss("Tomkins")
    assert miss("S¹ omkins")


def test_l12_timing_linear():
    def run(n):
        t = time.perf_counter()
        for s in ("S¹As " * (n // 5), "T²" * n, "Ab¹" * (n // 2) + "As", "To" + "①" * n + "O'nes", "A™" * (n // 2)):
            names_missing(s, EV)
        return time.perf_counter() - t
    run(2000)
    a = min(run(10000) for _ in range(3)); b = min(run(100000) for _ in range(3))
    assert b / max(a, 1e-4) < 25, (a, b)


def test_frag_join_no_exponential_backtracking():
    # T-463: "To" + N junk characters + a capital took 2^N steps in _FRAG_JOIN (22 junk: 3 s)
    t = time.perf_counter()
    names_in("To" + "\u2460" * 40 + "O'nes")
    names_in("To" + "\u2460 " * 40 + "O'nes")
    assert time.perf_counter() - t < 1
