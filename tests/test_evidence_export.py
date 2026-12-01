import copy,tempfile,unittest
from pathlib import Path
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile,source_digest
from scripts.evidence_export import export_reviewed
class BoundTests(unittest.TestCase):
    def setUp(self):
        self.c=contract("update","t",["cv"],execution="EXECUTE_LOCAL")
        self.sources=[source_record("cv","cv","fixture",[{"locator":"p1","text":"Used QGIS"}],authorized=True)]
        self.p={"version":"v1","claims":[]}
        self.f=candidate(self.c,self.sources,claim_id="c1",subject_id="person",predicate="skill",value="QGIS",original_text="Used QGIS",refs=[{"sourceId":"cv","locator":"p1","quote":"Used QGIS"}])
        self.q=propose(self.c,"v1",self.f,"q")
        self.d={"decisionId":"d","proposalId":"q","proposalVersion":"1","inputHash":self.q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
    def confirmed(self):return decide(self.c,"v1",self.f,self.q,self.d,self.sources)
    def test_changed_fact_rejected(self):
        f=self.confirmed();f["originalText"]="Led an enterprise project"
        with self.assertRaises(ValueError):update_profile(self.c,self.p,[f],"v2")
    def test_stale_and_wrong_contract(self):
        f=self.confirmed()
        with self.assertRaises(ValueError):update_profile(self.c,{**self.p,"version":"v2"},[f],"v3")
        with self.assertRaises(ValueError):update_profile({**self.c,"taskId":"other"},self.p,[f],"v2")
    def test_relabel_source(self):
        s=copy.deepcopy(self.sources);s[0]["type"]="jd"
        with self.assertRaises(PermissionError):decide(self.c,"v1",self.f,self.q,self.d,s)
    def test_modified_reference(self):
        f=copy.deepcopy(self.f);f["evidenceRefs"][0]["quote"]="invented"
        q=propose(self.c,"v1",f,"q")
        with self.assertRaises(ValueError):decide(self.c,"v1",f,q,{**self.d,"inputHash":q["inputHash"]},self.sources)
    def test_export_and_tamper(self):
        p=update_profile(self.c,self.p,[self.confirmed()],"v2")
        spec={"baseProfileVersion":"v2","sections":[{"key":"skills","claimIds":["c1"]}]}
        with tempfile.TemporaryDirectory() as td:
            r=export_reviewed(self.c,p,spec,self.sources,td,authorized=True,formats=("docx","txt"))
            self.assertEqual(len(r["files"]),2)
            self.assertIn("Used QGIS",(Path(td)/"resume-v1.txt").read_text())
            self.assertNotIn("fixture",(Path(td)/"resume-v1.txt").read_text())
            bad=copy.deepcopy(p);bad["claims"][0]["originalText"]="Expert"
            with self.assertRaises(ValueError):export_reviewed(self.c,bad,spec,self.sources,td,authorized=True,stem="bad")
            with self.assertRaises(PermissionError):export_reviewed({**self.c,"executionMode":"ADVISE_ONLY"},p,spec,self.sources,td,authorized=True,stem="bad")
    def test_format_only_cannot_rebuild(self):
        p=update_profile(self.c,self.p,[self.confirmed()],"v2")
        spec={"baseProfileVersion":"v2","sections":[{"key":"skills","claimIds":["c1"]}]}
        c=contract("format_only","layout",["cv"],execution="EXECUTE_LOCAL")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(PermissionError):export_reviewed(c,p,spec,self.sources,td,authorized=True)
            self.assertEqual(list(Path(td).iterdir()),[])
if __name__=="__main__":unittest.main()
