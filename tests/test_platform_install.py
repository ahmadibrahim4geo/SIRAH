import tempfile,unittest
from pathlib import Path
from scripts.install_skill import install,TARGETS
from scripts.build_packages import paths,ROOT
class PlatformTests(unittest.TestCase):
    def test_all_project_paths(self):
        with tempfile.TemporaryDirectory() as td:
            for name,record in TARGETS.items():
                p=Path(td)/name;p.mkdir()
                result=install(p,name,authorized=True)
                target=p/record["path"]
                self.assertEqual(Path(result["path"]),target)
                self.assertTrue((target/"SKILL.md").read_text().startswith("---\nname: sirah\n"))
                self.assertEqual(result["hostTest"],"NOT_RUN")
                with self.assertRaises(FileExistsError):install(p,name,authorized=True)
    def test_authorization_and_linked_parent(self):
        with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory() as other:
            p=Path(td)
            with self.assertRaises(PermissionError):install(p,"codex")
            try:(p/".agents").symlink_to(other,target_is_directory=True)
            except OSError:self.skipTest("symlink unavailable")
            with self.assertRaises(ValueError):install(p,"codex",authorized=True)
            self.assertEqual(list(Path(other).iterdir()),[])
    def test_unlisted_file_excluded(self):
        p=ROOT/"docs"/"synthetic-unlisted-fixture.md"
        self.assertFalse(p.exists())
        try:
            p.write_text("synthetic unlisted")
            self.assertNotIn(p,paths("full"))
        finally:p.unlink(missing_ok=True)
if __name__=="__main__":unittest.main()
