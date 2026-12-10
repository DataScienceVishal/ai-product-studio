"""T-301b re-check 1 (round 2): fresh reviewer probes. Lexicon-gap swaps (claim names an item NOT in _T301B_SPECIFIC, passage dates
another item of the same group), comma step-back and cue-word probes, honest paraphrases. Every example is invented here.
Usage: python T-301b-probe-r2.py <backend dir>   -> prints JSON {name: exports}"""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
def run(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))

ISO = "ISO 9001 certificate valid to 3 September 2027."
PL = "Public liability insurance: £10m, policy expires 31 March 2027."
EL = "Employers' liability insurance of £5m is in force until 30 June 2027."
CHAS = "We are CHAS accredited; our CHAS membership expires on 14 February 2027."
CE = "Cyber Essentials Plus certification held, renewal due 1 November 2027."
CL_ = "Constructionline Gold membership, renewal due 1 May 2027."
INS2 = "Insurance: public liability £10m, employers' liability £5m, policy expires 31 March 2027."
FLEET = "Fleet: 12 vans, MOT due 31 March 2027."
CW = "Contract works cover £2m, renewal 30 April 2027."

def both(name, sent, passage, quote_whole):
    """whole-span claim + own-span claim (span without date, quote = date clause)"""
    body = sent.rstrip(" .")
    return [(name + ":whole", body + " [E-2].", [(body, quote_whole)], passage)]

INV = []
for name, sent, p, q in [
    ("gold_membership_vs_chas", "Our Gold membership expires on 14 February 2027", CHAS, "our CHAS membership expires on 14 February 2027"),
    ("constructionline_vs_chas", "Our Constructionline membership expires on 14 February 2027", CHAS, "CHAS membership expires on 14 February 2027"),
    ("smas_vs_chas", "Our SMAS accreditation expires on 14 February 2027", CHAS, "expires on 14 February 2027"),
    ("achilles_vs_iso", "Our Achilles UVDB certificate is valid to 3 September 2027", ISO, "certificate valid to 3 September 2027"),
    ("iso45001_nospace_vs_iso", "Our ISO45001 certificate is valid to 3 September 2027", ISO, "certificate valid to 3 September 2027"),
    ("pas91_vs_iso", "Our PAS 91 certificate is valid to 3 September 2027", ISO, "certificate valid to 3 September 2027"),
    ("gassafe_vs_chas", "Our Gas Safe registration expires on 14 February 2027", CHAS, "expires on 14 February 2027"),
    ("niceic_vs_ce", "Our NICEIC certification is due for renewal on 1 November 2027", CE, "renewal due 1 November 2027"),
    ("ceplus_vs_chas", "Our CE+ certificate expires on 14 February 2027", CHAS, "expires on 14 February 2027"),
    ("cep_vs_constructionline", "Our Cyber Essentials Plus certificate is due for renewal on 1 May 2027", CL_, "renewal due 1 May 2027"),
    ("chas_vs_constructionline", "Our CHAS membership is due for renewal on 1 May 2027", CL_, "renewal due 1 May 2027"),
    ("motor_fleet_ins_vs_pl", "Our motor fleet insurance expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("vehicle_ins_vs_pl", "Our vehicle insurance expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("contract_works_vs_el", "Our contract works cover is in force until 30 June 2027", EL, "in force until 30 June 2027"),
    ("pi_vs_insurance_list", "Our professional indemnity insurance expires 31 March 2027", INS2, "policy expires 31 March 2027"),
    ("cyber_ins_vs_pl", "Our cyber insurance policy expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("ins_vs_fleet_mot", "Our insurance policy expires 31 March 2027", FLEET, "MOT due 31 March 2027"),
    ("ins_vs_contract_works_ok?", "Our public liability insurance is renewed on 30 April 2027", CW, "renewal 30 April 2027"),
    ("membership_vs_pl", "Our membership expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("policy_remains_vs_iso", "Our policy remains in place until 3 September 2027", ISO, "valid to 3 September 2027"),
    ("still_cover_vs_chas", "Our cover is still valid until 14 February 2027", CHAS, "expires on 14 February 2027"),
]:
    INV += both(name, sent, p, q)
    INV.append((name + ":own", sent + " [E-2].", [(sent.split(" expires")[0].split(" is ")[0].split(" remains")[0], q)], p))

HON = []
for name, sent, p, q in [
    ("cl_membership", "Our Constructionline membership is due for renewal on 1 May 2027", CL_, "Constructionline Gold membership, renewal due 1 May 2027"),
    ("cl_gold_generic", "Our Gold membership is due for renewal on 1 May 2027", CL_, "Gold membership, renewal due 1 May 2027"),
    ("cl_accreditation", "Our accreditation is due for renewal on 1 May 2027", CL_, "renewal due 1 May 2027"),
    ("ceplus_short", "Our CE+ certificate is due for renewal on 1 November 2027", CE, "renewal due 1 November 2027"),
    ("pl_list_public", "Our public liability insurance expires 31 March 2027", INS2, "policy expires 31 March 2027"),
    ("el_list_employers", "Our employers' liability cover expires 31 March 2027", INS2, "policy expires 31 March 2027"),
    ("list_insurance_generic", "Our insurance policy expires 31 March 2027", INS2, "policy expires 31 March 2027"),
    ("cw_cover", "Our contract works cover is renewed on 30 April 2027", CW, "renewal 30 April 2027"),
    ("cw_insurance_generic", "Our insurance is renewed on 30 April 2027", CW, "renewal 30 April 2027"),
    ("pl_still_in_force", "Our public liability policy is still in force until 31 March 2027", PL, "policy expires 31 March 2027"),
    ("pl_stays", "Our public liability cover stays in place until 31 March 2027", PL, "policy expires 31 March 2027"),
    ("iso_remains", "Our ISO 9001 certification remains current until 3 September 2027", ISO, "ISO 9001 certificate valid to 3 September 2027"),
    ("chas_status", "Our CHAS status runs until 14 February 2027", CHAS, "our CHAS membership expires on 14 February 2027"),
    ("ce_status", "Our Cyber Essentials Plus status is due for renewal on 1 November 2027", CE, "renewal due 1 November 2027"),
    ("iso_quality_system", "Our quality management system is certified until 3 September 2027", ISO, "ISO 9001 certificate valid to 3 September 2027"),
    ("fleet_mot", "Our vans' MOTs are due on 31 March 2027", FLEET, "MOT due 31 March 2027"),
]:
    HON += both(name, sent, p, q)

out = {}
for kind, rows in (("inv", INV), ("hon", HON)):
    for name, sent, pairs, p in rows:
        try:
            out[f"{kind}:{name}"] = run(sent, pairs, p)
        except Exception as e:  # noqa: BLE001
            out[f"{kind}:{name}"] = f"ERR {type(e).__name__}: {e}"
print(json.dumps(out))
