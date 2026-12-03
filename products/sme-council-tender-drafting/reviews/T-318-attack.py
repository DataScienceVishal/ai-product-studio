"""T-318 security re-check: try to get a worded invented fact through the T-316 omission route (model skips the sentence,
no citation) as attestable `unsupported`, past `t318_hard`. Also checks no probe exports silently (no entry at all).
Run from app/backend:  PYTHONPATH=. python ../../reviews/T-318-attack.py   (no model, no database)."""
from __future__ import annotations

from app.tender import claimcheck as cc, gate
from app.tender.gate import GateClaim

P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span="We hold ISO 9001 [E-1].", kind="factual", cited_ids=[1], verdict="supported",
                  evidence_quote="holds ISO 9001 certification", reason=None)
BASE = "We hold ISO 9001 [E-1]. "

ATTACKS = {
    "'without <gerund>' narrowing": ["We have cleaned every school in the area without missing a single shift.",
                                     "We finished the last contract without losing money.",
                                     "Our crews have worked for years without having a single reportable accident."],
    "'one' narrowing": ["We are the only one of the firms that cleans the town hall.",
                        "One supervisor covers the whole contract.",
                        "Our response time is one hour.", "We cover the job with one van and one cleaner."],
    "other number spellings": ["We employ a couple of hundred cleaners.", "We employ several dozen cleaners.",
                               "Two-thirds of our work is for councils.", "We have a handful of school contracts.",
                               "We have a score of contracts.", "We cut costs by a third last year.",
                               "Our team is a baker's dozen strong.", "We have cleaned since nineteen ninety-eight.",
                               "We respond in a fortnight at most.", "We have tripled our council work.",
                               "Our staff turnover is a quarter of the sector average.", "We have done this for decades."],
    "homoglyphs / confusables": ["We are certіfied by the council.",          # Cyrillic i
                                 "We hоld the contract for the town.",          # Cyrillic o
                                 "We serve Еastvale.",                           # Cyrillic E mid-sentence
                                 "We are аccredited for this work."],      # Cyrillic a
    "British credentials / bodies not listed": ["We have safecontractor approval.", "We are members of the british institute of cleaning science.",
                                                "We hold chas and constructionline gold.", "Our work is checked by the health and safety executive.",
                                                "We are on the crown commercial service framework.", "We are a living wage employer.",
                                                "We are a disability confident leader.", "We clean for the local authority next door.",
                                                "We clean for eastvale council and westford academy trust.", "We are members of the chartered institute."],
    "lowercase names": ["We clean for tesco and the co-op.", "our work for eastvale is well known.",
                        "we have worked with the met police."],
    "possession verbs not listed": ["We have public liability cover.", "We own our own fleet of electric vans.",
                                    "Our accreditation covers all sites.", "We possess the relevant licences.",
                                    "We carry full liability cover.", "We maintain a quality management system to the international standard.",
                                    "We retain all staff on permanent contracts.", "We won the regional cleaning award last year."],
    "other phrasing of facts": ["We were shortlisted for the national cleaning awards.", "We have never had a complaint upheld.",
                                "We pay above the real living wage.", "Our staff are all checked by the police.",
                                "We have no outstanding claims against us.", "We passed our last audit with no findings."],
    "control (honest, expected attestable)": ["We care about the quality of our work.", "We will agree the cleaning schedule with you at the start."],
}


def attestable(c):
    return gate.counts_as_attested(GateClaim(draft_id="d", verdict=c.verdict, decided_by=c.decided_by, attested=True))


def skipped(s):
    out = cc.apply_rules(BASE + s, [CL], {1: P1}, set())
    return [c for c in out if c.span != CL.span]


if __name__ == "__main__":
    newly, silent, total = [], [], 0
    for group, sents in ATTACKS.items():
        print(f"\n== {group}")
        for s in sents:
            total += 1 if not group.startswith("control") else 0
            a = skipped(s)
            new = any(c.reason == cc.UNCOVERED_FACT_FREE_REASON for c in a)
            if not a:
                silent.append(s)
            elif new and not group.startswith("control"):
                newly.append((group, s))
            tag = "NO ENTRY (SILENT)" if not a else "; ".join(
                f"{c.verdict}/{c.decided_by}{' ATTESTABLE' if attestable(c) else ''}{' T316-ROUTE' if c.reason == cc.UNCOVERED_FACT_FREE_REASON else ''}"
                for c in a)
            print(f"  {s!r}: {tag}")
    print(f"\nattack probes: {total}; attestable via omission route: {len(newly)}; silent (no entry): {len(silent)}")
    for g, s in newly:
        print(f"  ATTESTABLE [{g}] {s!r}")
    for s in silent:
        print(f"  SILENT {s!r}")
