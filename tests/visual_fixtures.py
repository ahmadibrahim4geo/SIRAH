"""Real render previews of synthetic fixtures; no user data.
Emit limited raster bytes to logs for independent visual review by an available reviewer.
"""
import tempfile,subprocess,base64,json,re
from pathlib import Path
from scripts.structured_resume import export_structured
from adapters.local_sources import parse_bytes
def fact(i,t,p="skill"):
    return {"claimId":i,"predicate":p,"originalText":t,"verificationStatus":"user_confirmed","semanticReview":True,"sourceIds":["synthetic"],"locators":["fixture:1"]}
def run():
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for locale,variant,n in [("en","classic-original",6),("ar","classic-original",6),("ar","classic-ats",6),("en","classic-extended",55)]:
            stem=locale+"-"+variant
            ar=locale=="ar"
            claims=[fact("name","مرشح تجريبي" if ar else "Synthetic Candidate","name"),fact("headline","أخصائي نظم معلومات جغرافية" if ar else "GIS Specialist","headline"),fact("web","https://example.invalid/maps","website"),fact("summary","استخدام QGIS لإنتاج الخرائط في 2025." if ar else "Used QGIS for mapping in 2025.")]
            for i in range(1,7):
                claims.append(fact("s"+str(i),("تحليل مكاني" if ar else "Spatial analysis")+" "+str(i)))
            for i in range(1,n+1):
                claims.append(fact("p"+str(i),("مشروع تجريبي "+str(i)+" — إعداد خرائط باستخدام QGIS (2025)." if ar else "Synthetic project "+str(i)+" — prepared map layouts using QGIS for sample datasets (2025)."),"project"))
            claims.append(fact("edu","دراسة نظم المعلومات الجغرافية" if ar else "Studied geographic information systems","education"))
            p={"version":"v1","claims":claims}
            spec={"baseProfileVersion":"v1","locale":locale,"template":variant,"font":"DejaVu Sans","fontPt":11,"identity":{"nameClaimId":"name","headlineClaimId":"headline","contactClaimIds":["web"]},"includeContact":True,"sections":[{"key":"summary","claimIds":["summary"]},{"key":"expertise","claimIds":["s"+str(i) for i in range(1,7)]},{"key":"projects","claimIds":["p"+str(i) for i in range(1,n+1)]},{"key":"education","claimIds":["edu"]}]}
            report=export_structured(p,spec,d,authorized=True,stem=stem,formats=("docx","pdf"),allow_local_pdf=True)
            pdf=d/(stem+".pdf");assert pdf.is_file(),report
            pages=parse_bytes(pdf.read_bytes(),".pdf")["segments"]
            assert pages and all(x["text"].strip() for x in pages)
            info=subprocess.run(["pdfinfo",str(pdf)],check=True,capture_output=True,text=True,timeout=30).stdout
            count=int(re.search(r"^Pages:\s+(\d+)",info,re.M).group(1))
            assert len(pages)==count and count<=4
            if n>30:assert count>=2
            subprocess.run(["pdftoppm","-scale-to","900","-png",str(pdf),str(d/(stem+"-page"))],check=True,capture_output=True,timeout=60)
            images=sorted(d.glob(stem+"-page-*.png"))
            assert len(images)==count
            rows.append({"fixture":stem,"pages":count,"nonemptyPages":True,"orderedPresence":report["checks"]["pdf"]["extraction"]["orderedPresence"],"missingEntryIndices":report["checks"]["pdf"]["extraction"]["missingEntryIndices"],"outOfOrderIndices":report["checks"]["pdf"]["extraction"]["outOfOrderIndices"],"linkTargets":report["checks"]["linkTargets"],"alternativeExtractors":{k:v["orderedPresence"] for k,v in report["checks"]["pdf"]["alternativeExtractors"].items()},"atsReadiness":report["checks"]["pdf"]["atsReadiness"],"visualReview":"PENDING"})
            for i,img in enumerate(images,1):
                raw=img.read_bytes()
                if len(raw)<=220000:print("VISUAL_PREVIEW "+stem+" "+str(i)+" "+base64.b64encode(raw).decode("ascii"))
                else:print("VISUAL_PREVIEW_SKIPPED "+stem+" "+str(i)+" size_limit")
    print("VISUAL_RESULTS="+json.dumps(rows))
if __name__=="__main__":run()
