"""Extract design candidates only from an authorized reference DOCX.
No body text, metadata, relationship targets, images or personal facts returned."""
import re,collections
from adapters.local_sources import _open_zip,_xml,W
def _bounded_token(s):
    return isinstance(s,str) and bool(re.fullmatch(r"[\w .-]{1,50}",s))
def analyze_reference(data,*,authorized=False):
    if not authorized:raise PermissionError("reference inspection requires authorization")
    if len(data)>16*1024*1024:raise ValueError("reference exceeds bounds")
    counts={"colors":collections.Counter(),"fontCandidates":collections.Counter(),"fontHalfPoints":collections.Counter(),"alignments":collections.Counter()}
    section_specs=[]
    with _open_zip(data) as z:
        roots=[_xml(z.read(n)) for n in ("word/document.xml","word/styles.xml") if n in z.namelist()]
        if not roots:raise ValueError("missing style sources")
        for root in roots:
            for n in root.iter(W+"color"):
                v=n.get(W+"val","")
                if re.fullmatch(r"[0-9A-Fa-f]{6}",v):counts["colors"][v.upper()]+=1
            for n in root.iter(W+"rFonts"):
                for k in ("ascii","hAnsi","cs"):
                    v=n.get(W+k)
                    if _bounded_token(v):counts["fontCandidates"][v]+=1
            for tag in ("sz","szCs"):
                for n in root.iter(W+tag):
                    v=n.get(W+"val","")
                    if v.isascii() and v.isdigit() and 12<=int(v)<=144:counts["fontHalfPoints"][int(v)]+=1
            for n in root.iter(W+"jc"):
                v=n.get(W+"val")
                if v in {"left","right","center","both","start","end"}:counts["alignments"][v]+=1
        main=roots[0]
        for n in main.iter(W+"sectPr"):
            size=n.find(W+"pgSz");margin=n.find(W+"pgMar")
            def values(node,keys):
                if node is None:return {}
                return {k:int(node.get(W+k)) for k in keys if re.fullmatch(r"[0-9]{1,5}",node.get(W+k,""))}
            section_specs.append({"pageTwips":values(size,["w","h"]),"marginTwips":values(margin,["top","bottom","left","right"])})
    return {"status":"PARTIAL","observed":{k:dict(v.most_common(20)) for k,v in counts.items()},"sections":section_specs[:20],
            "tables":len(list(main.iter(W+"tbl"))),"rtlMarkup":any(True for _ in main.iter(W+"bidi")),
            "horizontalRuleMarkup":any(True for _ in main.iter(W+"pBdr")),
            "limitations":["design candidates only; style inheritance and visual appearance not established","font names are untrusted source tokens; review before reuse; no personal content or metadata intentionally returned","no automatic template copying"]}
