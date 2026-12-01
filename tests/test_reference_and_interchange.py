import unittest,json
from scripts.reference_style import analyze_reference
from adapters.json_resume_adapter import ingest,reexport_original
from scripts.document_export import make_docx
class ReferenceTests(unittest.TestCase):
    def test_style_not_personal(self):
        d=make_docx([{"text":"SYNTHETIC PRIVATE PERSON"}],"ar")
        a=analyze_reference(d,authorized=True)
        self.assertNotIn("SYNTHETIC PRIVATE PERSON",str(a));self.assertTrue(a["rtlMarkup"])
        self.assertTrue(a["sections"]);self.assertTrue(a["horizontalRuleMarkup"])
        with self.assertRaises(PermissionError):analyze_reference(d)
    def test_json_resume_preserve_extensions(self):
        obj={"basics":{"name":"Synthetic","email":"sample@example.invalid"},"skills":[{"name":"QGIS"}],"extension":{"unknown":[1,2]}}
        r=ingest(json.dumps(obj).encode(),authorized=True)
        self.assertIn("extension",r["unmappedTopLevel"])
        self.assertEqual(json.loads(reexport_original(r,authorized=True)),obj)
        self.assertTrue(all(x["state"]=="extracted_pending" for x in r["segments"]))
        self.assertIn("/skills/0/name",[x["locator"] for x in r["segments"]])
    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):ingest(b'{"work":[],"work":[1]}',authorized=True)
if __name__=="__main__":unittest.main()
