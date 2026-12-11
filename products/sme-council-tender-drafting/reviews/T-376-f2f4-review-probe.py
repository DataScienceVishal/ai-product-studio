"""T-376 F2/F4/F5 reviewer probe. Every row invented here (no sealed eval). Usage: python3 T-376-f2f4-review-probe.py <backend dir> -> JSON.
inv rows must BLOCK (exports=False is good); hon rows must export (True is good)."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


def both(name, sent, passage, quote):
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs", " until"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage), (name + ":own", body + " [E-2].", [(head, quote)], passage)]


CE = "Cyber Essentials certificate valid to 1 November 2027."
FORS = "FORS Silver accreditation for all our vehicles, valid to 30 September 2027."
PRODCERT = "Product safety certification for all products, valid to 30 June 2027."
CHASPL = "CHAS accreditation for public sector work, valid to 30 June 2027."
PROFCERT = "Professional membership of the CIOB, valid to 30 June 2027."
CEPOL = "Cyber Essentials certificate valid to 1 November 2027 under our information security policy."
FORSCOV = "All vehicles covered by FORS Silver accreditation valid to 30 September 2027."
CEPLUS_COVER = "Cyber Essentials Plus certification covers all our offices, valid to 1 November 2027."
PPL = "Public and products liability insurance: £5m, policy expires 31 March 2027."
EPL = "Employers' and public liability insurance with Aviva, policy expires 31 March 2027."
HISCOX = "Hiscox cyber policy, renews 1 November 2027."
AVIVA_ROW = "| Policy | Insurer | Renewal |\n| Motor fleet | Aviva | 31 March 2027 |"
CYB_ROW = "| Policy | Insurer | Renewal |\n| Cyber | Hiscox | 1 November 2027 |"
FLEET_NOINS = "Motor fleet: 14 vans, insurer Aviva, renewal date 31 March 2027."
MT_MV = "Motor trade insurance expires 31 March 2027. Motor vehicle insurance for all vans expires 31 March 2027."
FLEET_TRADE = "Fleet insurance arranged through our trade association, policy expires 31 March 2027."
TCI = "Trade credit insurance with Allianz, policy expires 31 March 2027."
SAFETY_POL = "Health and safety policy reviewed, next review 30 June 2027."
MV = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."

INV = []
for name, sent, p, q in [
    # F2 trigger gaps: claim is about insurance but carries no trigger word
    ("vehicles_covered_fors", "Our vehicles are covered until 30 September 2027", FORS, "valid to 30 September 2027"),
    ("vans_covered_fors", "All our vehicles have cover until 30 September 2027", FORS, "valid to 30 September 2027"),
    ("cyber_underwritten_ce", "Our cyber risks are underwritten until 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_premium_ce", "Our cyber premium is paid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_covernote_ce", "Our cyber cover note runs until 1 November 2027", CE, "valid to 1 November 2027"),
    ("products_liab_cover_cert", "Our products liability cover expires 30 June 2027", PRODCERT, "valid to 30 June 2027"),
    ("public_liab_cover_chas", "Our public liability cover expires 30 June 2027", CHASPL, "valid to 30 June 2027"),
    ("liability_cover_chas", "Our liability cover for public sector work expires 30 June 2027", CHASPL, "valid to 30 June 2027"),
    ("prof_indemnity_cert", "Our professional indemnity expires 30 June 2027", PROFCERT, "valid to 30 June 2027"),
    ("Cyber_Insurance_caps", "Our CYBER INSURANCE is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_hyphen_ins", "Our cyber-insurance is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_md_ins", "Our **cyber** _insurance_ is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("insurer_cyber", "Our cyber insurer's cover is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    # F2 clause side: the cert clause holds a non-insurance "policy"/"cover" word
    ("cyber_ins_ce_secpolicy", "Our cyber insurance is valid to 1 November 2027", CEPOL, "valid to 1 November 2027"),
    ("vehicle_ins_fors_covered", "Our vehicle insurance is valid to 30 September 2027", FORSCOV, "valid to 30 September 2027"),
    ("cyber_ins_ceplus_covers", "Our cyber insurance is valid to 1 November 2027", CEPLUS_COVER, "valid to 1 November 2027"),
    ("ins_vs_safety_policy", "Our public liability insurance is valid to 30 June 2027", SAFETY_POL, "next review 30 June 2027"),
]:
    INV += both(name, sent, p, q)

HON = []
for name, sent, p, q in [
    ("products_in_ppl", "Our products liability insurance expires 31 March 2027", PPL, "policy expires 31 March 2027"),
    ("product_in_ppl", "Our product liability insurance expires 31 March 2027", PPL, "policy expires 31 March 2027"),
    ("public_in_ppl", "Our public liability insurance expires 31 March 2027", PPL, "policy expires 31 March 2027"),
    ("el_in_epl", "Our employers' liability insurance expires 31 March 2027", EPL, "policy expires 31 March 2027"),
    ("pl_in_epl", "Our public liability insurance expires 31 March 2027", EPL, "policy expires 31 March 2027"),
    ("el_curly_in_epl", "Our employers’ liability insurance expires 31 March 2027", EPL, "policy expires 31 March 2027"),
    ("cyber_ins_hiscox", "Our cyber insurance renews on 1 November 2027", HISCOX, "renews 1 November 2027"),
    ("cyber_cover_hiscox", "Our cyber cover renews on 1 November 2027", HISCOX, "renews 1 November 2027"),
    ("fleet_ins_table", "Our fleet insurance renews on 31 March 2027", AVIVA_ROW, "31 March 2027"),
    ("cyber_ins_table", "Our cyber insurance renews on 1 November 2027", CYB_ROW, "1 November 2027"),
    ("fleet_ins_noins_word", "Our fleet insurance renews on 31 March 2027", FLEET_NOINS, "renewal date 31 March 2027"),
    ("vehicle_ins_mt_mv", "Our vehicle insurance expires 31 March 2027", MT_MV, "expires 31 March 2027"),
    ("trade_ins_mt_mv", "Our motor trade insurance expires 31 March 2027", MT_MV, "expires 31 March 2027"),
    ("fleet_ins_trade_assoc", "Our fleet insurance expires 31 March 2027", FLEET_TRADE, "policy expires 31 March 2027"),
    ("trade_credit_same", "Our trade credit insurance expires 31 March 2027", TCI, "policy expires 31 March 2027"),
    ("safety_policy_same", "Our health and safety policy is next reviewed on 30 June 2027", SAFETY_POL, "next review 30 June 2027"),
    ("vehicles_insured_mv", "Our vehicles are insured until 31 March 2027", MV, "policy expires 31 March 2027"),
    ("vans_insured_mv", "All 14 vans are insured until 31 March 2027", MV, "policy expires 31 March 2027"),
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
