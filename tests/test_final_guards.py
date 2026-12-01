import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from adapters.local_sources import inventory,duplicate_inventory
from adapters.github_snapshot import inspect_many
from scripts.safe_markdown import literal
from scripts.lint_skill import run
class FinalGuards(unittest.TestCase):
    def test_duplicates_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"a.txt").write_text("Course A 2024");(p/"b.txt").write_text("Course A 2024");(p/"c.txt").write_text("Course A 2025")
            r=duplicate_inventory(inventory(p,authorized=True)["records"])
            self.assertEqual(len(r),1);self.assertEqual(set(r[0]["locators"]),{"a.txt","b.txt"})
            self.assertEqual(len(list(p.iterdir())),3)
    def test_explicit_repo_list(self):
        def fake(url,**kwargs):
            if "protected" in url:raise PermissionError("not accessible")
            return {"status":"PARTIAL","technologiesConfirmed":[],"testExecution":"NOT_RUN"}
        with patch("adapters.github_snapshot.inspect_public",side_effect=fake) as f:
            r=inspect_many(["https://github.com/example/repo","https://github.com/example/repo.git","https://github.com/example/protected"],authorized=True)
            self.assertEqual([x["status"] for x in r["records"]],["PARTIAL","SKIP","BLOCKED"])
            self.assertEqual(f.call_count,2)
    def test_markdown_literal(self):
        out=literal("<script>alert(1)</script> [x](javascript:bad)")
        self.assertNotIn("<script>",out);self.assertNotIn("[x](javascript:",out)
    def test_lint(self):self.assertEqual(run()["status"],"PASS")
if __name__=="__main__":unittest.main()
