

# ===================== PROTOTYPE (T-293w diagnosis, scratch only): closed DENY test for fact-free sentences =====================
import os as _os
PROTO_VARIANT = _os.environ.get("PROTO_VARIANT", "A")     # A: deny test only. B: deny test + a closed stance/intent lead-in.
PROTO_CAP = _os.environ.get("PROTO_CAP", "25")            # "25" existing max(1,25%); "50m2" max(2,50%); "none"


def _cap_limit(n_sent: int) -> int:
    if PROTO_CAP == "none":
        return 10 ** 6
    if PROTO_CAP == "50m2":
        return max(2, int(n_sent * 0.5))
    return max(1, int(n_sent * OPINION_CAP_FRACTION))


def _w(s):
    return frozenset(s.split())


_DN_NUM = _w("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen "
             "twenty thirty forty fifty sixty seventy eighty ninety hundred hundreds thousand thousands million millions billion dozen dozens "
             "couple pair half double triple quarter quarters first second third fourth fifth sixth once twice another both several many few "
             "numerous multiple various majority minority some sometimes often usually typically normally generally regularly frequently "
             "percent pound pounds pence quid")
_DN_TIME = _w("year years month months week weeks day days hour hours minute minutes annual annually daily weekly monthly yearly quarterly "
              "fortnight fortnightly today yesterday tomorrow monday tuesday wednesday thursday friday saturday sunday weekend weekends overnight "
              "night nights morning mornings evening evenings holiday holidays christmas january february march april may june july august "
              "september october november december since ago previously recently currently already still longstanding established founded "
              "decade decades century immediately instantly emergency emergencies urgent same round clock hours")
_DN_ABS = _w("every each all any anyone anybody anything anywhere always never ever whenever wherever whatever guarantee guarantees guaranteed "
             "ensure ensures ensured promise promises promised commit commits committed commitment pledge pledged entire whole fully completely "
             "totally entirely wholly full complete no none nothing nobody not nor neither without cannot")
_DN_CMP = _w("more most less least fewer fewest better best worse worst greater greatest higher highest lower lowest faster fastest quicker "
             "quickest larger largest bigger biggest smaller smallest cheaper cheapest stronger strongest longer longest shorter shortest "
             "earlier earliest sooner soonest newer newest older oldest finest leading leader leaders top unique unrivalled unmatched "
             "unparalleled outstanding superior premier foremost only sole solely over under above below beyond exceed exceeds exceeding "
             "surpass beat beats outperform ahead against average median typical benchmark incumbent incumbents competitor competitors "
             "rival rivals others")
_DN_POSS = _w("have has had having been was were did hold holds held holding own owns owned possess possesses operate operates operated "
              "operating run runs ran running employ employs employed employer employers employee employees recruit recruits hire hires hired "
              "trained qualified qualify qualification qualifications vetted vet screened checked audited certified certify accredited "
              "accreditation insured insure insurance cover covers covered liability licensed licence license registered register "
              "registration member members membership approved approval award awards awarded won win wins winner winning shortlisted rated "
              "rating ranked ranking praised praise recommended recommend endorsed testimonial testimonials living wage wages salary salaries "
              "pay pays paid fee fees charge charges price prices priced cost costs budget turnover revenue profit worth fleet depot depots "
              "vehicle vehicles van vans premises office offices base based located local locally nationwide national regional independent "
              "family subcontract subcontractor subcontractors subcontractors provide provides provided supply supplies supplied serve "
              "serves served manage manages managed deliver delivers delivered clean cleans cleaned patrol patrols guard guards protect "
              "protects maintain maintains maintained undertake undertook perform performs performed handle handles handled respond "
              "responds responded attend attends attended complete completes completed carry carries carried staffed uniformed bonded "
              "dbs cleared experience experienced experienced track record records specialist specialists specialise specialises "
              "client clients customer customers complaint complaints score scores kpi kpis contract contracts council councils borough "
              "boroughs school schools site sites")
# NOTE: "client(s)", "council", "contract", "site" are denied here only in the pure-deny variant list above; see _DN_SOFT below.
_DN_SOFT = _w("client clients council councils contract contracts site sites school schools borough boroughs customer customers")
_DN_SOFT_OK = True    # variant switch (set below): the soft nouns are NOT denied (they appear in honest opinion rows)
_DN_PHRASE = re.compile(r"(?i)\b(?:round the clock|out of hours|bank holiday|no extra|at no|above and beyond|number one|second to none|"
                        r"track record|years of|as long as|on time|time and again|day and night|rather than)\b")
_DN_START = _w("we our i my the this that these those it its they their you your there for in at with when where if as by on to and but so "
               "doing being having taking")
_DN_STANCE = re.compile(r"^(?:(?:we|i) (?:also |really |genuinely |truly |always )?(?:think|believe|feel|hope|expect|want|aim|intend|try|strive|prefer|like|care|"
                        r"value|see|regard|take pride|are proud|are glad|are pleased|are keen|are happy|are delighted|would (?:like|love|welcome|rather|prefer|"
                        r"be (?:glad|pleased|happy|keen|delighted|proud)))\b|our (?:approach|aim|goal|priority|philosophy|view|belief|intention|"
                        r"ambition|principle|principles) (?:is|are)\b|that is how we\b|that is the standard we\b)")


def _dn_deny_words():
    d = set(_DN_NUM | _DN_TIME | _DN_ABS | _DN_CMP | _DN_POSS)
    d -= _DN_SOFT         # keep honest nouns (client, council, contract, site, school) out of the pure word list
    d -= {"regularly"} if False else set()
    return frozenset(d)


_DN_DENY = _dn_deny_words()
_DN_TOK = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?|\S")


def _deny_free(sentence: str, gap: bool = False) -> bool:
    """True when the sentence has NO fact trigger by the closed deny test (prototype)."""
    s = sentence
    if gap:
        if len(_GAP_MARKER.findall(s)) != 1 or not re.search(r"\[NEEDS FIRM INPUT:[^\]]*\]\s*[.!]?\s*$", s.strip()):
            return False
        s = _GAP_MARKER.sub(" ", s)
    if "[" in s or "]" in s or len(sentence) > 400:
        return False
    s = re.sub(_BULLET, "", s).strip()
    s = re.sub(r"(?i)\bmatters? most\b", "matters", s)
    s = re.sub(r"(?i)\brather than\b", "rather", s)
    toks = _DN_TOK.findall(s)
    words = [t for t in toks if t[0].isalpha()]
    if not words:
        return False
    for t in toks:
        if not t[0].isalpha() and t not in ".!,":
            return False                                   # digits, currency, %, /, -, :, ;, ?, quotes, brackets
    if words[0].casefold() not in _DN_START or (words[0] != words[0].capitalize() and words[0] != words[0].casefold()):
        return False
    for i, w in enumerate(words):
        if i and w != w.casefold() and w != "I":
            return False                                   # capitalised name or acronym
        base = w.casefold().replace("’", "'")
        if base.endswith("n't") or base in _DN_DENY or base.split("'")[0] in _DN_DENY:
            return False
    if _DN_PHRASE.search(s) or _has_absolute(s) or _HOLD_WORD.search(s) or _CRED_NOUN.search(s):
        return False
    if fact_tokens(s) != (set(), set()) or fact_triggers(s, 0, len(s)):
        return False
    if not gap and _COMMIT_CLAUSE.search(s):
        return False
    if gap and re.search(r"(?i)\b(?:guarantee|ensure|free|within|always|never|every)\b", s):
        return False
    if PROTO_VARIANT == "B" and not gap and not _DN_STANCE.match(s.casefold().replace("’", "'")):
        return False
    if PROTO_VARIANT == "B" and gap and not re.match(r"(?i)^(?:the|our|your|this|for this (?:tender|contract|bid)|we|for)\b", s):
        return False
    return True


_fact_free_orig = _fact_free
_gap_frame_orig = _gap_frame


def _fact_free(sentence: str) -> bool:      # noqa: F811
    return _fact_free_orig(sentence) or _deny_free(sentence)


def _gap_frame(sentence: str) -> bool:      # noqa: F811
    return _gap_frame_orig(sentence) or _deny_free(sentence, gap=True)
