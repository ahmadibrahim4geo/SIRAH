"""Optional Tesseract OCR on one explicitly authorized image. Never auto-install."""
from pathlib import Path
import csv, io, re, shutil, subprocess, tempfile
from adapters.local_sources import _private_read
def read_image(root,relative_path,*,authorized=False,language="ara+eng"):
    if not authorized: raise PermissionError("explicit OCR authorization required")
    if not re.fullmatch(r"[a-z]{3}(?:\+[a-z]{3}){0,3}",language): raise ValueError("unsupported language expression")
    p=Path(root).resolve(strict=True)
    rel=Path(relative_path)
    if rel.is_absolute() or ".." in rel.parts: raise ValueError("relative path only")
    source=p/rel
    if source.suffix.lower() not in {".png",".jpg",".jpeg"}: raise ValueError("image only")
    raw=_private_read(p,source)
    binary=shutil.which("tesseract")
    if not binary: return {"status":"BLOCKED","segments":[],"limitations":["Tesseract not available; no OCR run"]}
    try:
        with tempfile.TemporaryDirectory() as td:
            image=Path(td)/("input"+source.suffix.lower());image.write_bytes(raw)
            run=subprocess.run([binary,str(image),"stdout","-l",language,"tsv"],timeout=45,check=True,capture_output=True)
        if len(run.stdout)>8*1024*1024: raise ValueError("OCR output too large")
        out=[]
        for r in csv.DictReader(io.StringIO(run.stdout.decode("utf-8")),delimiter="\t"):
            if r.get("level")!="5" or not r.get("text","").strip():continue
            conf=float(r["conf"])
            box=[int(r[x]) for x in ("left","top","width","height")]
            out.append({"locator":"page:"+r["page_num"]+":block:"+r["block_num"]+":line:"+r["line_num"]+":word:"+r["word_num"],"text":r["text"],"confidence":conf,"box":box,"state":"extracted_pending","lowConfidence":conf<80})
            if len(out)>=10000:break
        return {"status":"PARTIAL","segments":out,"limitations":["OCR candidates only; confidence is a tool heuristic, not factual proof; inspect names and numbers visually; no automatic credential insertion"]}
    except (OSError,subprocess.SubprocessError,UnicodeError,ValueError,KeyError):
        return {"status":"BLOCKED","segments":[],"limitations":["OCR failed or output could not be interpreted"]}
