import io, tempfile, unittest, zipfile
from pathlib import Path
from adapters.local_sources import inventory, parse_bytes
from adapters.career_candidates import credential_candidate, skill_candidates
from adapters.github_snapshot import repo_slug, summarize_snapshot, inspect_public

def archive(items):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for name,content in items.items(): z.writestr(name,content)
    return b.getvalue()
class SourceTests(unittest.TestCase):
    def test_text_ar(self):
        r=parse_bytes("شهادة إتمام\nاسم الدورة: تدريب".encode(),".txt")
        self.assertEqual(r["segments"][1]["locator"],"line:2")
        self.assertEqual(r["segments"][0]["state"],"extracted_pending")
    def test_csv_no_attribution(self):
        r=parse_bytes(b"Project,Team\nA,B\n",".csv")
        self.assertEqual(r["segments"][-1]["locator"],"row:2:column:2")
    def test_docx_body(self):
        r=parse_bytes(archive({"word/document.xml":'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Mapping</w:t></w:r></w:p></w:body></w:document>'}),".docx")
        self.assertEqual(r["segments"][0]["text"],"Mapping")
    def test_xlsx_raw(self):
        r=parse_bytes(archive({"xl/worksheets/sheet1.xml":'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c r="A1" t="inlineStr"><is><t>Project</t></is></c><c r="B1"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>'}),".xlsx")
        self.assertTrue(r["segments"][1]["formulaPresent"])
        self.assertEqual(r["status"],"PARTIAL")
    def test_zip_traversal(self):
        self.assertEqual(parse_bytes(archive({"../evil":"x"}),".docx")["status"],"BLOCKED")
    def test_xml_entity(self):
        self.assertEqual(parse_bytes(archive({"word/document.xml":'<!DOCTYPE foo [<!ENTITY x "bad">]><foo>&x;</foo>'}),".docx")["status"],"BLOCKED")
    def test_image_no_ocr(self):
        self.assertEqual(parse_bytes(b"image",".png")["status"],"BLOCKED")
    def test_authorization(self):
        with self.assertRaises(PermissionError): inventory(".")
        with self.assertRaises(PermissionError): inspect_public("https://github.com/a/b")
    def test_folder_readonly_and_symlink(self):
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as outside:
            root=Path(td); f=root/"certificate.txt"; f.write_text("Course A",encoding="utf-8")
            external=Path(outside)/"secret.txt"; external.write_text("NEVER READ",encoding="utf-8")
            try: (root/"link.txt").symlink_to(external)
            except OSError: self.skipTest("symlinks unavailable")
            r=inventory(root,authorized=True)
            rows={x["locator"]:x for x in r["records"]}
            self.assertEqual(rows["link.txt"]["status"],"SKIP")
            self.assertEqual(f.read_text(),"Course A")
            self.assertNotIn("NEVER READ",str(r))
    def test_limit(self):
        with tempfile.TemporaryDirectory() as td:
            for i in range(3): (Path(td)/f"{i}.txt").write_text("x")
            r=inventory(td,authorized=True,max_entries=1)
            self.assertEqual(len(r["records"]),1)
            self.assertEqual(r["status"],"PARTIAL")
    def test_credential(self):
        s=[{"text":"Certificate of Completion\nTitle: Course A\nHolder: Other Person\nCompletion date: 2025-03\nIssue date: 2025-04","locator":"page:1"}]
        c=credential_candidate(s,"Candidate")
        self.assertEqual(c["credentialType"],"completion")
        self.assertEqual(c["holderMatch"],"needs_review")
        self.assertEqual(c["fields"]["completionDate"]["value"],"2025-03")
        self.assertEqual(c["authenticityStatus"],"not_verified")
    def test_skill_unknown(self):
        self.assertIsNone(skill_candidates(["QGIS"])[0]["proficiencySelfReported"])
    def test_repo_slug(self):
        self.assertEqual(repo_slug("https://github.com/example/project.git"),"example/project")
        for u in ["https://github.com.evil.test/a/b","https://github.com/a/../b","https://github.com/a/b?x=1"]:
            with self.assertRaises(ValueError): repo_slug(u)
    def test_repo_no_author_inference(self):
        r=summarize_snapshot({"full_name":"example/project","fork":True},{"sha":"a"*40},{"Python":12},[{"tag_name":"v1","draft":False}],"Planned feature",{"tree":[{"path":"test.py","type":"blob"}]})
        self.assertEqual(r["technologiesConfirmed"],[])
        self.assertEqual(r["testExecution"],"NOT_RUN")
        self.assertEqual(r["attributionStatus"],"needs_user_confirmation")
if __name__=="__main__": unittest.main()
