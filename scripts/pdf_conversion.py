"""Optional offline conversion of generated documents; no installation or upload."""
from pathlib import Path
import shutil,subprocess,tempfile,unicodedata,re
from adapters.local_sources import parse_bytes

def _normalize(s):
    return " ".join(unicodedata.normalize("NFC",s).split())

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
            actual=_normalize(" ".join(s["text"] for s in parsed.get("segments",[])))
            missing=[];out_of_order=[];cursor=0
            for i,t in enumerate(expected):
                token=_normalize(t)
                pos=actual.find(token,cursor)
                if not token or pos<0:
                    (out_of_order if token and token in actual else missing).append(i)
                else:cursor=pos+len(token)
            report["extraction"]={"status":parsed["status"],"missingEntryIndices":missing,"outOfOrderIndices":out_of_order,
                "orderedPresence":"NOT_RUN" if parsed["status"]=="BLOCKED" else "FAIL" if missing or out_of_order else "PASS"}
            report["limitations"].append("ordered text presence is not visual review; Arabic extraction may differ from logical order")
            return data,report
    except (OSError,ValueError,subprocess.SubprocessError):
        report["limitations"].append("local PDF conversion failed")
        return None,report
