"""Conservative JSON Resume interchange; input stays private and pending."""
import json,copy,hashlib
MAX=16*1024*1024
TOP={"basics","work","volunteer","education","awards","certificates","publications","skills","languages","interests","references","projects","meta","$schema"}
def ingest(data,*,authorized=False):
    if not authorized:raise PermissionError("explicit private import permission required")
    if not isinstance(data,bytes) or len(data)>MAX:raise ValueError("invalid or oversized JSON Resume")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate JSON key")
            result[k]=v
        return result
    obj=json.loads(data.decode("utf-8-sig"),object_pairs_hook=unique)
    if not isinstance(obj,dict):raise ValueError("JSON Resume object required")
    segments=[]
    def walk(v,path,depth=0):
        if depth>20 or len(segments)>=10000:raise ValueError("structure bound exceeded")
        if isinstance(v,dict):
            for k,x in v.items():walk(x,path+"/"+k.replace("~","~0").replace("/","~1"),depth+1)
        elif isinstance(v,list):
            for i,x in enumerate(v):walk(x,path+"/"+str(i),depth+1)
        elif isinstance(v,(str,int,float,bool)) and v is not None:
            if isinstance(v,str) and not v.strip():return
            segments.append({"locator":path,"text":v if isinstance(v,str) else json.dumps(v,allow_nan=False),"state":"extracted_pending"})
    for k in obj:
        if k in TOP and k not in {"meta","$schema"}:walk(obj[k],"/"+k)
    return {"status":"PARTIAL","rawPrivate":copy.deepcopy(obj),"sourceHash":hashlib.sha256(data).hexdigest(),"segments":segments,"unmappedTopLevel":[k for k in obj if k not in TOP],
            "limitations":["no schema-compliance or identity verification; all extracted fields pending review","rawPrivate retains unknown extension fields; never expose in public packages or automatically treat as facts"]}
def reexport_original(record,*,authorized=False):
    if not authorized:raise PermissionError("explicit private export permission required")
    return json.dumps(record["rawPrivate"],ensure_ascii=False,indent=2,allow_nan=False).encode("utf-8")
