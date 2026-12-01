"""Actual synthetic document conversion, PDF parsing and OCR; no user inputs.
Run with system Python and preinstalled, audited optional tools."""
from pathlib import Path
import json, tempfile, subprocess, shutil, re
from scripts.structured_resume import export_structured
from adapters.local_sources import parse_bytes
from adapters.local_ocr import read_image
def fact(i,t,p="skill"):
    return {"claimId":i,"predicate":p,"originalText":t,"verificationStatus":"user_confirmed","semanticReview":True,"sourceIds":["synthetic"],"locators":["fixture:1"]}
def run():
    for tool in ("soffice","pdftoppm","pdfinfo","tesseract"):
        if not shutil.which(tool):raise RuntimeError("missing native integration dependency: "+tool)
    import pypdf
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for locale,name,title,skills,marker,lang in [
            ("en","SYNTHETIC CANDIDATE","Certificate of Completion","Mapping 2025","Mapping","eng"),
            ("ar","نموذج تجريبي","شهادة إتمام","تحليل الخرائط 2025","2025","ara+eng"),
        ]:
            p={"version":"v1","claims":[fact("n",name,"name"),fact("h",title,"headline"),fact("s",skills)]}
            spec={"baseProfileVersion":"v1","locale":locale,"template":"classic-ats","font":"DejaVu Sans","fontPt":14,"identity":{"nameClaimId":"n","headlineClaimId":"h"},"sections":[{"key":"skills","claimIds":["s"]}]}
            report=export_structured(p,spec,d,authorized=True,stem=locale,formats=("docx","pdf"),allow_local_pdf=True)
            pdf=d/(locale+".pdf")
            assert pdf.is_file(),report
            parsed=parse_bytes(pdf.read_bytes(),".pdf")
            assert parsed["segments"],parsed
            assert any(marker in x["text"] for x in parsed["segments"]),{"locale":locale,"parser":"marker missing"}
            if locale=="en":assert report["checks"]["pdf"]["extraction"]["orderedPresence"]=="PASS",report
            info=subprocess.run(["pdfinfo",str(pdf)],check=True,capture_output=True,text=True,timeout=30).stdout
            pages=int(re.search(r"^Pages:\s+(\d+)",info,re.M).group(1))
            assert pages==1
            subprocess.run(["pdftoppm","-f","1","-l","1","-r","200","-png",str(pdf),str(d/(locale+"-page"))],check=True,capture_output=True,timeout=60)
            images=list(d.glob(locale+"-page-*.png"));assert len(images)==1
            ocr=read_image(d,images[0].name,authorized=True,language=lang)
            assert ocr["status"]=="PARTIAL" and ocr["segments"],ocr
            words=" ".join(x["text"] for x in ocr["segments"])
            assert all(x["state"]=="extracted_pending" for x in ocr["segments"])
            if locale=="en":assert marker.casefold() in words.casefold(),words
            rows.append({"locale":locale,"conversion":"PASS","pdfMarker":"PASS","pages":pages,"rasterization":"PASS","ocrExecuted":"PASS","ocrWords":len(ocr["segments"]),"ocrMarkerPresent":marker.casefold() in words.casefold(),"arabicCharactersObserved":bool(re.search(r"[\u0600-\u06ff]",words)),"orderedPresence":report["checks"]["pdf"]["extraction"]["orderedPresence"],"visualReview":"NOT_RUN"})
    print("NATIVE_RESULTS="+json.dumps(rows,ensure_ascii=False))
if __name__=="__main__":run()
