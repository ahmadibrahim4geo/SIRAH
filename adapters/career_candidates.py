"""Conservative structured candidates; never automatic approved claims."""
import re

KINDS = {
    "certificate of completion":"completion",
    "course completion":"completion",
    "certificate of attendance":"attendance",
    "شهادة إتمام":"completion",
    "شهادة حضور":"attendance",
}
FIELDS = {
    "title":"titleOriginal","course":"titleOriginal","اسم الدورة":"titleOriginal",
    "issuer":"issuer","جهة الإصدار":"issuer","holder":"holder","الاسم":"holder",
    "completion date":"completionDate","تاريخ الإتمام":"completionDate",
    "issue date":"issueDate","تاريخ الإصدار":"issueDate",
    "expiry date":"expiryDate","تاريخ الانتهاء":"expiryDate",
    "start date":"validityStart","end date":"validityEnd","duration":"duration",
}
def credential_candidate(segments, expected_holder=None, self_report=False):
    result = {"credentialType":"unknown","fields":{},"conflicts":[],"holderMatch":"unknown",
              "authenticityStatus":"not_verified","verificationStatus":"extracted_pending",
              "origin":"user_self_report" if self_report else "document_extraction"}
    for s in segments:
        for n,line in enumerate(s["text"].splitlines(),1):
            norm = line.strip().casefold()
            locator = f'{s["locator"]}:line:{n}'
            if norm in KINDS:
                k = KINDS[norm]
                prior = result["credentialType"]
                if prior not in ("unknown",k):
                    result["conflicts"].append({"field":"credentialType","values":[prior,k],"locator":locator})
                else:
                    result["credentialType"] = k
                continue
            m = re.match(r"^\s*([^:：]+)[:：]\s*(.+?)\s*$",line)
            if not m or m[1].casefold() not in FIELDS:
                continue
            key=FIELDS[m[1].casefold()]
            value=m[2]
            old=result["fields"].get(key)
            if old and old["value"]!=value:
                result["conflicts"].append({"field":key,"values":[old["value"],value],"locator":locator})
                continue
            result["fields"][key]={"value":value,"locator":locator}
    holder=result["fields"].get("holder",{}).get("value")
    if expected_holder and holder:
        result["holderMatch"]="exact_text_match" if holder.casefold().strip()==expected_holder.casefold().strip() else "needs_review"
    result["limitations"]=["explicit labels only; dates and duration preserved verbatim; no credential validity or identity inference", "one credential per supplied segment group; split multi-credential inputs before use"]
    return result

def skill_candidates(names):
    return [{"originalName":n.strip(),"useContext":None,"proficiencySelfReported":None,
             "verificationStatus":"extracted_pending","origin":"user_self_report"}
            for n in names if isinstance(n,str) and n.strip()]
