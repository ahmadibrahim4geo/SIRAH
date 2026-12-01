"""Evidence-linked structured resumes with original SIRAH templates.
Content must already be reviewed; layout never rewrites claims.
No source CV, contact data, or private metadata in template files.
"""
from pathlib import Path
import html,io,json,re,zipfile,urllib.parse
from scripts.safe_markdown import literal
import xml.etree.ElementTree as ET
from scripts.document_export import select,_write_new,_rtl
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS="{"+W+"}"
LABELS={
"name":("Name","الاسم"),"headline":("Professional title","المسمى المهني"),
"summary":("Professional Summary","الملخص المهني"),
"expertise":("Specialized Expertise","التخصصات المهنية"),
"skills":("Technical Skills","المهارات التقنية"),
"experience":("Professional Experience","الخبرات المهنية"),
"education":("Education","التعليم"),"projects":("Selected Projects","المشروعات المختارة"),
"software":("Software & Tools","البرامج والأدوات"),
"certificates":("Certificates & Training","الشهادات والتدريب"),
"publications":("Publications & Research","الأبحاث والمنشورات"),
"languages":("Languages","اللغات"),"volunteering":("Volunteering","العمل التطوعي"),
"awards":("Achievements & Awards","الإنجازات والجوائز"),
"portfolio":("Portfolio","نماذج الأعمال"),
}
CONTACT_PREDICATES={"email","phone","location","website","portfolio_url","linkedin_url","github_url","contact"}
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL="http://schemas.openxmlformats.org/package/2006/relationships"
def _safe_link(text,predicate):
    # Exact reviewed URL/contact only. No inferred link, credential, redirect or fetch.
    if any(ch.isspace() or ord(ch)<32 or ch in "\\<>" for ch in text):return None
    if predicate=="email":
        return "mailto:"+urllib.parse.quote(text,safe="@.+_-") if re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}",text) else None
    if predicate not in {"website","portfolio_url","linkedin_url","github_url"}:return None
    try:
        u=urllib.parse.urlsplit(text)
        if u.scheme not in {"https","http"} or not u.hostname or u.username or u.password:return None
        _=u.port
    except ValueError:return None
    return text
PRESETS={
"classic-original":{"table":True,"color":"1F4E79","rule":"D9E2F3","fill":"F8FAFC"},
"classic-ats":{"table":False,"color":"1F4E79","rule":"D9E2F3","fill":"FFFFFF"},
"classic-extended":{"table":False,"color":"1F4E79","rule":"D9E2F3","fill":"FFFFFF"},
"ats-minimal":{"table":False,"color":"222222","rule":"B0B0B0","fill":"FFFFFF"},
}
def layout(profile,spec):
    """Return a private, selected view. Explicit opt-in for any contact fields."""
    locale=spec.get("locale","en")
    if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*",locale):
        raise ValueError("invalid locale")
    preset=spec.get("template","classic-original")
    if preset not in PRESETS:raise ValueError("unknown template")
    if spec.get("baseProfileVersion")!=profile.get("version"):
        raise ValueError("stale profile version")
    ident=spec.get("identity",{})
    name=ident.get("nameClaimId")
    headline=ident.get("headlineClaimId")
    contacts=ident.get("contactClaimIds",[])
    if not isinstance(contacts,list):raise ValueError("contact claim IDs must be a list")
    if contacts and spec.get("includeContact") is not True:raise PermissionError("contact inclusion requires explicit consent")
    claims={c["claimId"]:c for c in profile.get("claims",[])}
    def selected(ids,contact=False):
        rows=select(profile,ids)
        for r in rows:
            fact=claims[r["claimId"]]
            is_contact=fact.get("predicate") in CONTACT_PREDICATES or fact.get("sensitivity") in {"contact","private","restricted","sensitive"}
            if is_contact and not contact:
                raise PermissionError("private/contact field outside opted-in contact header")
            if contact and fact.get("sensitivity") in {"restricted","sensitive"}:
                raise PermissionError("restricted identity data not allowed")
            if contact and fact.get("predicate") not in CONTACT_PREDICATES:
                raise ValueError("contact header accepts contact predicates only")
        return rows
    header=[]
    if name:header.extend(selected([name]))
    if headline:header.extend(selected([headline]))
    contact_rows=selected(contacts,contact=True)
    for row in contact_rows:
        url=_safe_link(row["text"],claims[row["claimId"]].get("predicate"))
        if url:row["href"]=url
    all_ids=[r["claimId"] for r in header+contact_rows]
    groups=[]; seen=set()
    for sec in spec.get("sections",[]):
        key=sec["key"]
        if key not in LABELS or key in {"name","headline"} or key in seen:raise ValueError("invalid or duplicate section")
        seen.add(key)
        rows=selected(sec["claimIds"])
        if not rows:continue
        all_ids.extend(r["claimId"] for r in rows)
        groups.append({"key":key,"label":LABELS[key][1 if _rtl(locale) else 0],"entries":rows})
    if len(all_ids)!=len(set(all_ids)):raise ValueError("duplicate claim across layout")
    if not groups:raise ValueError("no approved content sections")
    defaults=PRESETS[preset]
    colors={}
    for k in ("color","rule","fill"):
        val=spec.get("colors",{}).get(k,defaults[k])
        if not isinstance(val,str) or not re.fullmatch(r"#?[0-9A-Fa-f]{6}",val):raise ValueError("invalid color")
        colors[k]=val.lstrip("#").upper()
    font=spec.get("font","Arial")
    if not isinstance(font,str) or not re.fullmatch(r"[\w .-]{1,50}",font):raise ValueError("invalid font token")
    pt=spec.get("fontPt",11)
    margin=spec.get("marginCm",2)
    if isinstance(pt,bool) or not isinstance(pt,(int,float)) or not 9<=pt<=14:raise ValueError("font size out of readable bounds")
    if isinstance(margin,bool) or not isinstance(margin,(int,float)) or not 1.2<=margin<=3:raise ValueError("margin out of bounds")
    page=spec.get("page","A4")
    if page not in {"A4","Letter"}:raise ValueError("invalid page size")
    return {"locale":locale,"rtl":_rtl(locale),"template":preset,"header":header,"contacts":contact_rows,"sections":groups,
      "expertiseGrid":defaults["table"] and spec.get("expertiseGrid",True) is True,
      "font":font,"fontPt":pt,"marginCm":margin,"page":page,"colors":colors,"baseProfileVersion":profile["version"]}
def _escape(s):return html.escape(str(s),quote=True)
def _heading_name(v):return "السيرة الذاتية" if v["rtl"] else "Curriculum Vitae"
def _header_texts(v):return [x["text"] for x in v["header"]] or [_heading_name(v)]
def _all_texts(v):
    return _header_texts(v)+[x["text"] for x in v["contacts"]]+[s for g in v["sections"] for s in [g["label"],*[e["text"] for e in g["entries"]]]]
def _p(text,v,style=None,link_id=None):
    rtl=v["rtl"]
    ppr=(f'<w:pStyle w:val="{style}"/>' if style else "")+("<w:bidi/>" if rtl else "")
    rpr=('<w:rtl w:val="0"/><w:color w:val="1F4E79"/><w:u w:val="single"/>' if link_id else "<w:rtl/>" if rtl else "")
    textxml="".join("<w:br/>" if t=="\n" else "<w:tab/>" if t=="\t" else '<w:t xml:space="preserve">'+_escape(t)+'</w:t>' for t in re.split(r"(\n|\t)",text.replace("\r\n","\n").replace("\r","\n")) if t)
    run=f"<w:r><w:rPr>{rpr}</w:rPr>{textxml}</w:r>"
    if link_id:run=f'<w:hyperlink r:id="{link_id}">{run}</w:hyperlink>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{run}</w:p>"
def _styles(v):
    f=_escape(v["font"]);p=int(v["fontPt"]*2);c=v["colors"]["color"];r=v["colors"]["rule"]
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="{f}"/><w:sz w:val="{p}"/><w:szCs w:val="{p}"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="80" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:after="100"/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:bCs/><w:color w:val="{c}"/><w:sz w:val="{p+14}"/><w:szCs w:val="{p+14}"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:bCs/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Contact"><w:name w:val="Contact"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:sz w:val="{max(18,p-2)}"/><w:szCs w:val="{max(18,p-2)}"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:keepLines/><w:pBdr><w:bottom w:val="single" w:sz="4" w:space="4" w:color="{r}"/></w:pBdr><w:spacing w:before="180" w:after="100"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:bCs/><w:color w:val="{c}"/><w:sz w:val="{p+2}"/><w:szCs w:val="{p+2}"/></w:rPr></w:style>
</w:styles>'''
def _grid(rows,v):
    body=[]
    fill=v["colors"]["fill"];rule=v["colors"]["rule"]
    for i in range(0,len(rows),2):
        cells=[]
        for row in rows[i:i+2]:
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="2500" w:type="pct"/><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/></w:tcPr>{_p(row["text"],v)}</w:tc>')
        if len(cells)==1:cells.append('<w:tc><w:tcPr><w:tcW w:w="2500" w:type="pct"/></w:tcPr><w:p/></w:tc>')
        body.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>"+"".join(cells)+"</w:tr>")
    borders="".join(f'<w:{e} w:val="single" w:sz="4" w:color="{rule}"/>' for e in ["top","left","bottom","right","insideH","insideV"])
    direction="<w:bidiVisual/>" if v["rtl"] else ""
    return f'<w:tbl><w:tblPr>{direction}<w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{borders}</w:tblBorders></w:tblPr><w:tblGrid><w:gridCol/><w:gridCol/></w:tblGrid>{"".join(body)}</w:tbl>'
def docx(v):
    header=_header_texts(v)
    body="".join(_p(t,v,"Title" if i==0 else "Subtitle") for i,t in enumerate(header))
    relationships=[]
    for e in v["contacts"]:
        rid=None
        if e.get("href"):
            rid="rId"+str(len(relationships)+2)
            relationships.append((rid,e["href"]))
        body+=_p(e["text"],v,"Contact",rid)
    for g in v["sections"]:
        body+=_p(g["label"],v,"Heading1")
        if g["key"]=="expertise" and v["expertiseGrid"]:body+=_grid(g["entries"],v)
        else:body+="".join(_p(e["text"],v) for e in g["entries"])
    dims=(11906,16838) if v["page"]=="A4" else (12240,15840);m=round(v["marginCm"]*1440/2.54)
    body+=f'<w:sectPr><w:pgSz w:w="{dims[0]}" w:h="{dims[1]}"/><w:pgMar w:top="{m}" w:right="{m}" w:bottom="{m}" w:left="{m}" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>'
    rel_xml="".join(f'<Relationship Id="{rid}" Type="{R}/hyperlink" Target="{_escape(href)}" TargetMode="External"/>' for rid,href in relationships)
    parts={
      "[Content_Types].xml":'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
      "_rels/.rels":'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
      "word/_rels/document.xml.rels":'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'+rel_xml+'</Relationships>',
      "word/document.xml":f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>{body}</w:body></w:document>',
      "word/styles.xml":_styles(v)}
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for n,t in parts.items():ET.fromstring(t);z.writestr(n,t)
    return b.getvalue()
def html_doc(v):
    e=_escape;d="rtl" if v["rtl"] else "ltr";c=v["colors"]
    header=_header_texts(v)
    h="<h1>"+e(header[0])+"</h1>"+"".join("<p class=\"headline\">"+e(t)+"</p>" for t in header[1:])
    h+="".join('<p class="contact">'+('<a dir="ltr" rel="noreferrer noopener" href="'+e(x["href"])+'">'+e(x["text"])+'</a>' if x.get("href") else e(x["text"]))+"</p>" for x in v["contacts"])
    sections=[]
    for g in v["sections"]:
        grid=" class=\"grid\"" if g["key"]=="expertise" and v["expertiseGrid"] else ""
        sections.append("<section><h2>"+e(g["label"])+"</h2><div"+grid+">"+"".join("<p>"+e(x["text"])+"</p>" for x in g["entries"])+"</div></section>")
    css=f"""@page{{size:{v['page']};margin:{v['marginCm']}cm}}body{{font:{v['fontPt']}pt/1.45 '{e(v['font'])}',sans-serif;color:#222;margin:{v['marginCm']}cm;max-width:920px}}header{{text-align:center}}h1,h2{{color:#{c['color']}}}h2{{font-size:1.1em;border-bottom:1px solid #{c['rule']};break-after:avoid}}p{{white-space:pre-wrap;overflow-wrap:anywhere;margin:.35em 0}}.headline{{font-weight:bold}}.contact{{font-size:.9em}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4em}}.grid p{{padding:.4em;background:#{c['fill']};border:1px solid #{c['rule']}}}@media print{{body{{margin:0;max-width:none}}p{{break-inside:avoid}}}}"""
    return ('<!doctype html><html lang="'+e(v["locale"])+'" dir="'+d+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+e(_heading_name(v))+'</title><style>'+css+'</style></head><body><header>'+h+'</header><main>'+''.join(sections)+'</main></body></html>').encode()
def verify_docx(data,v):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
        rels=ET.fromstring(z.read("word/_rels/document.xml.rels"))
    actual=[]
    for p in root.iter(NS+"p"):
        t="".join((n.text or "") if n.tag==NS+"t" else "\n" if n.tag==NS+"br" else "\t" if n.tag==NS+"tab" else "" for n in p.iter())
        if t:actual.append(t)
    expected=[t.replace("\r\n","\n").replace("\r","\n") for t in _all_texts(v)]
    if actual!=expected:raise ValueError("structured DOCX text/order mismatch")
    targets={x.get("Id"):x.get("Target") for x in rels if x.get("Type")==R+"/hyperlink" and x.get("TargetMode")=="External"}
    actual_links=[targets.get(x.get("{"+R+"}id")) for x in root.iter(NS+"hyperlink")]
    if actual_links!=[x["href"] for x in v["contacts"] if x.get("href")]:raise ValueError("link target mismatch")
    table_count=len(list(root.iter(NS+"tbl")))
    if not v["expertiseGrid"] and table_count:raise ValueError("unexpected table in linear template")
    return {"textOrder":"PASS","tableCount":table_count,"linkTargets":"PASS","nativeVisualReview":"NOT_RUN","commercialATS":"NOT_RUN"}
def export_structured(profile,spec,directory,*,authorized=False,stem="resume-v1",formats=("docx","html","txt","md","json"),allow_local_pdf=False):
    if not authorized:raise PermissionError("explicit export authorization required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}",stem):raise ValueError("unsafe output stem")
    if len(set(formats))!=len(formats) or set(formats)-{"docx","html","txt","md","json","pdf"}:raise ValueError("unsupported format")
    v=layout(profile,spec);document=docx(v);checks=verify_docx(document,v)
    txt="\n\n".join(_all_texts(v))+"\n"
    md="\n".join(["# "+literal(_header_texts(v)[0]),*[literal(t) for t in _header_texts(v)[1:]],*[literal(e["text"]) for e in v["contacts"]]])+"\n"
    for g in v["sections"]:md+="\n## "+g["label"]+"\n\n"+"\n\n".join(literal(x["text"]) for x in g["entries"])+"\n"
    # JSON is selected content only, not evidence locators or the private master profile.
    public={"locale":v["locale"],"header":_header_texts(v),"contacts":[e["text"] for e in v["contacts"]],"sections":[{"key":g["key"],"heading":g["label"],"entries":[x["text"] for x in g["entries"]]} for g in v["sections"]]}
    data={"docx":document,"html":html_doc(v),"txt":txt.encode(),"md":md.encode(),"json":json.dumps(public,ensure_ascii=False,indent=2).encode()}
    checks["pdf"]={"status":"NOT_APPLICABLE"}
    if "pdf" in formats:
        from scripts.pdf_conversion import convert_generated_docx
        pdf,report=convert_generated_docx(document,_all_texts(v),authorized=allow_local_pdf)
        checks["pdf"]=report
        if pdf is not None:data["pdf"]=pdf
    directory=Path(directory).resolve(strict=True)
    for fmt in formats:
        if (directory/(stem+"."+fmt)).exists():raise FileExistsError("output already exists")
    files=[]
    for fmt in formats:
        if fmt in data:files.append(_write_new(directory,stem+"."+fmt,data[fmt]).name)
    return {"status":"PARTIAL","files":files,"checks":checks,"limitations":["OOXML structural checks and optional local PDF conversion; inspect actual rendered pages; PDF extraction does not certify visual order","contact consent does not authorize upload or sharing; exact opted-in contact links only; no live link reachability or page count guarantee"]}
