"""Generate new, evidence-linked linear documents from reviewed exact claims.
Only synthetic inputs in repository tests; write user documents outside repository.
PDF is an optional local conversion of the generated DOCX, never an uploaded original.
"""
from pathlib import Path
import html, io, json, os, re, shutil, subprocess, tempfile, zipfile
import xml.etree.ElementTree as ET
from adapters.local_sources import parse_bytes

ELIGIBLE={"user_confirmed","document_verified","derived"}
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REPO=Path(__file__).resolve().parents[1]
def select(profile, selection):
    claims=profile.get("claims",[])
    mapping={}
    for c in claims:
        i=c.get("claimId")
        if not isinstance(i,str) or not i or i in mapping:
            raise ValueError("duplicate or missing claim ID")
        mapping[i]=c
    if len(selection)!=len(set(selection)):
        raise ValueError("duplicate selected claim")
    out=[]
    for i in selection:
        c=mapping.get(i,{})
        if c.get("supersededBy") or c.get("verificationStatus") not in ELIGIBLE or c.get("semanticReview") is not True:
            raise ValueError("unreviewed claim")
        if not any(isinstance(x,str) and x.strip() for x in c.get("sourceIds",[])) or not any(isinstance(x,str) and x.strip() for x in c.get("locators",[])):
            raise ValueError("missing evidence reference")
        text=c.get("originalText")
        if not isinstance(text,str) or not text.strip():
            raise ValueError("missing reviewed text")
        if any(ord(ch)<32 and ch not in "\t\n\r" for ch in text):
            raise ValueError("unsupported control character")
        out.append({"claimId":i,"text":text})
    return out
def _rtl(locale): return bool(re.match(r"^(ar|fa|he|ur)(-|$)",locale,re.I))
def _label(locale): return "السيرة الذاتية" if _rtl(locale) else "Curriculum Vitae"
def _paragraph(text, rtl=False, heading=False, color="1F4E79", size=22):
    # preserve newlines and tabs as OOXML break/tab elements.
    text_xml="".join('<w:br/>' if x=="\n" else '<w:tab/>' if x=="\t" else '<w:t xml:space="preserve">'+html.escape(x)+'</w:t>' for x in re.split(r"(\n|\t)",text.replace("\r\n","\n").replace("\r","\n")) if x)
    pp=('<w:bidi/>' if rtl else "")+('<w:jc w:val="center"/><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="4" w:space="5" w:color="D9E2F3"/></w:pBdr>' if heading else "")
    rp=('<w:rtl/>' if rtl else "")+('<w:b/><w:bCs/><w:color w:val="'+color+'"/>' if heading else "")+f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    return f'<w:p><w:pPr>{pp}</w:pPr><w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>{rp}</w:rPr>{text_xml}</w:r></w:p>'
def make_docx(entries,locale="en",style="classic",page="A4",font_pt=11):
    if not 9<=font_pt<=14 or page not in {"A4","Letter"} or style not in {"classic","ats"}:
        raise ValueError("invalid design settings")
    rtl=_rtl(locale); color="1F4E79" if style=="classic" else "222222"
    page_size=(11906,16838) if page=="A4" else (12240,15840)
    body=_paragraph(_label(locale),rtl,True,color,32)+"".join(_paragraph(e["text"],rtl,size=int(font_pt*2)) for e in entries)
    body+=f'<w:sectPr><w:pgSz w:w="{page_size[0]}" w:h="{page_size[1]}"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>'
    parts={
        "[Content_Types].xml":'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels":'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/document.xml":f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>',
    }
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,text in parts.items():
            ET.fromstring(text)
            z.writestr(name,text)
    return b.getvalue()
def make_html(entries,locale="en",style="classic"):
    e=html.escape; direction="rtl" if _rtl(locale) else "ltr"
    color="#1F4E79" if style=="classic" else "#222222"
    return ('<!doctype html><html lang="'+e(locale)+'" dir="'+direction+'"><head><meta charset="utf-8"><title>'+e(_label(locale))+'</title><style>body{font:11pt/1.5 Arial,sans-serif;margin:2cm;color:#222}h1{text-align:center;color:'+color+';border-bottom:1px solid #D9E2F3}p{white-space:pre-wrap;overflow-wrap:anywhere}@media print{p{break-inside:avoid}}</style></head><body><h1>'+e(_label(locale))+'</h1>'+''.join('<p>'+e(x["text"])+'</p>' for x in entries)+'</body></html>').encode("utf-8")
def _write_new(directory,name,data):
    directory=Path(directory).resolve(strict=True)
    if not directory.is_dir() or directory.is_relative_to(REPO):
        raise ValueError("choose a private output directory outside repository")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}",name):
        raise ValueError("unsafe output filename")
    dest=directory/name
    with dest.open("xb") as f:
        f.write(data)
    return dest
def export(profile,selection,directory,*,authorized=False,stem="resume-v1",locale="en",style="classic",formats=("docx","html","txt","md"),allow_local_pdf=False,include_contact=False):
    if not authorized: raise PermissionError("explicit export authorization required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}",stem): raise ValueError("unsafe stem")
    if len(set(formats))!=len(formats) or set(formats)-{"docx","html","txt","md","json","pdf"}:
        raise ValueError("unsupported or duplicate format")
    if style not in {"classic","ats"}: raise ValueError("unknown style")
    directory=Path(directory).resolve(strict=True)
    if not directory.is_dir() or directory.is_relative_to(REPO): raise ValueError("private directory outside repository required")
    entries=select(profile,selection)
    if not entries: raise ValueError("no approved claims")
    contact_predicates={"email","phone","location","website","portfolio_url","linkedin_url","github_url","contact"}
    for c in profile["claims"]:
        if c["claimId"] not in selection: continue
        is_contact=c.get("predicate") in contact_predicates
        if c.get("sensitivity") in {"restricted","sensitive"} or c.get("sensitivity") in {"private","contact"} and not is_contact:
            raise PermissionError("restricted/private non-contact fields not allowed")
        if is_contact and include_contact is not True: raise PermissionError("contact inclusion requires explicit consent")
    text=_label(locale)+"\n\n"+"\n\n".join(e["text"] for e in entries)+"\n"
    docx=make_docx(entries,locale,style)
    # XML-level comparison including line breaks; this is not native rendering.
    with zipfile.ZipFile(io.BytesIO(docx)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
    ns="{"+W+"}"
    extracted=[]
    for p in root.iter(ns+"p"):
        extracted.append("".join((n.text or "") if n.tag==ns+"t" else "\n" if n.tag==ns+"br" else "\t" if n.tag==ns+"tab" else "" for n in p.iter()))
    expected=[_label(locale)]+[e["text"].replace("\r\n","\n").replace("\r","\n") for e in entries]
    if extracted!=expected: raise ValueError("DOCX content roundtrip failed")
    blobs={"docx":docx,"html":make_html(entries,locale,style),"txt":text.encode(),"md":("# "+text).encode(),"json":json.dumps({"schemaVersion":"1.0","locale":locale,"entries":[{"text":e["text"]} for e in entries]},ensure_ascii=False,indent=2).encode()}
    report={"files":[],"checks":{"claimSelection":"PASS","docxXmlRoundtrip":"PASS","nativeVisualReview":"NOT_RUN","pdf":"NOT_APPLICABLE","commercialATS":"NOT_RUN"},"limitations":["linear prototype: section layouts, actual hyperlinks, multi-column design, Word rendering and font availability not validated; no automatic semantic claim verification"]}
    if "pdf" in formats:
        if not allow_local_pdf:
            report["checks"]["pdf"]="BLOCKED"
            report["limitations"].append("explicit local PDF conversion authorization required")
        else:
            binary=shutil.which("soffice") or shutil.which("libreoffice")
            if not binary:
                report["checks"]["pdf"]="BLOCKED"; report["limitations"].append("local LibreOffice not available")
            else:
                try:
                    with tempfile.TemporaryDirectory() as td:
                        d=Path(td); src=d/"resume.docx"; src.write_bytes(docx)
                        subprocess.run([binary,"-env:UserInstallation="+(d/"lo-profile").as_uri(),"--headless","--convert-to","pdf","--outdir",str(d),str(src)],check=True,timeout=90,capture_output=True)
                        pdf=(d/"resume.pdf").read_bytes()
                        if not pdf.startswith(b"%PDF-"): raise ValueError("invalid PDF")
                        blobs["pdf"]=pdf
                        parsed=parse_bytes(pdf,".pdf")
                        combined=" ".join(s["text"] for s in parsed["segments"])
                        norm=lambda x:" ".join(x.split())
                        missing=[i for i,e in enumerate(entries) if norm(e["text"]) not in norm(combined)]
                        report["checks"]["pdf"]="PARTIAL"
                        report["pdfExtraction"]={"status":parsed["status"],"missingEntryIndices":missing}
                        report["limitations"].append("PDF converted; visual QA NOT_RUN; parser may not preserve RTL or reading order")
                except (OSError,subprocess.SubprocessError,ValueError):
                    report["checks"]["pdf"]="BLOCKED";report["limitations"].append("local PDF conversion failed")
    # Preflight collisions before writing any file; exclusive creation also guards race.
    for ext in formats:
        if ext in blobs and (directory/(stem+"."+ext)).exists(): raise FileExistsError("output already exists")
    for ext in formats:
        if ext in blobs:
            p=_write_new(directory,stem+"."+ext,blobs[ext]);report["files"].append({"name":p.name,"bytes":len(blobs[ext])})
    report["status"]="PARTIAL"
    return report
