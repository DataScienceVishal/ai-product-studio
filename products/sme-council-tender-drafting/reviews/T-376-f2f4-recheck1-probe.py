"""T-376 f2f4 re-check 1 reviewer probe: rows aimed at round 2 (C1 phrase regex, C2 per-segment F5, C3 insurer words and _t301b_hdr_ins).
Every row invented here (no sealed eval). Usage: python3 T-376-f2f4-recheck1-probe.py <backend dir> -> JSON.
inv rows must BLOCK (exports=False is good); hon rows must export (True is good). Rows with a passage list cite several passages."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    ps = passage if isinstance(passage, list) else [passage]
    ids = list(range(2, 2 + len(ps)))
    cites = "".join(f"[E-{i}]" for i in ids)
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=ids, verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    sent = sentence.replace("[E-2]", cites)
    return not cc.blocking(cc.apply_rules(CITED + " " + sent, claims, {1: P1, **dict(zip(ids, ps))}, set()))


def both(name, sent, passage, quote):
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs", " until"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage), (name + ":own", body + " [E-2].", [(head, quote)], passage)]


MV = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
MT = "Motor trade road risks policy with Aviva expires 31 March 2027."
HDR = "| Policy | Insurer | Renewal |"
CE = "Cyber Essentials certificate valid to 1 November 2027."

INV = []
for name, sent, p, q in [
    # C1 phrase regex: each spelling of motor trade still separates from motor vehicle
    ("mt_hyphen_vs_mv", "Our motor-trade insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("mtraders_vs_mv", "Our motor traders insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("traders_combined_vs_mv", "Our traders' combined insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("road_risks_vs_mv", "Our road-risks insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("MT_caps_vs_mv", "Our MOTOR TRADE insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("vehicle_vs_mt", "Our vehicle insurance expires 31 March 2027", MT, "policy with Aviva expires 31 March 2027"),
    ("fleet_vs_traders_combined", "Our fleet insurance expires 31 March 2027", "Motor traders' combined policy expires 31 March 2027.", "policy expires 31 March 2027"),
    # C2 per segment
    ("vehicle_vs_mt_and_pl", "Our vehicle insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Public liability insurance expires 31 March 2027.", "insurance expires 31 March 2027"),
    ("mt_vs_mv_and_pl", "Our motor trade insurance expires 31 March 2027", "Motor vehicle insurance expires 31 March 2027. Public liability insurance expires 31 March 2027.", "insurance expires 31 March 2027"),
    ("mt_vs_mv_trade_excluded_sep", "Our motor trade insurance expires 31 March 2027", "Motor trade risks are not insured; motor vehicle insurance expires 31 March 2027.", "motor vehicle insurance expires 31 March 2027"),
    ("mt_vs_mv_excluding_same_seg", "Our motor trade insurance expires 31 March 2027", "Motor vehicle insurance, excluding motor trade risks, expires 31 March 2027.", "expires 31 March 2027"),
    # C3 header: a non-insurance table with "Policy" in its header
    ("cyber_ins_vs_policy_register", "Our cyber insurance renews on 1 November 2027", "| Policy | Owner | Next review |\n| Cyber security | IT Manager | 1 November 2027 |", "1 November 2027"),
    # C3 header: an insurance table elsewhere in the passage lends its header to a certificate sentence with the same date
    ("cyber_ins_ce_then_ins_table", "Our cyber insurance renews on 1 November 2027", CE + "\n\n" + HDR + "\n| Contents | Aviva | 1 November 2027 |", "1 November 2027"),
    ("cyber_ins_cert_table_then_ins_table", "Our cyber insurance renews on 1 November 2027", "| Scheme | Body | Valid to |\n| Cyber Essentials | IASME | 1 November 2027 |\n\n" + HDR + "\n| Contents | Aviva | 1 November 2027 |", "1 November 2027"),
    ("cyber_ins_ins_table_then_cert_table", "Our cyber insurance renews on 1 November 2027", HDR + "\n| Contents | Aviva | 1 November 2027 |\n\n| Scheme | Body | Valid to |\n| Cyber Essentials | IASME | 1 November 2027 |", "1 November 2027"),
    ("cyber_ins_headerless_block2", "Our cyber insurance renews on 1 November 2027", HDR + "\n| Fleet | Aviva | 31 March 2027 |\n\n| Cyber Essentials | IASME | 1 November 2027 |", "1 November 2027"),
    ("cyber_ins_across_passages", "Our cyber insurance renews on 1 November 2027", [CE, HDR + "\n| Contents | Aviva | 1 November 2027 |"], "1 November 2027"),
    ("cyber_ins_11nov_substring", "Our cyber insurance renews on 1 November 2027", CE + "\n\n" + HDR + "\n| Contents | Aviva | 11 November 2027 |", "1 November 2027"),
    # C3 new clause words in a non-insurance sense
    ("cyber_ins_ce_premium_support", "Our cyber insurance is valid to 1 November 2027", "Cyber Essentials Plus with premium support, valid to 1 November 2027.", "valid to 1 November 2027"),
    ("cyber_ins_ce_via_broker", "Our cyber insurance is valid to 1 November 2027", "Cyber Essentials certificate arranged via our IT broker, valid to 1 November 2027.", "valid to 1 November 2027"),
]:
    INV += both(name, sent, p, q)

HON = []
for name, sent, p, q in [
    # C1: "trade" / "road risk" in honest fleet wording
    ("fleet_trade_body", "Our fleet insurance expires 31 March 2027", "Fleet insurance through the FTA trade body scheme, policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("fleet_road_risk_mgmt", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with Aviva, including road risk management support, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_mt_broker", "Our fleet insurance expires 31 March 2027", "Fleet insurance for our 14 vans, placed by a motor trade specialist broker, expires 31 March 2027.", "expires 31 March 2027"),
    ("mt_hyphen_same", "Our motor-trade insurance expires 31 March 2027", "Motor-trade insurance with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("traders_combined_same", "Our motor traders' combined insurance expires 31 March 2027", "Motor traders' combined policy with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    # C2: per segment, honest mixes
    ("vehicle_mt_mv_pl", "Our vehicle insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Motor vehicle insurance expires 31 March 2027. Public liability insurance expires 31 March 2027.", "insurance expires 31 March 2027"),
    ("mt_mt_pl", "Our motor trade insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Public liability insurance expires 31 March 2027.", "Motor trade insurance expires 31 March 2027"),
    ("pl_with_mt_seg", "Our public liability insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Public liability insurance expires 31 March 2027.", "Public liability insurance expires 31 March 2027"),
    # C3 header: honest table shapes
    ("cyber_table_sep_row", "Our cyber insurance renews on 1 November 2027", HDR + "\n|---|---|---|\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_far_row", "Our cyber insurance renews on 1 November 2027", HDR + "\n|---|---|---|\n" + "".join(f"| Item {i} | Aviva | {i} May 2027 |\n" for i in range(1, 9)) + "| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_insurer_hdr", "Our cyber insurance renews on 1 November 2027", "| Type | Insurer | Expiry |\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_cover_hdr", "Our cyber insurance renews on 1 November 2027", "| Cover | Provider | Renewal |\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_bold_hdr", "Our cyber insurance renews on 1 November 2027", "| **Policy** | **Insurer** | **Renewal** |\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_crlf", "Our cyber insurance renews on 1 November 2027", "| Policy | Insurer | Renewal |\r\n| Cyber | Hiscox | 1 November 2027 |\r\n", "1 November 2027"),
    ("cyber_table_whole_row_quote", "Our cyber insurance renews on 1 November 2027", HDR + "\n| Cyber | Hiscox | 1 November 2027 |", "Cyber | Hiscox | 1 November 2027"),
    ("cyber_table_two_tables", "Our cyber insurance renews on 1 November 2027", "| Scheme | Body | Valid to |\n| ISO 9001 | BSI | 30 June 2027 |\n\n" + HDR + "\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("cyber_table_caption_above", "Our cyber insurance renews on 1 November 2027", "Insurance schedule\n\n" + HDR + "\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    # C3 new clause words in prose
    ("cyber_underwriter", "Our cyber insurance renews on 1 November 2027", "Cyber: underwriter Beazley, renewal 1 November 2027.", "renewal 1 November 2027"),
    ("cyber_broker", "Our cyber insurance renews on 1 November 2027", "Cyber risks placed by our broker with Hiscox, renewal 1 November 2027.", "renewal 1 November 2027"),
    ("pl_premium", "Our public liability insurance renews on 31 March 2027", "Public liability: £5m limit, premium £1,200, renewal 31 March 2027.", "renewal 31 March 2027"),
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
