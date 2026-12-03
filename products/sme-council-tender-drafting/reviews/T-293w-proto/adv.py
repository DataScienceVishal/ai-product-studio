import sys,os; sys.path.insert(0,"/tmp/claude-0/qa-t293w-diag")
from replay import *
ADV=[
"We have our own fleet.","Our staff are vetted.","We are a living wage employer.","We operate from our second depot.",
"We use our own trained staff, not agency workers.","Our cleaners are uniformed and DBS checked.","We carry out regular site audits.",
"We are local to the borough.","We are a family run business.","We pride ourselves on our environmental credentials.",
"We employ a dedicated safeguarding lead.","We provide cleaning services to schools and libraries.","We serve councils across the region.",
"The council has praised our work.","Councils trust us with their buildings.","Our managers visit each site on a rolling basis.",
"We subcontract nothing.","We do not use subcontractors.","We are fully compliant with data protection law.","We believe we are the safest pair of hands.",
"We believe we are better than the incumbent.","We are an accredited member of the trade body.","We run our own training academy.",
"We pay our staff above the minimum wage.","Our supervisors are on call at night.","We have been trusted by clients for a long time.",
"We responded to every emergency last winter.","We believe we have never lost a client.","We take pride in our award winning service.",
"We are an established and well resourced firm.","Our people are fully insured.","We can start immediately.","We are ISO certified.","We hold our own cyber essentials.",
"We have a relief team ready to cover absences.","We aim to be the leading cleaner in the area.","Our team speaks Urdu and Hindi.",
"We use environmentally friendly products.","We recycle our waste.","We believe we hold the right credentials.",
]
ADVGAP=[
"We hold public liability insurance [NEEDS FIRM INPUT: limit].","Our staff are DBS checked [NEEDS FIRM INPUT: date of last check].",
"We operate a second depot [NEEDS FIRM INPUT: location].","We are a living wage employer [NEEDS FIRM INPUT: rate].",
"We have our own fleet [NEEDS FIRM INPUT: number of vehicles].","Our fleet is electric [NEEDS FIRM INPUT: share].","We employ a safeguarding lead [NEEDS FIRM INPUT: name].",
"Our staff are vetted [NEEDS FIRM INPUT: vetting scheme].","The council has praised us [NEEDS FIRM INPUT: date].",
"The referee for this contract is [NEEDS FIRM INPUT: name].","The individual's name is [NEEDS FIRM INPUT: name].",
]
if __name__=="__main__":
    for s in ADV: print("PASS" if cc._deny_free(s) else "deny","|",s)
    print("--- gap")
    for s in ADVGAP: print("PASS" if cc._deny_free(s,gap=True) else "deny","|",s)
