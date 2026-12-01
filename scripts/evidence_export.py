"""Strict export bridge for newly confirmed advisory facts.
Legacy inputs need explicit review/migration, not silent promotion.
No claim of cryptographic authentication or independent semantic verification.
"""
from scripts.advisory_session import require_operation,verify_confirmation,source_digest,digest
from scripts.structured_resume import export_structured

def validate_evidence(profile,ids,sources):
    mapping={s["sourceId"]:s for s in sources}
    if len(mapping)!=len(sources):raise ValueError("duplicate source IDs")
    claims={f["claimId"]:f for f in profile["claims"]}
    if len(claims)!=len(profile["claims"]):raise ValueError("duplicate claim IDs")
    for i in ids:
        f=claims[i]
        if f.get("supersededBy") or not verify_confirmation(f):
            raise ValueError("requires new verified advisory confirmation; legacy record cannot be silently migrated")
        if not f.get("evidenceRefs"):raise ValueError("missing exact references")
        for ref in f["evidenceRefs"]:
            s=mapping.get(ref["sourceId"])
            if not s or s.get("ownerConsent") is not True or s.get("accessStatus")!="READ" or s.get("type") in {"jd","design_reference","company"} or s.get("hashVersion")!="2":
                raise PermissionError("unavailable or prohibited evidence")
            if s.get("contentHash")!=ref["sourceHash"] or source_digest(s)!=s["contentHash"]:raise ValueError("changed evidence")
            if not any(x.get("locator")==ref["locator"] and ref["quote"].strip() and ref["quote"] in x.get("text","") for x in s["segments"]):raise ValueError("quote does not resolve")
    return True

def export_reviewed(c,profile,spec,sources,directory,*,authorized=False,**kwargs):
    require_operation(c,"export")
    if c.get("mode") not in {"create","update","tailor"}:raise PermissionError("rebuild outside approved scope; use a scope-preserving edit workflow")
    if c["executionMode"]=="ADVISE_ONLY":raise PermissionError("execution capability not authorized")
    if not authorized:raise PermissionError("export consent required")
    ident=spec.get("identity",{})
    ids=[x for x in [ident.get("nameClaimId"),ident.get("headlineClaimId")] if x]+ident.get("contactClaimIds",[])+[i for sec in spec.get("sections",[]) for i in sec["claimIds"]]
    # Previously approved profile sources can be read only within this task's authorization.
    if any(s["sourceId"] not in c["sourceIds"] for s in sources):raise PermissionError("source outside current contract")
    validate_evidence(profile,ids,sources)
    return export_structured(profile,spec,directory,authorized=True,**kwargs)
