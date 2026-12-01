"""Optional offline conversion of generated documents; no installation or upload.
Compare actual extractor outputs independently. Never reorder to match expected text."""
from pathlib import Path
import shutil,subprocess,tempfile,unicodedata,re
from adapters.local_sources import parse_bytes
DIRECTION_MARKS={ord(c):None for c in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"}
def _normalize(s):
    # Directional control characters are ignored for comparison only, not removed
    # from source/output. No sorting, transliteration or guessed token order.
    return " ".join(unicodedata.normalize("NFC",s).translate(DIRECTION_MARKS).split())
def ordered_presence(expected,text,*,parser_status="PARTIAL"):
    actual=_normalize(text)
    missing=[];out_of_order=[];cursor=0
    for i,t in enumerate(expected):
        token=_normalize(t);pos=actual.find(token,cursor)
        if not token or pos<0:(out_of_order if token and token in actual else missing).append(i)
        else:cursor=pos+len(token)
    return {"status":parser_status,"missingEntryIndices":missing,"outOfOrderIndices":out_of_order,
            "orderedPresence":"NOT_RUN" if parser_status in {"BLOCKED","NOT_RUN"} else "FAIL" if missing or out_of_order else "PASS"}
def poppler_checks(path,expected):
    binary=shutil.which("pdftotext")
    results={}
    for name,args in [("default",[]),("raw",["-raw"]),("layout",["-layout"])]:
        if not binary:
            results[name]=ordered_presence(expected,"",parser_status="NOT_RUN");continue
        try:
            run=subprocess.run([binary,*args,"-enc","UTF-8",str(path),"-"],capture_output=True,check=True,timeout=45)
            if len(run.stdout)>16*1024*1024:raise ValueError("extraction output bound")
            results[name]=ordered_presence(expected,run.stdout.decode("utf-8"),parser_status="PARTIAL")
        except (OSError,ValueError,subprocess.SubprocessError):
            results[name]=ordered_presence(expected,"",parser_status="BLOCKED")
    return results
def convert_generated_docx(document, expected, *, authorized=False):
    report={"status":"BLOCKED","nativeVisualReview":"NOT_RUN","commercialATS":"NOT_RUN","limitations":[]}
    if not authorized:
        report["limitations"].append("explicit local PDF conversion authorization required")
        return None,report
    binary=shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        report["limitations"].append("local LibreOffice unavailable")
        return None,report
    if not isinstance(document,bytes) or not document.startswith(b"PK") or len(document)>16*1024*1024:
        raise ValueError("expected bounded generated DOCX bytes")
    try:
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); src=d/"generated.docx";src.write_bytes(document)
            subprocess.run([binary,"-env:UserInstallation="+(d/"lo-profile").as_uri(),"--headless","--convert-to","pdf","--outdir",str(d),str(src)],check=True,timeout=90,capture_output=True)
            out=d/"generated.pdf"
            if not out.is_file() or out.stat().st_size>16*1024*1024:raise ValueError("invalid PDF size")
            data=out.read_bytes()
            if not data.startswith(b"%PDF-"):raise ValueError("invalid PDF header")
            report["status"]="PARTIAL"
            parsed=parse_bytes(data,".pdf")
            report["extraction"]=ordered_presence(expected," ".join(s["text"] for s in parsed.get("segments",[])),parser_status=parsed["status"])
            report["alternativeExtractors"]=poppler_checks(out,expected)
            observed=[report["extraction"]["orderedPresence"],*[x["orderedPresence"] for x in report["alternativeExtractors"].values()]]
            if "FAIL" in observed:
                report["atsReadiness"]="BLOCKED_ORDERED_EXTRACTION"
                report["limitations"].append("at least one actual extractor could not reproduce ordered fields; prefer verified linear DOCX if employer permits, and report PDF as visual copy only")
            elif "PASS" in observed:
                report["atsReadiness"]="PARTIAL_INTERNAL_EXTRACTION"
            else:report["atsReadiness"]="NOT_RUN"
            report["limitations"].append("ordered field presence is not visual review, semantic verification or commercial ATS certification; extractor disagreement is preserved")
            return data,report
    except (OSError,ValueError,subprocess.SubprocessError):
        report["limitations"].append("local PDF conversion failed")
        return None,report
