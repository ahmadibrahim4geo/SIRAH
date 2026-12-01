import unittest,copy
from scripts.advisory_session import contract,source_record,candidate,propose,decide,compare_updates,update_profile,correct_profile
class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.sources=[source_record("s","chat","fixture",[{"locator":"1","text":"Completed Course A in 2024; repeated in 2025; date corrected to 2026."}],authorized=True),source_record("company","company","fixture",[{"locator":"1","text":"Company uses QGIS"}],authorized=True)]
        self.c=contract("update","t",["s","company"])
        self.p={"version":"v1","claims":[]}
    def fact(self,id,date,key,base="v1",**meta):
        f=candidate(self.c,self.sources,claim_id=id,subject_id="person",predicate="course",value="Course A",original_text="Course A "+date,refs=[{"sourceId":"s","locator":"1","quote":date}],metadata={"date":date,"datePrecision":"year","recordKey":key,**meta})
        q=propose(self.c,base,f,"p-"+id)
        d={"decisionId":"d-"+id,"proposalId":q["proposalId"],"proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        return decide(self.c,base,f,q,d,self.sources)
    def test_repeated_course_and_conflict(self):
        f=self.fact("a","2024","course-1")
        p=update_profile(self.c,self.p,[f],"v2")
        f2=self.fact("b","2025","course-2","v2")
        self.assertEqual(compare_updates(p,[f2])[0]["action"],"ADD")
        bad=self.fact("c","2025","course-1","v2")
        self.assertEqual(compare_updates(p,[bad])[0]["action"],"CONFLICT")
        with self.assertRaises(ValueError):update_profile(self.c,p,[bad],"v3")
        self.assertEqual(compare_updates(p,[self.fact("d","2024","course-1","v2")])[0]["action"],"DUPLICATE")
    def test_correction_and_affected_variants(self):
        p=update_profile(self.c,self.p,[self.fact("a","2024","course-1")],"v2")
        replacement=self.fact("c","2026","course-1","v2",supersedes="a")
        before=copy.deepcopy(p)
        out=correct_profile(self.c,p,replacement,"v3",[{"variantId":"job1","entries":[{"claimId":"a"}]}])
        self.assertEqual(p,before);self.assertEqual(out["affectedVariants"],["job1"])
        self.assertEqual(out["profile"]["claims"][0]["supersededBy"],"c")
    def test_precision_and_company_source(self):
        with self.assertRaises(ValueError):candidate(self.c,self.sources,claim_id="x",subject_id="p",predicate="course",value="x",original_text="x",refs=[{"sourceId":"s","locator":"1","quote":"2024"}],metadata={"date":"2024-13","datePrecision":"month"})
        with self.assertRaises(PermissionError):candidate(self.c,self.sources,claim_id="x",subject_id="p",predicate="skill",value="QGIS",original_text="Used QGIS",refs=[{"sourceId":"company","locator":"1","quote":"QGIS"}])
if __name__=="__main__":unittest.main()
