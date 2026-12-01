import io,tempfile,unittest,zipfile
from pathlib import Path
from scripts.structured_resume import layout,docx,html_doc,verify_docx,export_structured
def c(i,t,p="skill",**extra):
    return {"claimId":i,"predicate":p,"originalText":t,"verificationStatus":"user_confirmed","semanticReview":True,"sourceIds":["s"],"locators":["chat:1"],**extra}
P={"version":"v1","claims":[c("n","Synthetic Candidate","name"),c("h","GIS Specialist","headline"),c("s","Spatial analysis"),c("p","QGIS & Python"),c("e","Example degree","education"),c("x","candidate@example.invalid","email",sensitivity="contact"),c("q","Private ID","identity",sensitivity="restricted")]}
S={"baseProfileVersion":"v1","locale":"en","identity":{"nameClaimId":"n","headlineClaimId":"h"},"sections":[{"key":"expertise","claimIds":["s","p"]},{"key":"education","claimIds":["e"]}]}
class StructuredTests(unittest.TestCase):
    def test_classic_grid(self):
        v=layout(P,S);r=verify_docx(docx(v),v)
        self.assertEqual(r["tableCount"],1);self.assertIn(b"Specialized Expertise",html_doc(v))
    def test_ats_linear(self):
        v=layout(P,{**S,"template":"classic-ats","expertiseGrid":True})
        self.assertEqual(verify_docx(docx(v),v)["tableCount"],0)
        self.assertNotIn(b'class="grid"',html_doc(v))
    def test_rtl(self):
        v=layout(P,{**S,"locale":"ar-EG","page":"Letter","fontPt":12,"marginCm":1.8})
        with zipfile.ZipFile(io.BytesIO(docx(v))) as z:
            self.assertIn(b"w:bidiVisual",z.read("word/document.xml"))
            self.assertIn(b"12240",z.read("word/document.xml"))
            self.assertIn(b"Heading1",z.read("word/styles.xml"))
        self.assertIn(b'dir="rtl"',html_doc(v))
    def test_contact_optin(self):
        s={**S,"identity":{**S["identity"],"contactClaimIds":["x"]}}
        with self.assertRaises(PermissionError):layout(P,s)
        v=layout(P,{**s,"includeContact":True})
        self.assertIn(b"candidate@example.invalid",html_doc(v))
        with self.assertRaises(PermissionError):layout(P,{**S,"sections":[{"key":"skills","claimIds":["x"]}]})
        with self.assertRaises(PermissionError):layout(P,{**S,"includeContact":True,"identity":{"contactClaimIds":["q"]}})
    def test_stale_and_repeated(self):
        with self.assertRaises(ValueError):layout(P,{**S,"baseProfileVersion":"old"})
        with self.assertRaises(ValueError):layout(P,{**S,"sections":[{"key":"expertise","claimIds":["s"]},{"key":"education","claimIds":["s"]}]})
    def test_export_safe_and_private(self):
        with tempfile.TemporaryDirectory() as td:
            r=export_structured(P,S,td,authorized=True)
            self.assertEqual(len(r["files"]),5)
            self.assertNotIn(b"chat:1",(Path(td)/"resume-v1.json").read_bytes())
            self.assertNotIn(b"Private ID",(Path(td)/"resume-v1.json").read_bytes())
            with self.assertRaises(FileExistsError):export_structured(P,S,td,authorized=True)
    def test_exact_contact_links(self):
        p={**P,"claims":[*P["claims"],c("url","https://example.invalid/project?a=1&b=2","website"),c("unsafe","javascript:alert(1)","website")]}
        v=layout(p,{**S,"includeContact":True,"identity":{"contactClaimIds":["x","url","unsafe"]}})
        data=docx(v)
        self.assertEqual(verify_docx(data,v)["linkTargets"],"PASS")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            rel=z.read("word/_rels/document.xml.rels")
            self.assertIn(b"https://example.invalid/project?a=1&amp;b=2",rel)
            self.assertIn(b"mailto:candidate@example.invalid",rel)
            self.assertNotIn(b"javascript:",rel)
        self.assertNotIn(b'href="javascript:',html_doc(v))
if __name__=="__main__":unittest.main()
