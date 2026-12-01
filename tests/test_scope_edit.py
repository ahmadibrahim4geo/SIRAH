import unittest,tempfile,zipfile,io
from pathlib import Path
from scripts.scope_edit import proposal,apply,edit_file,_docx_parts,sha
from scripts.advisory_session import contract
from scripts.structured_resume import layout,docx
def doc():
    c=lambda i,t:{"claimId":i,"originalText":t,"verificationStatus":"user_confirmed","semanticReview":True,"sourceIds":["s"],"locators":["1"]}
    return docx(layout({"version":"1","claims":[c("a","Maping"),c("b","QGIS")]},{"baseProfileVersion":"1","sections":[{"key":"skills","claimIds":["a","b"]}]}))
def approval(p):return {"state":"accepted","proposalHash":p["proposalHash"],"semanticReviewed":True}
class ScopeTests(unittest.TestCase):
    def test_arabic_byte_patch(self):
        c=contract("proofread","t",["cv.txt"]);raw="السيره الذاتية\nQGIS 2025".encode()
        old="السيره".encode();p=proposal(c,raw,".txt",[{"kind":"spelling","byteStart":0,"before":"السيره","after":"السيرة"}])
        b,r=apply(c,raw,p,approval(p));self.assertEqual(b,"السيرة الذاتية\nQGIS 2025".encode())
    def test_docx_exact_paragraph(self):
        c=contract("proofread","t",["cv.docx"]);raw=doc()
        p=proposal(c,raw,".docx",[{"kind":"spelling","paragraph":3,"before":"Maping","after":"Mapping"}])
        out,r=apply(c,raw,p,approval(p));a,b=_docx_parts(raw),_docx_parts(out)
        self.assertEqual(set(a),set(b));self.assertTrue(all(a[k]==b[k] for k in a if k!="word/document.xml"))
        self.assertEqual(b["word/document.xml"],a["word/document.xml"].replace(b"Maping",b"Mapping"))
    def test_format_only(self):
        c=contract("format_only","t",["cv.docx"]);raw=doc()
        p=proposal(c,raw,".docx",[{"property":"color","before":"1F4E79","after":"123456"}])
        # Multiple matching color tokens must be refused; use unique explicit style token.
        with self.assertRaises(ValueError):apply(c,raw,p,approval(p))
        p=proposal(c,raw,".docx",[{"property":"sz","before":"36","after":"38"}])
        out,_=apply(c,raw,p,approval(p));a,b=_docx_parts(raw),_docx_parts(out)
        self.assertTrue(all(a[k]==b[k] for k in a if k!="word/styles.xml"))
    def test_stale_and_overlap(self):
        c=contract("edit_selected","t",["cv.txt"]);raw=b"abc def"
        p=proposal(c,raw,".txt",[{"byteStart":0,"before":"abc","after":"xyz"}])
        with self.assertRaises(ValueError):apply(c,raw+b"!",p,approval(p))
        with self.assertRaises(PermissionError):apply(c,raw,p,{**approval(p),"state":"deferred"})
        q=proposal(c,raw,".txt",[{"byteStart":0,"before":"abc","after":"x"},{"byteStart":1,"before":"bc","after":"z"}])
        with self.assertRaises(ValueError):apply(c,raw,q,approval(q))
    def test_original_and_collision(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);raw=b"Maping";(d/"cv.txt").write_bytes(raw)
            c=contract("proofread","t",["cv.txt"],execution="EXECUTE_LOCAL")
            p=proposal(c,raw,".txt",[{"kind":"spelling","byteStart":0,"before":"Maping","after":"Mapping"}])
            r=edit_file(c,d,"cv.txt",p,approval(p),d,authorized=True,output_name="copy.txt")
            self.assertEqual((d/"cv.txt").read_bytes(),raw);self.assertEqual((d/"copy.txt").read_bytes(),b"Mapping")
            with self.assertRaises(FileExistsError):edit_file(c,d,"cv.txt",p,approval(p),d,authorized=True,output_name="copy.txt")
if __name__=="__main__":unittest.main()
