"""Synthetic, actual multi-source pipeline. Decisions are fixture inputs, not live LLM dialogue."""
import tempfile,hashlib,json,copy,subprocess,base64
from pathlib import Path
from scripts.document_export import make_docx
from scripts.pdf_conversion import convert_generated_docx
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile,master_cv,tailored_cv
from scripts.evidence_export import export_reviewed
from scripts.job_review import review_job,matrix
from adapters.local_sources import parse_bytes
from adapters.career_candidates import credential_candidate

def run():
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        # Actual DOCX and generated certificate PDF, plus self-reported text and project file.
        (d/"source-cv.docx").write_bytes(make_docx([{"text":"Used QGIS for mapping"},{"text":"Contributed to a mapping prototype"}],"en"))
        cert_lines=["Certificate of Completion","Title: Spatial Data Course","Holder: Synthetic Candidate","Completion date: 2025-07"]
        cert_doc=make_docx([{"text":x} for x in cert_lines],"en")
        pdf,check=convert_generated_docx(cert_doc,cert_lines,authorized=True)
        assert pdf and check["extraction"]["orderedPresence"]=="PASS",check
        (d/"source-cert.pdf").write_bytes(pdf)
        (d/"project.md").write_text("Project: Atlas Prototype\nRole: contributed map layouts\nStatus: in development\n",encoding="utf-8")
        (d/"job.txt").write_text("Required qualifications:\n- QGIS\n- PostGIS\nPreferred qualifications:\n- Map layouts\n",encoding="utf-8")
        names=["source-cv.docx","source-cert.pdf","project.md","job.txt"]
        hashes={name:hashlib.sha256((d/name).read_bytes()).hexdigest() for name in names}
        sources=[]
        for name,kind in zip(names,["cv","certificate","file","jd"]):
            p=d/name
            parsed=parse_bytes(p.read_bytes(),p.suffix)
            assert parsed["segments"],(name,parsed["status"])
            sources.append(source_record(name,kind,"synthetic:"+name,parsed["segments"],authorized=True))
        sources.append(source_record("chat-cert","chat","synthetic:chat",[{"locator":"turn:1","text":"Completed Intro GIS in 2024"}],authorized=True))
        cred=credential_candidate(sources[1]["segments"],"Synthetic Candidate")
        assert cred["credentialType"]=="completion" and cred["holderMatch"]=="exact_text_match",cred
        c=contract("update","task-1",[s["sourceId"] for s in sources],execution="EXECUTE_LOCAL")
        p={"schemaVersion":"1.0","profileId":"synthetic","version":"v1","locale":"en","claims":[]}
        requested=[("s1","skill","Used QGIS for mapping","source-cv.docx"),
                   ("s2","course","Title: Spatial Data Course","source-cert.pdf"),
                   ("s3","course","Completed Intro GIS in 2024","chat-cert"),
                   ("s4","project","Role: contributed map layouts","project.md")]
        confirmed=[]
        for i,pred,txt,sid in requested:
            src=next(s for s in sources if s["sourceId"]==sid)
            seg=next(x for x in src["segments"] if txt in x["text"])
            f=candidate(c,sources,claim_id=i,subject_id="synthetic",predicate=pred,value=txt,original_text=txt,refs=[{"sourceId":sid,"locator":seg["locator"],"quote":txt}])
            q=propose(c,"v1",f,"proposal-"+i)
            decision={"decisionId":"fixture-"+i,"proposalId":q["proposalId"],"proposalVersion":q["version"],"inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
            confirmed.append(decide(c,"v1",f,q,decision,sources))
        before=copy.deepcopy(p);updated=update_profile(c,p,confirmed,"v2")
        assert p==before and len(updated["claims"])==4
        master=master_cv(c,updated,["s1","s2","s3","s4"],"m1")
        master_before=copy.deepcopy(master)
        master_spec={"baseProfileVersion":"v2","locale":"en","template":"classic-ats","sections":[{"key":"skills","claimIds":["s1"]},{"key":"certificates","claimIds":["s2","s3"]},{"key":"projects","claimIds":["s4"]}]}
        master_result=export_reviewed(c,updated,master_spec,sources,d,authorized=True,stem="master",formats=("docx","txt"))
        assert len(master_result["files"])==2
        master_hashes={n:hashlib.sha256((d/n).read_bytes()).hexdigest() for n in master_result["files"]}
        tc=contract("tailor","task-2",[s["sourceId"] for s in sources],execution="EXECUTE_LOCAL")
        jd=sources[3]
        requirements=[]
        for i,(text,priority) in enumerate([("QGIS","required"),("PostGIS","required"),("Map layouts","preferred")],1):
            seg=next(x for x in jd["segments"] if x["text"].strip()=="- "+text)
            requirements.append({"id":"r"+str(i),"text":text,"priority":priority,"priorityReason":"explicit heading fixture","sourceSpan":seg["locator"],"reviewed":True})
        job=review_job(tc,jd,"job-a",requirements)
        links=[{"requirementId":rid,"matchStatus":"matched","claimIds":[cid],"explanation":"Synthetic semantic review of exact role","reviewed":True,"jobHash":job["jobHash"],"profileVersion":"v2"} for rid,cid in [("r1","s1"),("r3","s4")]]
        fit=matrix(tc,updated,job,sources,links)
        assert fit["requiredUnresolved"]==["r2"]
        variant=tailored_cv(tc,updated,master,"job-a",["s1","s4"],"j1")
        assert master==master_before
        # JD facts never become career facts, even with exact quotes.
        try:
            candidate(c,sources,claim_id="bad",subject_id="synthetic",predicate="skill",value="PostGIS",original_text="PostGIS",refs=[{"sourceId":"job.txt","locator":next(s["locator"] for s in sources[3]["segments"] if "PostGIS" in s["text"]),"quote":"PostGIS"}])
        except PermissionError:pass
        else:raise AssertionError("JD skill incorrectly admitted")
        spec={"baseProfileVersion":"v2","locale":"en","template":"classic-ats","sections":[{"key":"skills","claimIds":["s1"]},{"key":"projects","claimIds":["s4"]}]}
        result=export_reviewed(tc,updated,spec,sources,d,authorized=True,stem="tailored",formats=("docx","pdf","txt"),allow_local_pdf=True)
        assert "tailored.pdf" in result["files"] and result["checks"]["pdf"]["extraction"]["orderedPresence"]=="PASS",result
        text=(d/"tailored.txt").read_text()
        assert "PostGIS" not in text and "Spatial Data Course" not in text and "Used QGIS" in text and "contributed map layouts" in text
        assert all(hashlib.sha256((d/name).read_bytes()).hexdigest()==h for name,h in {**hashes,**master_hashes}.items())
        assert [e["text"] for e in variant["entries"]]==[x[2] for x in [requested[0],requested[3]]]
        print("JOURNEY_RESULTS="+json.dumps({"status":"PASS","sourceTypes":["DOCX","PDF","project MD","JD TXT","chat certificate"],"confirmedFacts":4,"masterFacts":4,"masterFiles":2,"masterHashes":"PASS","requiredUnknown":["r2"],"tailoredFacts":2,"originalHashes":"PASS","jdLeak":"REJECTED","actualPdf":"PASS","userDecisions":"synthetic_fixture","naturalLanguageDialogue":"NOT_RUN"}))
        # Small actual rendered preview of this synthetic output, for visual inspection.
        subprocess.run(["pdftoppm","-f","1","-l","1","-scale-to","1000","-png",str(d/"tailored.pdf"),str(d/"preview")],check=True,capture_output=True,timeout=30)
        image=next(d.glob("preview-*.png")).read_bytes()
        if len(image)<150000:print("SYNTHETIC_PREVIEW="+base64.b64encode(image).decode("ascii"))
if __name__=="__main__":run()
