"""Deterministic review and source ledger for agents, not an independent fact verifier.
Keep sessions in memory unless separate persistence is explicitly authorized.
The caller must conduct the actual dialogue and semantic review.
"""
from copy import deepcopy
import hashlib,json,re,datetime
from scripts.document_export import select

MODES={
    "read_only":{"read","report"},
    "advisory":{"read","report","propose"},
    "analyze":{"read","report"},
    "proofread":{"read","report","propose","edit_spelling"},
    "format_only":{"read","report","propose","edit_layout","export"},
    "edit_selected":{"read","report","propose","edit_selected","export"},
    "create":{"read","report","propose","confirm_fact","update_profile","create_master","export"},
    "update":{"read","report","propose","confirm_fact","update_profile","create_master","export"},
    "tailor":{"read","report","propose","create_variant","export"},
    "translate":{"read","report","propose","translate","export"},
    "ats_audit":{"read","report"},
}
def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def source_digest(s):
    return digest({k:s.get(k) for k in ("sourceId","type","locator","segments")})
def unique_strings(xs):
    return isinstance(xs,list) and all(isinstance(x,str) and x.strip() for x in xs) and len(xs)==len(set(xs))
def contract(mode,task_id,source_ids,*,locale="en",execution="ADVISE_ONLY",persistence=False,allowed_operations=None):
    if mode not in MODES or not task_id or not unique_strings(source_ids):raise ValueError("invalid contract")
    if execution not in {"ADVISE_ONLY","EXECUTE_LOCAL","EXECUTE_AUTHORIZED_REMOTE","HYBRID"}:raise ValueError("invalid execution mode")
    ops=MODES[mode]
    if allowed_operations is not None:
        if not unique_strings(allowed_operations) or not set(allowed_operations)<=ops:raise PermissionError("scope expansion")
        ops=set(allowed_operations)
    return {"schemaVersion":"1.0","taskId":task_id,"mode":mode,"allowedOperations":sorted(ops),"forbiddenOperations":sorted(set().union(*MODES.values())-ops),"sourceIds":source_ids[:],"outputLocale":locale,"executionMode":execution,"persistenceConsent":persistence is True}
def require_operation(c,operation):
    if c.get("mode") not in MODES or operation not in MODES[c["mode"]] or operation not in c.get("allowedOperations",[]) or operation in c.get("forbiddenOperations",[]):
        raise PermissionError("operation outside approved scope")
    return True
def source_record(source_id,kind,locator,segments,*,authorized=False):
    if not authorized:raise PermissionError("source permission required")
    if not isinstance(source_id,str) or not source_id or not isinstance(locator,str) or not locator:raise ValueError("invalid source")
    if kind not in {"chat","cv","certificate","file","folder","repository","jd","portfolio","spreadsheet","research","design_reference","company"}:raise ValueError("unknown source type")
    if not isinstance(segments,list) or not segments:raise ValueError("no accessible evidence")
    locations=[s.get("locator") for s in segments]
    if not unique_strings(locations) or not all(isinstance(s.get("text"),str) for s in segments):raise ValueError("invalid evidence segments")
    out={"schemaVersion":"1.0","sourceId":source_id,"type":kind,"ownerConsent":True,"locator":locator,"accessStatus":"READ","segments":deepcopy(segments),"hashVersion":"2"}
    out["contentHash"]=source_digest(out)
    return out
def _source_map(c,sources):
    require_operation(c,"read")
    m={}
    for s in sources:
        key=s["sourceId"]
        if key in m:raise ValueError("duplicate source")
        if key not in c["sourceIds"] or s.get("ownerConsent") is not True or s.get("accessStatus")!="READ" or s.get("hashVersion")!="2" or source_digest(s)!=s.get("contentHash"):
            raise PermissionError("unauthorized or changed source")
        m[key]=s
    return m
META_KEYS={"recordKey","date","datePrecision","unit","sensitivity","supersedes","category"}
def _metadata(metadata):
    if metadata is None:return {}
    if not isinstance(metadata,dict) or set(metadata)-META_KEYS:raise ValueError("unsupported metadata")
    out=deepcopy(metadata)
    if any(not isinstance(v,str) or not v.strip() for v in out.values()):raise ValueError("metadata strings required")
    if "sensitivity" in out and out["sensitivity"] not in {"normal","contact","private","restricted","sensitive"}:raise ValueError("invalid sensitivity")
    if ("date" in out)!=("datePrecision" in out):raise ValueError("date precision must be explicit")
    if "date" in out:
        d,p=out["date"],out["datePrecision"]
        patterns={"year":r"\d{4}","month":r"\d{4}-\d{2}","day":r"\d{4}-\d{2}-\d{2}","ongoing":"ongoing"}
        if p not in patterns or not re.fullmatch(patterns[p],d):raise ValueError("invalid date precision")
        if p!="ongoing":datetime.date.fromisoformat(d+("-01-01" if p=="year" else "-01" if p=="month" else ""))
    return out
def candidate(c,sources,*,claim_id,subject_id,predicate,value,original_text,refs,metadata=None):
    """References must resolve to authorized exact source segments.
    A JD/design reference cannot serve as evidence of a candidate fact."""
    m=_source_map(c,sources)
    if not all(isinstance(v,str) and v.strip() for v in [claim_id,subject_id,predicate,original_text]) or not isinstance(refs,list) or not refs:raise ValueError("incomplete candidate")
    locators=[]; ids=[]; refs_out=[]
    for ref in refs:
        s=m.get(ref.get("sourceId"))
        if not s or s["type"] in {"jd","design_reference","company"}:raise PermissionError("not a career evidence source")
        seg=next((x for x in s["segments"] if x["locator"]==ref.get("locator")),None)
        if seg is None or not isinstance(ref.get("quote"),str) or not ref["quote"].strip() or ref["quote"] not in seg["text"]:raise ValueError("evidence quote does not resolve")
        ids.append(s["sourceId"]);locators.append(s["sourceId"]+":"+seg["locator"])
        refs_out.append({"sourceId":s["sourceId"],"locator":seg["locator"],"quote":ref["quote"],"sourceHash":s["contentHash"]})
    return {"schemaVersion":"1.0","claimId":claim_id,"subjectId":subject_id,"predicate":predicate,"value":deepcopy(value),"originalText":original_text,"sourceIds":list(dict.fromkeys(ids)),"locators":list(dict.fromkeys(locators)),"evidenceRefs":refs_out,"verificationStatus":"extracted_pending","semanticReview":False,**_metadata(metadata)}
def propose(c,profile_version,fact,proposal_id,version="1"):
    require_operation(c,"propose")
    if not profile_version or not proposal_id or fact.get("verificationStatus")!="extracted_pending":raise ValueError("invalid pending proposal")
    return {"proposalId":proposal_id,"version":version,"scope":"confirm_fact","taskId":c["taskId"],"profileVersion":profile_version,"inputHash":digest({"task":c,"profileVersion":profile_version,"fact":fact}),"claimId":fact["claimId"],"proposedText":fact["originalText"]}
def decide(c,profile_version,fact,proposal,decision,sources):
    """Only explicit approval + semantic review by the caller can admit a fact.
    Neither hash nor boolean verifies truth independently."""
    require_operation(c,"confirm_fact")
    expected=propose(c,profile_version,fact,proposal["proposalId"],proposal["version"])
    if expected!=proposal:raise ValueError("stale or modified proposal")
    if any(decision.get(k)!=v for k,v in {"proposalId":proposal["proposalId"],"proposalVersion":proposal["version"],"inputHash":proposal["inputHash"],"scope":"confirm_fact"}.items()):
        raise ValueError("decision not bound to exact proposal")
    if decision.get("state")!="accepted" or decision.get("factConfirmed") is not True or decision.get("semanticReviewed") is not True:raise PermissionError("explicit factual confirmation and semantic review required")
    rebuilt=candidate(c,sources,claim_id=fact["claimId"],subject_id=fact["subjectId"],predicate=fact["predicate"],value=fact["value"],original_text=fact["originalText"],refs=fact["evidenceRefs"],metadata={k:fact[k] for k in META_KEYS if k in fact})
    if rebuilt!=fact:raise ValueError("evidence or candidate changed")
    if not isinstance(decision.get("decisionId"),str) or not decision["decisionId"].strip():raise ValueError("decision identity required")
    confirmed=deepcopy(fact)
    confirmed.update(verificationStatus="user_confirmed",semanticReview=True)
    confirmed["confirmation"]={"decisionId":decision["decisionId"],"inputHash":proposal["inputHash"],"taskId":c["taskId"],"contractHash":digest(c),"profileVersion":profile_version,"factHash":digest(confirmed),"method":"explicit_user_confirmation; not independent verification"}
    return confirmed
def verify_confirmation(f):
    conf=f.get("confirmation",{})
    body={k:v for k,v in f.items() if k!="confirmation"}
    return f.get("verificationStatus")=="user_confirmed" and f.get("semanticReview") is True and bool(conf.get("decisionId")) and conf.get("factHash")==digest(body)
def compare_updates(profile,facts):
    active=[x for x in profile["claims"] if not x.get("supersededBy")]
    seen={x["claimId"] for x in profile["claims"]}
    rows=[]
    for f in facts:
        if f["claimId"] in seen:
            rows.append({"claimId":f["claimId"],"action":"SKIP","reason":"claim ID already used"});continue
        seen.add(f["claimId"])
        similar=[x for x in active if x.get("subjectId")==f.get("subjectId") and x.get("predicate")==f.get("predicate")]
        duplicate=next((x for x in similar if x.get("value")==f.get("value") and x.get("date")==f.get("date") and x.get("recordKey")==f.get("recordKey")),None)
        conflict=next((x for x in similar if f.get("recordKey") and x.get("recordKey")==f["recordKey"]),None)
        if f.get("supersedes"):
            prior=next((x for x in similar if x["claimId"]==f["supersedes"]),None)
            rows.append({"claimId":f["claimId"],"action":"UPDATE" if prior else "CONFLICT","priorClaimId":f["supersedes"],"reason":"explicit correction; separate approval path required"})
        elif duplicate:
            rows.append({"claimId":f["claimId"],"action":"DUPLICATE","priorClaimId":duplicate["claimId"],"reason":"same explicit identity/value/date"})
        elif conflict:
            rows.append({"claimId":f["claimId"],"action":"CONFLICT","priorClaimId":conflict["claimId"],"reason":"same explicit record key; review required"})
        else:
            rows.append({"claimId":f["claimId"],"action":"ADD","reason":"distinct record; semantic review still required"})
            active.append(f)
    return rows
def _check_new(c,profile,f):
    conf=f.get("confirmation",{})
    if not verify_confirmation(f) or conf.get("contractHash")!=digest(c) or conf.get("profileVersion")!=profile["version"]:
        raise ValueError("unconfirmed, changed or stale update")
def update_profile(c,profile,facts,next_version):
    require_operation(c,"update_profile")
    if not next_version or next_version==profile.get("version"):raise ValueError("new version required")
    if any(r["action"]!="ADD" for r in compare_updates(profile,facts)):raise ValueError("duplicate/conflict/correction needs review")
    out=deepcopy(profile)
    for f in facts:
        _check_new(c,profile,f);out["claims"].append(deepcopy(f))
    out["parentVersion"]=profile["version"];out["version"]=next_version
    return out
def correct_profile(c,profile,replacement,next_version,variants=()):
    require_operation(c,"update_profile")
    if not next_version or next_version==profile.get("version"):raise ValueError("new version required")
    _check_new(c,profile,replacement)
    if not replacement.get("supersedes"):raise ValueError("explicit old claim ID required")
    rows=compare_updates(profile,[replacement])
    if rows[0]["action"]!="UPDATE":raise ValueError("invalid correction")
    old=next(x for x in profile["claims"] if x["claimId"]==replacement["supersedes"])
    if old.get("recordKey")!=replacement.get("recordKey"):raise ValueError("correction changes record identity")
    out=deepcopy(profile)
    for f in out["claims"]:
        if f["claimId"]==old["claimId"]:f["supersededBy"]=replacement["claimId"]
    out["claims"].append(deepcopy(replacement))
    out["parentVersion"]=profile["version"];out["version"]=next_version
    affected=[v["variantId"] for v in variants if any(e.get("claimId")==old["claimId"] or old["claimId"] in e.get("claimIds",[]) for e in v.get("entries",[]))]
    return {"profile":out,"affectedVariants":affected,"status":"PARTIAL"}
def master_cv(c,profile,claim_ids,version):
    require_operation(c,"create_master")
    if not version:raise ValueError("version required")
    return {"schemaVersion":"1.0","cvId":"master","profileVersion":profile["version"],"selectedClaimIds":claim_ids[:],"locale":c["outputLocale"],"version":version,"entries":select(profile,claim_ids)}
def tailored_cv(c,profile,master,job_id,ids,variant_id):
    require_operation(c,"create_variant")
    if master["profileVersion"]!=profile["version"] or not job_id or not variant_id:raise ValueError("stale base or missing job identity")
    # A tailored view may draw on approved profile facts beyond the master selection.
    return {"schemaVersion":"1.0","variantId":variant_id,"baseProfileVersion":profile["version"],"baseMasterCvVersion":master["version"],"jobId":job_id,"entries":select(profile,ids)}
