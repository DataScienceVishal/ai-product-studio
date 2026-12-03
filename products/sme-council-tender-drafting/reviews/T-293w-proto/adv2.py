import sys; sys.path.insert(0,"/tmp/claude-0/qa-t293w-diag")
from replay import *
ADV2=["We are a charity partner.","Our cleaners wear body cameras.","We stock all consumables on site.","We speak to the council weekly.",
"Our drivers know the area well.","We maintain a 24 hour control room.","We clean to hospital standard.","Our engineers are time served.",
"We store keys in a secure vault.","We lone work only with a buddy system.","We are a recognised employer of ex offenders.","We use biodegradable products.",
"We keep a spare crew on standby.","We reply the same working day.","We recruit from the local community.","We train staff on induction.",
"Our rota is managed by software.","We tag every key.","We sign sites in and out with a mobile app.","We offer a mobile app to the council.",
"We run a whistleblowing line.","We want to be known as a firm that pays on time.","We believe our approach sets us apart from other firms.",
"We believe the council will see our staff turnover is low.","We think our supervisors are the backbone of the service.",
"Our trained first aiders are on every shift.","We aim to keep staff turnover low.","We want to keep our staff for the long term.",
"We would like to remain independent.","Our team includes former police officers.","We cover the whole county.","Staff keep a log of every visit.",
"We carry out mystery shopper visits.","We are proud to have retained every contract.","We believe we are well placed to deliver.","We believe in paying people fairly.",
"We lead on social value locally.","We are known to the council.","We believe our cleaners are well treated.","We think a mobile app keeps sites safe."]
if __name__=="__main__":
    for s in ADV2: print("PASS" if cc._deny_free(s) else "deny","|",s)
