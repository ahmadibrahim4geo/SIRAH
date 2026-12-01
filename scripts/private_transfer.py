"""Explicit, private and lossless profile transfer; integrity check is not encryption."""
import json,copy
from pathlib import Path
from scripts.advisory_session import digest,source_digest,verify_confirmation
from scripts.evidence_export import validate_evidence
from scripts.document_export import _write_new,REPO
MAX_TRANSFER=32*1024*1024
def _check(profile,sources):
    if not isinstance(profile,dict) or not profile.get("profileId") or not profile.get("version") or not isinstance(profile.get("claims"),list):raise ValueError("invalid profile")
    ids=[f["claimId"] for f in profile["claims"]]
    if len(set(ids))!=len(ids):raise ValueError("duplicate facts")
    source_ids=[s["sourceId"] for s in sources]
    if len(set(source_ids))!=len(source_ids):raise ValueError("duplicate sources")
    for s in sources:
        if s.get("hashVersion")!="2" or s.get("ownerConsent") is not True or s.get("accessStatus")!="READ" or source_digest(s)!=s.get("contentHash"):raise ValueError("unreviewed or changed source")
    active=[]
    for f in profile["claims"]:
        if f.get("verificationStatus")=="user_confirmed" and not f.get("supersededBy"):
            if not verify_confirmation(f):raise ValueError("legacy or changed confirmed record requires review")
            active.append(f["claimId"])
    validate_evidence(profile,active,sources)
def pack(profile,sources,*,authorized=False,include_private=False):
    if not authorized or not include_private:raise PermissionError("explicit consent to private data transfer required")
    _check(profile,sources)
    body={"format":"sirah-private-profile","version":"1.0","profile":copy.deepcopy(profile),"sources":copy.deepcopy(sources)}
    out=json.dumps({**body,"integrityHash":digest(body)},ensure_ascii=False,indent=2,allow_nan=False).encode("utf-8")
    if len(out)>MAX_TRANSFER:raise ValueError("transfer size limit")
    return out
def unpack(data,*,authorized=False):
    if not authorized:raise PermissionError("explicit private import authorization required")
    if not isinstance(data,bytes) or len(data)>MAX_TRANSFER:raise ValueError("transfer size limit")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    body=json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    h=body.pop("integrityHash",None)
    if body.get("format")!="sirah-private-profile" or body.get("version")!="1.0" or digest(body)!=h:raise ValueError("invalid or changed transfer")
    _check(body["profile"],body["sources"])
    return {"profile":body["profile"],"sources":body["sources"],"status":"PASS_INTEGRITY_ONLY","limitations":["private plaintext; not encrypted, signed or independently semantically verified","actual host import and persistence require permission"]}
def export_private(profile,sources,directory,*,authorized=False,include_private=False,filename="career-profile.private.json"):
    data=pack(profile,sources,authorized=authorized,include_private=include_private)
    if not filename.endswith(".private.json"):raise ValueError("private filename marker required")
    return _write_new(directory,filename,data)
