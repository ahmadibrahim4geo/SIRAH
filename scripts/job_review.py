"""Reviewed job requirement matrix and neutral private report.
No automatic semantic match, no hiring prediction, no protected-attribute scoring.
"""
from copy import deepcopy
from scripts.advisory_session import require_operation,source_digest,digest
from scripts.evidence_export import validate_evidence
from scripts.document_export import select

PRIORITIES={"required","preferred","optional","inferred","unclear"}
STATES={"matched","partial","unknown","not_met","not_applicable"}
# The intentionally narrow predicate allowlist prevents sensitive/contact claims
# from becoming job-fit evidence even if someone selected them.
FIT={"skill","software","course","certificate","education","degree","experience","employment","role","project","publication","language","training","license","achievement","research","volunteering","qualification","responsibility","availability","work_authorization"}
def review_job(c,source,job_id,requirements):
    require_operation(c,"read")
    if not job_id or source.get("type")!="jd" or source.get("sourceId") not in c["sourceIds"] or source.get("ownerConsent") is not True or source.get("accessStatus")!="READ" or source.get("hashVersion")!="2" or source_digest(source)!=source.get("contentHash"):
        raise PermissionError("authorized intact JD required")
    seen=set();rows=[]
    for r in requirements:
        if not isinstance(r.get("id"),str) or not r["id"] or r["id"] in seen or r.get("priority") not in PRIORITIES or r.get("reviewed") is not True:raise ValueError("reviewed requirement required")
        if not isinstance(r.get("text"),str) or not r["text"].strip():raise ValueError("missing source text")
        if not any(s["locator"]==r.get("sourceSpan") and r["text"] in s["text"] for s in source["segments"]):raise ValueError("requirement quote not found")
        if r["priority"] in {"required","preferred","optional"} and not r.get("priorityReason"):raise ValueError("classification rationale required")
        seen.add(r["id"]);rows.append(deepcopy(r))
    if not rows:raise ValueError("no reviewed requirements")
    body={"jobId":job_id,"sourceId":source["sourceId"],"sourceHash":source["contentHash"],"requirements":rows}
    return {**body,"jobHash":digest(body)}
def matrix(c,profile,job,sources,reviewed):
    require_operation(c,"report")
    if c["mode"] not in {"tailor","advisory","analyze","ats_audit","read_only"}:raise PermissionError("job review outside scope")
    if not job:return {"status":"NOT_APPLICABLE","rows":[],"limitations":["no accessible JD"]}
    if any(s["sourceId"] not in c["sourceIds"] for s in sources):raise PermissionError("source outside current contract")
    if len({s["sourceId"] for s in sources})!=len(sources):raise ValueError("duplicate source")
    jd=next((s for s in sources if s["sourceId"]==job["sourceId"]),None)
    if not jd or review_job(c,jd,job["jobId"],job["requirements"])!=job:raise ValueError("changed JD or requirement review")
    reqs={r["id"]:r for r in job["requirements"]}
    if len({x["requirementId"] for x in reviewed})!=len(reviewed):raise ValueError("duplicate review")
    decisions={}
    claims={f["claimId"]:f for f in profile["claims"]}
    for m in reviewed:
        rid=m["requirementId"];state=m.get("matchStatus");ids=m.get("claimIds",[])
        if rid not in reqs or state not in STATES or m.get("reviewed") is not True or m.get("jobHash")!=job["jobHash"] or m.get("profileVersion")!=profile["version"] or not isinstance(m.get("explanation"),str) or not m["explanation"].strip():raise ValueError("invalid or stale review")
        if state in {"matched","partial","not_met"} and not ids:raise ValueError("positive or negative assertion needs reviewed evidence")
        if state=="not_met" and m.get("explicitNegative") is not True:raise ValueError("absence of evidence is unknown")
        if state in {"unknown","not_applicable"} and ids:raise ValueError("unresolved state must not assert evidence match")
        if ids:
            select(profile,ids);validate_evidence(profile,ids,sources)
            for i in ids:
                f=claims[i]
                if f.get("predicate") not in FIT or f.get("sensitivity") in {"private","restricted","contact","sensitive"}:raise PermissionError("private or non-job-fit evidence prohibited")
        decisions[rid]=deepcopy(m)
    rows=[]
    for r in job["requirements"]:
        m=decisions.get(r["id"],{"matchStatus":"unknown","claimIds":[],"explanation":"No reviewed evidence link."})
        rows.append({"requirementId":r["id"],"requirement":r["text"],"priority":r["priority"],"sourceSpan":r["sourceSpan"],"matchStatus":m["matchStatus"],"claimIds":m["claimIds"],"explanation":m["explanation"]})
    counts={p:{s:sum(x["priority"]==p and x["matchStatus"]==s for x in rows) for s in sorted(STATES)} for p in sorted(PRIORITIES)}
    return {"status":"PARTIAL","jobId":job["jobId"],"jobHash":job["jobHash"],"profileVersion":profile["version"],"rows":rows,"counts":counts,"requiredUnresolved":[x["requirementId"] for x in rows if x["priority"]=="required" and x["matchStatus"]!="matched"],"limitations":["reviewed evidence links only; no independent semantic verification or hiring probability","report is private; review free-text explanations for unnecessary personal data"]}
