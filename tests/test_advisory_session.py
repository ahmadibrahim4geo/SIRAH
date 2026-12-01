import unittest,copy
from scripts.advisory_session import contract,require_operation,source_record,candidate,propose,decide,update_profile,master_cv,tailored_cv
class AdvisoryTests(unittest.TestCase):
    def setUp(self):
        self.c=contract("update","t1",["cv","cert","repo","job"],locale="ar")
        self.sources=[
            source_record("cv","cv","fixture:cv",[{"locator":"p1","text":"Used QGIS for mapping"}],authorized=True),
            source_record("cert","certificate","fixture:cert",[{"locator":"page:1","text":"Certificate of Completion: Mapping Course 2025"}],authorized=True),
            source_record("repo","repository","fixture:repo",[{"locator":"README:1","text":"Python prototype, planned release"}],authorized=True),
            source_record("job","jd","fixture:job",[{"locator":"line:1","text":"Requires PostGIS and 5 years experience"}],authorized=True)]
        self.p={"schemaVersion":"1.0","profileId":"synthetic","version":"v1","locale":"ar","claims":[]}
    def make(self,sid="cert",loc="page:1",quote="Mapping Course 2025",text="Completed Mapping Course 2025",cid="c1",pred="course"):
        return candidate(self.c,self.sources,claim_id=cid,subject_id="synthetic",predicate=pred,value=text,original_text=text,refs=[{"sourceId":sid,"locator":loc,"quote":quote}])
    def confirmed(self,f):
        q=propose(self.c,"v1",f,"proposal-"+f["claimId"])
        d={"decisionId":"d-"+f["claimId"],"proposalId":q["proposalId"],"proposalVersion":q["version"],"inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        return decide(self.c,"v1",f,q,d,self.sources)
    def test_review_only(self):
        c=contract("read_only","read",["cv"])
        with self.assertRaises(PermissionError):require_operation(c,"update_profile")
        with self.assertRaises(PermissionError):require_operation(c,"export")
    def test_narrow_scope(self):
        with self.assertRaises(PermissionError):contract("proofread","p",["cv"],allowed_operations=["update_profile"])
        c=contract("format_only","f",["cv"])
        with self.assertRaises(PermissionError):require_operation(c,"confirm_fact")
    def test_source_bound(self):
        with self.assertRaises(PermissionError):source_record("a","cv","p",[{"locator":"1","text":"x"}])
        with self.assertRaises(ValueError):self.make(quote="Professional License")
        with self.assertRaises(PermissionError):self.make("job","line:1","PostGIS","PostGIS expert")
    def test_decision_states(self):
        f=self.make();q=propose(self.c,"v1",f,"pr")
        d={"proposalId":"pr","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","factConfirmed":True,"semanticReviewed":True}
        for state in ["rejected","revised","deferred","delegated"]:
            with self.assertRaises(PermissionError):decide(self.c,"v1",f,q,{**d,"state":state},self.sources)
        with self.assertRaises(ValueError):decide(self.c,"v2",f,q,{**d,"state":"accepted"},self.sources)
        with self.assertRaises(ValueError):decide(self.c,"v1",{**f,"originalText":"Invented"},q,{**d,"state":"accepted"},self.sources)
    def test_multi_source_journey(self):
        facts=[self.confirmed(self.make()),self.confirmed(self.make("cv","p1","Used QGIS","Used QGIS for mapping","c2","skill"))]
        before=copy.deepcopy(self.p)
        profile=update_profile(self.c,self.p,facts,"v2")
        self.assertEqual(self.p,before)
        master=master_cv(self.c,profile,["c1","c2"],"m1")
        master_before=copy.deepcopy(master)
        c=contract("tailor","t2",["job","cv","cert"])
        a=tailored_cv(c,profile,master,"job-a",["c2"],"a")
        b=tailored_cv(c,profile,master,"job-b",["c1"],"b")
        self.assertEqual(master,master_before)
        self.assertNotEqual(a["entries"],b["entries"])
        with self.assertRaises(Exception):tailored_cv(c,profile,master,"job-a",["PostGIS"],"bad")
        with self.assertRaises(PermissionError):update_profile(c,profile,facts,"v3")
    def test_source_tamper(self):
        f=self.make();q=propose(self.c,"v1",f,"pr")
        d={"proposalId":"pr","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        changed=copy.deepcopy(self.sources);changed[1]["segments"][0]["text"]="changed"
        with self.assertRaises(PermissionError):decide(self.c,"v1",f,q,d,changed)
if __name__=="__main__":unittest.main()
