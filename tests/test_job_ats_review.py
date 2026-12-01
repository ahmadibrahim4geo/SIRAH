import unittest,copy,io,zipfile
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile
from scripts.job_review import review_job,matrix
from scripts.ats_review import audit
from scripts.document_export import make_docx
class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.sources=[source_record("chat","chat","fixture",[{"locator":"1","text":"Used QGIS"}],authorized=True),source_record("job","jd","fixture",[{"locator":"1","text":"QGIS required"},{"locator":"2","text":"PostGIS required"}],authorized=True)]
        self.c=contract("create","t",["chat","job"])
        f=candidate(self.c,self.sources,claim_id="c1",subject_id="p",predicate="skill",value="QGIS",original_text="Used QGIS",refs=[{"sourceId":"chat","locator":"1","quote":"Used QGIS"}])
        q=propose(self.c,"1",f,"q")
        d={"decisionId":"d","proposalId":"q","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        f=decide(self.c,"1",f,q,d,self.sources)
        self.p=update_profile(self.c,{"version":"1","claims":[]},[f],"2")
        self.t=contract("tailor","t2",["chat","job"])
        self.j=review_job(self.t,self.sources[1],"job-a",[{"id":"r1","text":"QGIS required","priority":"required","priorityReason":"explicit","sourceSpan":"1","reviewed":True},{"id":"r2","text":"PostGIS required","priority":"required","priorityReason":"explicit","sourceSpan":"2","reviewed":True}])
        self.m={"requirementId":"r1","matchStatus":"matched","claimIds":["c1"],"explanation":"Reviewed tool usage","reviewed":True,"jobHash":self.j["jobHash"],"profileVersion":"2"}
    def test_gap_not_invented(self):
        r=matrix(self.t,self.p,self.j,self.sources,[self.m])
        self.assertEqual(r["requiredUnresolved"],["r2"]);self.assertEqual(r["rows"][1]["matchStatus"],"unknown")
        self.assertEqual(r["counts"]["required"]["matched"],1)
    def test_stale_or_negative(self):
        for m in [{**self.m,"profileVersion":"1"},{**self.m,"matchStatus":"not_met"},{**self.m,"claimIds":[]}]:
            with self.assertRaises(ValueError):matrix(self.t,self.p,self.j,self.sources,[m])
        self.assertEqual(matrix(self.t,self.p,None,self.sources,[])["status"],"NOT_APPLICABLE")
    def test_invalid_job_quote(self):
        j=copy.deepcopy(self.j["requirements"]);j[0]["text"]="Invented"
        with self.assertRaises(ValueError):review_job(self.t,self.sources[1],"x",j)
    def test_field_order_and_hidden(self):
        d=make_docx([{"text":"QGIS"},{"text":"Mapping"}])
        exp=[{"id":"a","text":"QGIS"},{"id":"b","text":"Mapping"}]
        self.assertEqual(audit(d,".docx",exp)["parseability"]["orderedFound"],["a","b"])
        self.assertEqual(audit(d,".docx",exp[::-1])["parseability"]["status"],"FAIL")
        b=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(d)) as z,zipfile.ZipFile(b,"w") as out:
            for n in z.namelist():
                raw=z.read(n)
                if n=="word/document.xml":raw=raw.replace(b"<w:rPr>",b"<w:rPr><w:vanish/>",1)
                out.writestr(n,raw)
        self.assertEqual(audit(b.getvalue(),".docx",exp)["parseability"]["status"],"FAIL")
    def test_no_jd_or_render(self):
        r=audit(make_docx([{"text":"QGIS"}]),".docx",[{"id":"s","text":"QGIS"}])
        self.assertEqual(r["match"]["status"],"NOT_APPLICABLE")
        self.assertEqual(r["humanReadability"]["status"],"NOT_RUN")
if __name__=="__main__":unittest.main()
