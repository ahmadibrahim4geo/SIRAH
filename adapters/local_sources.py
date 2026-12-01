"""Read-only bounded ingestion. Records extracted text, never candidate facts.
No network, macro execution, archive extraction or automatic installation.
Use only in a private authorized workspace; not a sandbox for hostile files.
"""
from pathlib import Path, PurePosixPath
import csv, hashlib, io, json, os, re, stat, zipfile
import xml.etree.ElementTree as ET

MAX_FILE = 16 * 1024 * 1024
MAX_EXPANDED = 48 * 1024 * 1024
MAX_MEMBERS = 1500
MAX_SEGMENTS = 10000
SUPPORTED = {".txt", ".md", ".csv", ".docx", ".xlsx", ".pdf", ".png", ".jpg", ".jpeg"}
SECRET_NAMES = {".env", "credentials", "secrets", "id_rsa", "id_ed25519"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

def _link(p):
    s = p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 1024)

def _allowed_name(p):
    return not p.name.startswith(".") and p.stem.lower() not in SECRET_NAMES and not any(x in p.name.lower() for x in ("password", "secret", "credential-key"))

def _private_read(root, path):
    root = Path(root).resolve(strict=True)
    path = Path(path)
    rel = path.relative_to(root)
    current = root
    for part in rel.parts:
        current = current / part
        if _link(current) or not _allowed_name(current):
            raise ValueError("unsafe path or excluded name")
    if not path.resolve(strict=True).is_relative_to(root):
        raise ValueError("outside authorized root")
    if not path.is_file() or path.stat().st_size > MAX_FILE:
        raise ValueError("not a bounded regular file")
    with path.open("rb") as f:
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("file exceeds limit")
    return data

def _xml(data):
    # OOXML is expected to be UTF-8. Reject DTD/entity declarations and NUL
    # (including UTF-16 encodings) rather than allowing alternate parsing.
    if b"\x00" in data or re.search(br"<!\s*(DOCTYPE|ENTITY)", data, re.I):
        raise ValueError("unsafe or unsupported XML")
    return ET.fromstring(data)

def _open_zip(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    members = z.infolist()
    names = [m.filename for m in members]
    if len(members) > MAX_MEMBERS or sum(m.file_size for m in members) > MAX_EXPANDED or len(names) != len(set(names)):
        z.close()
        raise ValueError("archive exceeds bounds or has duplicate entries")
    for m in members:
        p = PurePosixPath(m.filename)
        if p.is_absolute() or ".." in p.parts or "\\" in m.filename or ":" in m.filename or stat.S_ISLNK(m.external_attr >> 16) or m.flag_bits & 1:
            z.close()
            raise ValueError("unsafe archive member")
        if "vbaproject" in m.filename.lower() or "/embeddings/" in m.filename.lower():
            z.close()
            raise ValueError("embedded executable/macro content not supported")
    return z

def _segment(locator, text, **extra):
    return {"locator": locator, "text": text, "state": "extracted_pending", **extra}

def _docx(data):
    with _open_zip(data) as z:
        root = _xml(z.read("word/document.xml"))
        body = root.find(W+"body")
        if body is None:
            raise ValueError("missing document body")
        out = []
        for i, p in enumerate(body.iter(W+"p"), 1):
            text = "".join(n.text or "" for n in p.iter(W+"t"))
            if text.strip():
                out.append(_segment(f"document.xml:paragraph:{i}", text))
        risks = []
        if any(True for _ in root.iter(W+"tbl")):
            risks.append("tables: reading order needs review")
        if any(True for _ in root.iter(W+"vanish")):
            risks.append("hidden text property present; inspect before authoring")
        if any(True for _ in root.iter(W+"drawing")):
            risks.append("drawings not extracted")
        if any(n.startswith(("word/header", "word/footer", "word/footnotes", "word/endnotes")) for n in z.namelist()):
            risks.append("headers/footers/notes not extracted")
        if any(True for _ in root.iter(W+"hyperlink")):
            risks.append("hyperlink display text only; targets not extracted")
        if any(True for _ in root.iter(W+"ins")) or any(True for _ in root.iter(W+"del")):
            risks.append("tracked changes require separate review")
        return out, risks

def _xlsx(data):
    with _open_zip(data) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(n.text or "" for n in si.iter(S+"t")) for si in _xml(z.read("xl/sharedStrings.xml")).iter(S+"si")]
        sheets = [n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)]
        out = []
        for name in sorted(sheets):
            for c in _xml(z.read(name)).iter(S+"c"):
                ref = c.get("r", "?")
                typ = c.get("t")
                v = c.find(S+"v")
                val = v.text if v is not None else ""
                if typ == "s":
                    val = shared[int(val)]
                elif typ == "inlineStr":
                    val = "".join(n.text or "" for n in c.iter(S+"t"))
                formula = c.find(S+"f") is not None
                if val or formula:
                    out.append(_segment(f"{name}:{ref}", val or "", cellType=typ or "raw", formulaPresent=formula))
        return out, ["raw cells only; sheet names, style-based dates, formula evaluation and hidden-sheet semantics not resolved; no personal attribution"]

def parse_bytes(data, suffix):
    suffix = suffix.lower()
    if len(data) > MAX_FILE:
        return {"status":"BLOCKED","segments":[],"limitations":["file exceeds size limit"]}
    try:
        risks = []
        if suffix in {".txt", ".md"}:
            out = [_segment(f"line:{i}", t) for i,t in enumerate(data.decode("utf-8-sig").splitlines(),1) if t.strip()]
        elif suffix == ".csv":
            out = []
            for rownum,row in enumerate(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")),1):
                for col,t in enumerate(row,1):
                    if t:
                        out.append(_segment(f"row:{rownum}:column:{col}",t))
            risks = ["CSV fields are strings; no formula execution or attribution"]
        elif suffix == ".docx":
            out,risks = _docx(data)
        elif suffix == ".xlsx":
            out,risks = _xlsx(data)
        elif suffix == ".pdf":
            try:
                import pypdf
            except ImportError:
                return {"status":"BLOCKED","segments":[],"limitations":["optional pypdf not installed; upload text or use authorized host parser"]}
            reader = pypdf.PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted:
                return {"status":"BLOCKED","segments":[],"limitations":["encrypted PDF; no password guessing"]}
            out = []
            for i,page in enumerate(reader.pages[:100],1):
                text = page.extract_text() or ""
                if text.strip():
                    out.append(_segment(f"page:{i}",text))
                else:
                    risks.append(f"page {i}: no extractable text; OCR NOT_RUN")
            if len(reader.pages)>100:
                risks.append("page limit reached")
            risks.append("PDF extraction does not establish visual reading order")
        elif suffix in {".png",".jpg",".jpeg"}:
            return {"status":"BLOCKED","segments":[],"limitations":["image OCR not enabled; use an authorized host OCR or supply text; no guessing"]}
        else:
            return {"status":"NOT_APPLICABLE","segments":[],"limitations":["unsupported type"]}
        if len(out)>MAX_SEGMENTS:
            risks.append("segment limit reached")
        out = out[:MAX_SEGMENTS]
        return {"status":"PARTIAL" if risks or not out else "PASS","segments":out,"limitations":risks + ([] if out else ["no extractable text"])}
    except Exception as exc:
        return {"status":"BLOCKED","segments":[],"limitations":["parse failed: "+type(exc).__name__]}

def inventory(root, *, authorized=False, recursive=False, max_entries=250, max_total_bytes=64*1024*1024):
    if not authorized:
        raise PermissionError("explicit source authorization required")
    root = Path(root)
    if _link(root):
        raise ValueError("linked root not accepted")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("expected an authorized directory")
    if not 1 <= max_entries <= 1000 or not 1 <= max_total_bytes <= 128*1024*1024:
        raise ValueError("invalid bounds")
    records = []
    stack = [root]
    remaining = max_total_bytes
    truncated = False
    while stack:
        directory = stack.pop()
        try:
            if _link(directory) or not directory.resolve(strict=True).is_relative_to(root):
                continue
            # Stream rather than materialize an unbounded directory listing.
            with os.scandir(directory) as scan:
                for ent in scan:
                    if len(records) >= max_entries:
                        truncated = True
                        break
                    p = Path(ent.path)
                    rel = p.relative_to(root).as_posix()
                    item = {"locator":rel,"status":"SKIP","segments":[]}
                    try:
                        if _link(p) or not _allowed_name(p):
                            item["reason"] = "link/reparse point or excluded name"
                        elif p.is_dir():
                            item["reason"] = "directory"
                            if recursive:
                                stack.append(p)
                        elif p.suffix.lower() not in SUPPORTED:
                            item["reason"] = "unsupported type"
                        elif p.stat().st_size > remaining or p.stat().st_size > MAX_FILE:
                            item["reason"] = "size limit"
                        else:
                            data = _private_read(root,p)
                            remaining -= len(data)
                            item.update(size=len(data),sha256=hashlib.sha256(data).hexdigest(),**parse_bytes(data,p.suffix))
                    except (OSError,ValueError) as exc:
                        item.update(status="BLOCKED",reason=type(exc).__name__)
                    records.append(item)
            if truncated:
                break
        except OSError:
            records.append({"locator":directory.relative_to(root).as_posix(),"status":"BLOCKED","reason":"directory access failed","segments":[]})
            if len(records)>=max_entries:
                truncated=True
                break
    limitations = ["read-only extraction; user attribution and semantic verification pending", "not a hostile-file sandbox; OS-level isolation required for hostile sources"]
    if truncated: limitations.append("entry limit reached; incomplete inventory")
    return {"status":"PARTIAL" if truncated or any(r["status"] in {"BLOCKED","PARTIAL","SKIP"} for r in records) else "PASS","records":records,"limitations":limitations}


def duplicate_inventory(records):
    """Exact-byte duplicates only; never delete sources or merge career facts."""
    groups={}
    for r in records:
        h=r.get("sha256")
        if isinstance(h,str) and re.fullmatch(r"[a-f0-9]{64}",h):
            groups.setdefault(h,[]).append(r["locator"])
    return [{"sha256":h,"locators":locs,"action":"DUPLICATE_BYTES_REVIEW"} for h,locs in groups.items() if len(locs)>1]
