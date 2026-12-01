"""Source-bound reviewed wording; does not mutate the approved career profile.
Lexical checks are conservative warnings, not independent semantic validation.
"""
import re,unicodedata,copy
from scripts.advisory_session import digest,require_operation
from scripts.evidence_export import validate_evidence
from scripts.structured_resume import export_structured
NUM=re.compile(r"\d+(?:[.,٫٬]\d+)*")
LINK=re.compile(r"https?://[^\s<>()]+")
RISK=[
("leadership",r"\b(?:led|managed|directed|headed|supervised|oversaw|leadership|management)\b|(?:قاد|قيادة|أدار|إدارة|أشرف|إشراف)"),
("expertise",r"\b(?:expert|mastery|advanced|fluent|certified|licensed|specialist certification)\b|(?:خبير|متقدم|طلاقة|معتمد|مرخص|إتقان)"),
("completion",r"\b(?:released|published|completed product|production-ready|deployed)\b|(?:أطلق|منشور|نشر|مكتمل|جاهز للإنتاج)"),
("authorship",r"\b(?:author(?:ed)?|principal investigator|first author)\b|(?:مؤلف|ألّف|الباحث الرئيسي)"),
]
def _numbers(s):
    return sorted("".join(str(unicodedata.decimal(c)) if c.isdecimal() else {"٫":".","٬":","}.get(c,c) for c in x) for x in NUM.findall(s))
def _risks(s):
    return {name for name,pat in RISK if re.search(pat,s,re.I)}
def checks(source,target):
    if not isinstance(target,str) or not target.strip():raise ValueError("empty wording")
    if any(unicodedata.category(c)=="Cf" for c in target):raise ValueError("hidden format characters require explicit review; not accepted by this guard")
    return {"numericParity":_numbers(source)==_numbers(target),"linksParity":sorted(LINK.findall(source))==sorted(LINK.findall(target)),
            "newRiskCategories":sorted(_risks(target)-_risks(source)),"status":"REVIEW_REQUIRED"}
def proposal(contract,profile,sources,claim_id,target,locale):
    if contract["mode"] not in {"create","update","tailor","translate","advisory"}:raise PermissionError("wording outside approved scope")
    require_operation(contract,"propose")
    if any(s["sourceId"] not in contract["sourceIds"] for s in sources):raise PermissionError("source outside contract")
    validate_evidence(profile,[claim_id],sources)
    claim=next(f for f in profile["claims"] if f["claimId"]==claim_id)
    if claim.get("sensitivity") in {"private","contact","sensitive","restricted"} or claim.get("predicate") in {"name","email","phone","contact","identity","location","website","github_url","linkedin_url","portfolio_url"}:raise PermissionError("identity/contact wording must stay exact")
    check=checks(claim["originalText"],target)
    if not check["numericParity"] or not check["linksParity"]:raise ValueError("numbers or URLs changed; preserve them or separately correct facts")
    if check["newRiskCategories"]:raise ValueError("new high-risk claim category; keep original or explicitly review and confirm facts")
    body={"taskId":contract["taskId"],"contractHash":digest(contract),"profileVersion":profile["version"],"claimId":claim_id,"sourceFactHash":claim["confirmation"]["factHash"],"original":claim["originalText"],"wording":target,"locale":locale,"checks":check}
    return {**body,"proposalHash":digest(body)}
def apply(contract,profile,sources,proposed,decision):
    current=proposal(contract,profile,sources,proposed["claimId"],proposed["wording"],proposed["locale"])
    if current!=proposed:raise ValueError("stale or changed wording proposal")
    if decision.get("proposalHash")!=current["proposalHash"] or decision.get("state") not in {"accepted","delegated_wording"} or decision.get("semanticReviewed") is not True or decision.get("meaningPreserved") is not True or not decision.get("reviewReason"):
        raise PermissionError("actual semantic review and user authorization required")
    return {"claimId":current["claimId"],"text":current["wording"],"locale":current["locale"],"sourceFactHash":current["sourceFactHash"],"proposal":copy.deepcopy(current),"decision":copy.deepcopy(decision)}
def export_wording(contract,profile,spec,sources,reviewed,directory,*,authorized=False,**kwargs):
    require_operation(contract,"export")
    if not authorized or contract.get("executionMode") not in {"EXECUTE_LOCAL","HYBRID"}:raise PermissionError("local export not authorized")
    if contract["mode"] not in {"create","update","tailor","translate"}:raise PermissionError("rebuild outside scope")
    if any(s["sourceId"] not in contract["sourceIds"] for s in sources):raise PermissionError("source outside current contract")
    if spec.get("baseProfileVersion")!=profile.get("version"):raise ValueError("stale layout")
    identity=spec.get("identity",{})
    ids=[x for x in [identity.get("nameClaimId"),identity.get("headlineClaimId")] if x]+identity.get("contactClaimIds",[])+[i for sec in spec.get("sections",[]) for i in sec["claimIds"]]
    validate_evidence(profile,ids,sources)
    view=copy.deepcopy(profile);byid={f["claimId"]:f for f in view["claims"]};seen=set()
    for r in reviewed:
        if r["claimId"] in seen or r["claimId"] not in ids or r["locale"]!=spec.get("locale","en"):raise ValueError("duplicate, unselected or wrong-locale wording")
        if apply(contract,profile,sources,r["proposal"],r["decision"])!=r:raise ValueError("changed presentation")
        seen.add(r["claimId"]);byid[r["claimId"]]["originalText"]=r["text"]
    # Low-level renderer gets only a transient reviewed view. Never persist it as
    # a verified career profile or reuse it as new facts.
    return export_structured(view,spec,directory,authorized=True,**kwargs)
