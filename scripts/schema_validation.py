"""Optional offline Draft 2020-12 validation. No auto-install or network refs."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]/"schemas"
def validate_record(kind,record):
    if not isinstance(kind,str) or not re.fullmatch(r"[a-z][a-z-]+",kind):raise ValueError("invalid schema name")
    p=ROOT/(kind+".schema.json")
    if not p.is_file():raise ValueError("unknown schema")
    try:from jsonschema import Draft202012Validator
    except ImportError:return {"status":"BLOCKED","errors":["optional jsonschema unavailable"]}
    s=json.loads(p.read_text(encoding="utf-8"))
    def local(obj):
        if isinstance(obj,dict):
            for k,v in obj.items():
                if k in ("$ref","$dynamicRef") and (not isinstance(v,str) or not v.startswith("#")):raise ValueError("remote reference forbidden")
                local(v)
        elif isinstance(obj,list):
            for v in obj:local(v)
    local(s)
    Draft202012Validator.check_schema(s)
    errors=[{"path":"/"+"/".join(map(str,e.absolute_path)),"rule":str(e.validator)} for e in Draft202012Validator(s).iter_errors(record)]
    if not errors and kind=="career-profile":
        claims=record["claims"]; ids=[c["claimId"] for c in claims]
        if len(ids)!=len(set(ids)):errors.append({"path":"/claims","rule":"unique claim IDs"})
        byid={c["claimId"]:c for c in claims}
        for c in claims:
            for key,reverse in (("supersedes","supersededBy"),("supersededBy","supersedes")):
                if key in c:
                    other=byid.get(c[key])
                    if not other or other.get(reverse)!=c["claimId"] or other["claimId"]==c["claimId"]:errors.append({"path":"/claims","rule":"supersession links"})
            seen=set();node=c
            while node.get("supersededBy") in byid:
                if node["claimId"] in seen:
                    errors.append({"path":"/claims","rule":"supersession cycle"});break
                seen.add(node["claimId"]);node=byid[node["supersededBy"]]
    return {"status":"FAIL" if errors else "PASS","errors":errors}
