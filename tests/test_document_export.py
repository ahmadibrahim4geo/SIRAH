import tempfile, unittest, zipfile, io
from pathlib import Path
from scripts.document_export import export, select, make_docx, make_html
from adapters.local_sources import parse_bytes
from adapters.local_ocr import read_image
C={"claimId":"c1","originalText":"استخدام GIS لإنتاج الخرائط","verificationStatus":"user_confirmed","semanticReview":True,"sourceIds":["s1"],"locators":["chat:1"]}
P={"claims":[C],"version":"1"}
class ExportTests(unittest.TestCase):
    def test_arabic_docx(self):
        entries=select(P,["c1"])
        data=make_docx(entries,"ar")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIn(b"w:bidi",z.read("word/document.xml"))
        self.assertIn(C["originalText"],[x["text"] for x in parse_bytes(data,".docx")["segments"]])
    def test_unsafe_html(self):
        h=make_html([{"text":"<script>"}],"ar")
        self.assertIn(b'dir="rtl"',h)
        self.assertNotIn(b"<script>",h)
    def test_pending_rejected(self):
        with self.assertRaises(ValueError):select({"claims":[{**C,"verificationStatus":"extracted_pending"}]},["c1"])
    def test_export_private(self):
        with tempfile.TemporaryDirectory() as td:
            r=export(P,["c1"],td,authorized=True,locale="ar",formats=("docx","html","txt","md","json","pdf"))
            self.assertEqual(len(r["files"]),5)
            self.assertEqual(r["checks"]["pdf"],"BLOCKED")
            self.assertEqual(r["checks"]["nativeVisualReview"],"NOT_RUN")
            self.assertTrue((Path(td)/"resume-v1.docx").is_file())
            with self.assertRaises(FileExistsError):export(P,["c1"],td,authorized=True,locale="ar")
    def test_no_approval(self):
        with self.assertRaises(PermissionError):export(P,["c1"],".")
        with self.assertRaises(PermissionError):read_image(".","certificate.png")
    def test_multiline_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            r=export({"claims":[{**C,"originalText":"A\nB\tC"}]},["c1"],td,authorized=True,formats=("docx",))
            self.assertEqual(r["checks"]["docxXmlRoundtrip"],"PASS")
    def test_contact_privacy(self):
        with tempfile.TemporaryDirectory() as td:
            cp={"claims":[{**C,"predicate":"email","originalText":"person@example.invalid","sensitivity":"contact"}]}
            with self.assertRaises(PermissionError):export(cp,["c1"],td,authorized=True,formats=("txt",))
            r=export(cp,["c1"],td,authorized=True,include_contact=True,formats=("txt",))
            self.assertEqual(len(r["files"]),1)
            restricted={"claims":[{**C,"predicate":"identity","sensitivity":"restricted"}]}
            with self.assertRaises(PermissionError):export(restricted,["c1"],td,authorized=True,include_contact=True,stem="restricted")
if __name__=="__main__":unittest.main()
