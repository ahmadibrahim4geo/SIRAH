"""Exact-fact companion content, not automatic free-form authorship."""
from scripts.advisory_session import require_operation
from scripts.evidence_export import validate_evidence
from scripts.document_export import select
def outline(contract,profile,sources,ids,kind,*,locale="en"):
    require_operation(contract,"report")
    if kind not in {"cover_letter","linkedin","portfolio","interview"}:raise ValueError("unknown companion")
    if any(s["sourceId"] not in contract["sourceIds"] for s in sources):raise PermissionError("source outside contract")
    validate_evidence(profile,ids,sources)
    rows=select(profile,ids)
    facts={f["claimId"]:f for f in profile["claims"]}
    for row in rows:
        f=facts[row["claimId"]]
        if f.get("sensitivity") in {"private","restricted","contact","sensitive"} or f.get("predicate") in {"name","email","phone","contact","identity","location","website","linkedin_url","github_url","portfolio_url"}:raise PermissionError("private/contact facts excluded")
    ar=locale.lower().startswith("ar")
    title={"cover_letter":("Cover letter — evidence outline","خطاب تقديم — مخطط الأدلة"),"linkedin":("Professional profile — evidence outline","الملف المهني — مخطط الأدلة"),"portfolio":("Portfolio — evidence outline","نماذج الأعمال — مخطط الأدلة"),"interview":("Interview preparation — evidence outline","الاستعداد للمقابلة — مخطط الأدلة")}[kind][ar]
    return {"kind":kind,"title":title,"entries":rows,"status":"PARTIAL","limitations":["exact confirmed statements only; compose and review final professional prose with the agent; no invented claims, automatic publication or sending"]}
