"""Conservative in-place-content editing of a NEW copy, not CV reconstruction.
Supported: exact UTF-8 text spans; unambiguous single w:t DOCX paragraphs;
format-only explicit color/font-size tokens in word/styles.xml.
Complex OOXML is refused rather than flattened. Approval is caller supplied.
"""
from pathlib import Path
import hashlib,io,zipfile,re,html
import xml.etree.ElementTree as ET
from adapters.local_sources import _private_read,_open_zip,_xml,W
from scripts.advisory_session import digest,require_operation
from scripts.document_export import _write_new

def sha(b):return hashlib.sha256(b).hexdigest()
def _op(mode):
    return {"proofread":"edit_spelling","edit_selected":"edit_selected","format_only":"edit_layout"}.get(mode)
def proposal(contract,original,suffix,changes):
    op=_op(contract.get("mode"))
    if not op:raise PermissionError("not a narrow editing contract")
    require_operation(contract,op)
    if suffix not in {".txt",".md",".docx"}:raise ValueError("unsupported narrow edit source")
    if not isinstance(changes,list) or not changes:raise ValueError("no explicit changes")
    body={"taskId":contract["taskId"],"contractHash":digest(contract),"sourceHash":sha(original),"suffix":suffix,"changes":changes,"mode":contract["mode"]}
    return {**body,"proposalHash":digest(body)}
def _patch(data,edits):
    # Byte offsets always refer to original, non-overlapping spans.
    out=data;end=len(data)
    for start,stop,before,after in sorted(edits,reverse=True):
        if not 0<=start<stop<=end or data[start:stop]!=before:raise ValueError("stale or overlapping span")
        out=out[:start]+after+out[stop:]
        end=start
    return out
def _text_bytes(original,changes):
    original.decode("utf-8")
    edits=[]
    for ch in changes:
        before=ch["before"].encode("utf-8");after=ch["after"].encode("utf-8")
        start=ch["byteStart"]
        if type(start) is not int or not before:raise ValueError("invalid span")
        edits.append((start,start+len(before),before,after))
    out=_patch(original,edits);out.decode("utf-8");return out
def _docx_parts(original):
    with _open_zip(original) as z:
        parts={x.filename:z.read(x) for x in z.infolist()}
    if "word/document.xml" not in parts:raise ValueError("missing main document")
    if any("signature" in n.lower() for n in parts):raise ValueError("signed package not editable")
    return parts
def _paragraphs(raw):
    root=_xml(raw)
    body=root.find(W+"body")
    if body is None:raise ValueError("missing body")
    return list(body.iter(W+"p"))
def _replace_docx_text(raw,changes):
    ps=_paragraphs(raw);edits=[];expected={}
    for ch in changes:
        i=ch["paragraph"]
        if type(i) is not int or not 1<=i<=len(ps) or i in expected:raise ValueError("invalid paragraph index")
        p=ps[i-1]
        # Only simple paragraphs; don't edit hyperlinks, fields, tracked changes,
        # drawings, multiple text nodes or mixed-content runs.
        props={n for pp in list(p.iter(W+"pPr"))+list(p.iter(W+"rPr")) for n in pp.iter()}
        if any(n.tag not in {W+"p",W+"r",W+"t"} and n not in props for n in p.iter()):
            raise ValueError("complex paragraph; manual scoped edit required")
        nodes=list(p.iter(W+"t"))
        if len(nodes)!=1 or nodes[0].text!=ch["before"]:raise ValueError("single exact text node required")
        before=ch["before"];after=ch["after"]
        if not before or not after or any(x in before+after for x in "\r\n\t") or after!=after.strip():raise ValueError("unsupported whitespace change")
        # Find the exact lexical occurrence only if it is unique in main XML.
        # Prefix/attributes and all other package parts remain byte-identical.
        token=html.escape(before,quote=False).encode()
        pattern=rb'(<(?:[A-Za-z_][\w.-]*:)?t(?:\s[^<>]*)?>)'+re.escape(token)+rb'(</(?:[A-Za-z_][\w.-]*:)?t\s*>)'
        hits=list(re.finditer(pattern,raw))
        if len(hits)!=1:raise ValueError("ambiguous or noncanonical lexical text node")
        m=hits[0];start=m.end(1)
        edits.append((start,start+len(token),token,html.escape(after,quote=False).encode()))
        expected[i]=after
    changed=_patch(raw,edits)
    after_ps=_paragraphs(changed)
    if len(ps)!=len(after_ps):raise ValueError("paragraph count changed")
    for i,(p,q) in enumerate(zip(ps,after_ps),1):
        if i in expected:
            if [n.text for n in q.iter(W+"t")]!=[expected[i]]:raise ValueError("paragraph mismatch")
        elif ET.tostring(p)!=ET.tostring(q):raise ValueError("unselected paragraph changed")
    return changed
def _style_patch(raw,changes):
    _xml(raw);edits=[]
    for ch in changes:
        tag=ch["property"];a=ch["before"];b=ch["after"]
        if tag not in {"color","sz","szCs"}:raise ValueError("unsupported format property")
        rule=r"[0-9A-Fa-f]{6}" if tag=="color" else r"(?:1[8-9]|2[0-9]|3[0-9]|4[0-8])"
        if not all(isinstance(x,str) and re.fullmatch(rule,x) for x in (a,b)):raise ValueError("invalid style value")
        pat=rb'(<w:'+tag.encode()+rb'\s+w:val=")'+re.escape(a.encode())+rb'("\s*/>)'
        hits=list(re.finditer(pat,raw))
        if len(hits)!=1:raise ValueError("ambiguous style token; manual scoped edit required")
        start=hits[0].end(1);edits.append((start,start+len(a),a.encode(),b.encode()))
    out=_patch(raw,edits);_xml(out);return out
def apply(contract,original,approved,decision):
    if approved!=proposal(contract,original,approved["suffix"],approved["changes"]):raise ValueError("stale proposal")
    if decision.get("state")!="accepted" or decision.get("proposalHash")!=approved["proposalHash"] or decision.get("semanticReviewed") is not True:raise PermissionError("explicit exact approval and semantic review required")
    mode=approved["mode"];suffix=approved["suffix"];changes=approved["changes"]
    if mode=="proofread":
        from scripts.presentation import checks
        for ch in changes:
            if ch.get("kind")!="spelling":raise PermissionError("not a spelling-only change")
            if suffix!=".docx" or "paragraph" in ch:
                risk=checks(ch["before"],ch["after"])
                if not risk["numericParity"] or not risk["linksParity"] or risk["newRiskCategories"]:raise ValueError("spelling edit changes protected factual markers")
    if suffix!=".docx":
        if mode=="format_only":raise ValueError("plain-text style edit unsupported")
        out=_text_bytes(original,changes)
    else:
        parts=_docx_parts(original);before=dict(parts)
        if mode=="format_only":
            if "word/styles.xml" not in parts:raise ValueError("missing styles")
            key="word/styles.xml";parts[key]=_style_patch(parts[key],changes)
        else:
            key="word/document.xml";parts[key]=_replace_docx_text(parts[key],changes)
        if any(parts[n]!=before[n] for n in parts if n!=key):raise ValueError("unexpected part change")
        outio=io.BytesIO()
        with zipfile.ZipFile(outio,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for n,body in parts.items():z.writestr(n,body)
        out=outio.getvalue()
        if _docx_parts(out)!=parts:raise ValueError("package roundtrip mismatch")
    return out,{"status":"PARTIAL","originalHash":sha(original),"outputHash":sha(out),"approvedChanges":len(changes),"privateDiff":changes,"scopeCheck":"PASS","nativeVisualReview":"NOT_RUN","limitations":["exact byte/part scope checks; caller must review factual meaning and actual rendering"]}
def edit_file(contract,root,relative_path,approved,decision,outdir,*,authorized=False,output_name):
    if not authorized or contract.get("executionMode") not in {"EXECUTE_LOCAL","HYBRID"}:raise PermissionError("local edit not authorized")
    root=Path(root).resolve(strict=True);rel=Path(relative_path)
    if rel.is_absolute() or ".." in rel.parts:raise ValueError("relative path required")
    if rel.as_posix() not in contract.get("sourceIds",[]):raise PermissionError("source outside contract")
    source=root/rel;original=_private_read(root,source)
    if source.suffix.lower()!=approved["suffix"] or Path(output_name).suffix.lower()!=approved["suffix"]:raise ValueError("format mismatch")
    out,report=apply(contract,original,approved,decision)
    dest=_write_new(outdir,output_name,out)
    if sha(_private_read(root,source))!=report["originalHash"]:raise ValueError("source changed during edit")
    report["file"]=dest.name;return report
