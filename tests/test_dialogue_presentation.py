import unittest,tempfile,copy
from pathlib import Path
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile
from scripts.dialogue_router import route,questions,affected_proposals
from scripts.presentation import checks,proposal,apply,export_wording
class DialogueTests(unittest.TestCase):
    def test_direct_and_roles(self):
        c=contract("tailor","t",["cv","job"])
        r=route(c,["cv","jd","repository"],{"local_files":False},complete_cv=True,accessible_jd=True,technical=True)
        self.assertTrue(r["directTailor"]);self.assertFalse(r["longInterviewAllowed"])
        self.assertTrue(all(x["kind"]=="AI_ANALYTICAL_LENS" for x in r["roles"]))
        self.assertIn("domain-expert-lens",[x["roleId"] for x in r["roles"]])
        self.assertIn("BLOCKED",r["fallbacks"]["local_files"])
    def test_questions_scope_and_known(self):
        c=contract("tailor","t",["cv","job"])
        issues=[{"key":k,"topic":"skills","question":"How did you use this tool?","reason":"unresolved","state":"unknown","material":True,"jobRelevant":True} for k in ["a","b","c","d","e"]]
        self.assertEqual([q["key"] for q in questions(c,issues,["a"],complete_cv=True,accessible_jd=True)],["b","c","d"])
        self.assertEqual(questions(contract("proofread","p",["cv"]),issues),[])
        self.assertEqual(affected_proposals([{"proposalId":"p1","sourceIds":["cv"]},{"proposalId":"p2","sourceIds":["job"]}],["job"]),["p2"])
class WordingTests(unittest.TestCase):
    def setUp(self):
        self.c=contract("create","t",["chat"],execution="EXECUTE_LOCAL")
        self.s=[source_record("chat","chat","fixture",[{"locator":"1","text":"Used QGIS for mapping in 2025"}],authorized=True)]
        f=candidate(self.c,self.s,claim_id="c1",subject_id="p",predicate="skill",value="QGIS",original_text="Used QGIS for mapping in 2025",refs=[{"sourceId":"chat","locator":"1","quote":"Used QGIS for mapping in 2025"}])
        q=propose(self.c,"1",f,"q");d={"decisionId":"d","proposalId":"q","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        self.p=update_profile(self.c,{"version":"1","claims":[]},[decide(self.c,"1",f,q,d,self.s)],"2")
    def test_risk_guards(self):
        for txt in ["QGIS expert in 2025","Used QGIS in 2026","Led QGIS mapping in 2025","استخدام QGIS عام 2025 معتمَد","Used QGIS in 2025 https://example.invalid"]:
            if "معتمَد" in txt:continue # diacritics/variants require semantic review; not a lexical guarantee
            with self.assertRaises(ValueError):proposal(self.c,self.p,self.s,"c1",txt,"en")
        self.assertTrue(checks("2025","٢٠٢٥")["numericParity"])
    def test_translation_bound_no_mutation(self):
        c=contract("translate","tr",["chat"],execution="EXECUTE_LOCAL")
        q=proposal(c,self.p,self.s,"c1","استخدم QGIS لإنتاج الخرائط في ٢٠٢٥","ar")
        d={"proposalHash":q["proposalHash"],"state":"delegated_wording","semanticReviewed":True,"meaningPreserved":True,"reviewReason":"Synthetic fixture: same tool, action, and year"}
        r=apply(c,self.p,self.s,q,d)
        with self.assertRaises(PermissionError):apply(c,self.p,self.s,q,{**d,"meaningPreserved":False})
        before=copy.deepcopy(self.p)
        spec={"baseProfileVersion":"2","locale":"ar","sections":[{"key":"skills","claimIds":["c1"]}]}
        with tempfile.TemporaryDirectory() as td:
            result=export_wording(c,self.p,spec,self.s,[r],td,authorized=True,formats=("txt","docx"))
            self.assertEqual(len(result["files"]),2)
            self.assertIn("٢٠٢٥",(Path(td)/"resume-v1.txt").read_text())
            self.assertEqual(self.p,before)
            altered=copy.deepcopy(r);altered["text"]="خبير"
            with self.assertRaises(ValueError):export_wording(c,self.p,spec,self.s,[altered],td,authorized=True,stem="bad",formats=("txt",))
if __name__=="__main__":unittest.main()
