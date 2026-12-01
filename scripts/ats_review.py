"""Internal ATS diagnostics, separate axes; no commercial score."""
import io,re,zipfile,unicodedata
from adapters.local_sources import parse_bytes,_open_zip,_xml,W
def _norm(s):return " ".join(unicodedata.normalize("NFC",s).split())
def audit(data,suffix,expected_fields,*,job_matrix=None):
    if not isinstance(expected_fields,list) or not expected_fields:raise ValueError("expected fields required")
    ids=[e["id"] for e in expected_fields]
    if len(ids)!=len(set(ids)) or any(not isinstance(e.get("text"),str) or not e["text"].strip() for e in expected_fields):raise ValueError("invalid field inventory")
    if suffix not in {".docx",".pdf"}:raise ValueError("audit actual DOCX or PDF separately")
    parsed=parse_bytes(data,suffix)
    actual=_norm(" ".join(s["text"] for s in parsed["segments"]))
    cursor=0;found=[];missing=[];disordered=[];risks=[]
    if parsed["segments"]:
        for e in expected_fields:
            t=_norm(e["text"]);p=actual.find(t,cursor)
            if p>=0:found.append(e["id"]);cursor=p+len(t)
            elif t in actual:disordered.append(e["id"])
            else:missing.append(e["id"])
    if suffix==".docx":
        try:
            with _open_zip(data) as z:
                for name in z.namelist():
                    if name.startswith("word/") and name.endswith(".xml") and not name.startswith("word/theme/"):
                        root=_xml(z.read(name))
                        for tag,label in [("vanish","hidden-text-property"),("webHidden","web-hidden-text-property"),("tbl","tables"),("txbxContent","text-box"),("drawing","drawing")]:
                            if any(True for _ in root.iter(W+tag)):risks.append(label)
                        if any(int(n.get(W+"num","1"))>1 for n in root.iter(W+"cols")):risks.append("multiple-columns")
                        if name.startswith(("word/header","word/footer")):risks.append("header-footer-content")
                        if any(True for _ in root.iter(W+"hyperlink")):risks.append("hyperlink-target-review")
        except (ValueError,KeyError,zipfile.BadZipFile):risks.append("structure-unreadable")
    if not parsed["segments"]:status="NOT_RUN" if parsed["status"]=="BLOCKED" else "PARTIAL"
    elif missing or disordered or any(x in risks for x in ["hidden-text-property","web-hidden-text-property"]):status="FAIL"
    else:status="PARTIAL"
    return {"parseability":{"status":status,"parserStatus":parsed["status"],"expectedCount":len(ids),"orderedFound":found,"missing":missing,"outOfOrder":disordered,"structureRisks":sorted(set(risks)),"limitations":parsed["limitations"]+["known-field presence, not autonomous field extraction or commercial ATS certification"]},"match":job_matrix if job_matrix is not None else {"status":"NOT_APPLICABLE","reason":"no reviewed job matrix"},"humanReadability":{"status":"NOT_RUN","reason":"actual rendered pages require review"}}
