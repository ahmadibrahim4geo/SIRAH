import unittest,copy,tempfile,json
from pathlib import Path
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile
from scripts.private_transfer import pack,unpack,export_private
from scripts.companions import outline
class TransferTests(unittest.TestCase):
    def setUp(self):
        self.c=contract("create","t",["s"])
        self.sources=[source_record("s","chat","fixture",[{"locator":"1","text":"Used QGIS"}],authorized=True)]
        f=candidate(self.c,self.sources,claim_id="c1",subject_id="p",predicate="skill",value="QGIS",original_text="Used QGIS",refs=[{"sourceId":"s","locator":"1","quote":"Used QGIS"}])
        q=propose(self.c,"1",f,"q")
        d={"decisionId":"d","proposalId":"q","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
        self.p=update_profile(self.c,{"profileId":"synthetic","version":"1","claims":[]},[decide(self.c,"1",f,q,d,self.sources)],"2")
    def test_lossless_roundtrip(self):
        b=pack(self.p,self.sources,authorized=True,include_private=True)
        r=unpack(b,authorized=True);self.assertEqual(r["profile"],self.p);self.assertEqual(r["sources"],self.sources)
    def test_explicit_consent_and_mutation(self):
        with self.assertRaises(PermissionError):pack(self.p,self.sources,authorized=True)
        b=pack(self.p,self.sources,authorized=True,include_private=True)
        with self.assertRaises(PermissionError):unpack(b)
        with self.assertRaises(ValueError):unpack(b.replace(b"Used QGIS",b"Led project"),authorized=True)
    def test_exclusive_private_file(self):
        with tempfile.TemporaryDirectory() as td:
            p=export_private(self.p,self.sources,td,authorized=True,include_private=True)
            self.assertTrue(p.name.endswith(".private.json"))
            with self.assertRaises(FileExistsError):export_private(self.p,self.sources,td,authorized=True,include_private=True)
    def test_companion_exact_claims(self):
        c=contract("advisory","a",["s"])
        for kind in ["cover_letter","linkedin","portfolio","interview"]:
            r=outline(c,self.p,self.sources,["c1"],kind)
            self.assertEqual(r["entries"],[{"claimId":"c1","text":"Used QGIS"}])
            self.assertEqual(r["status"],"PARTIAL")
if __name__=="__main__":unittest.main()
