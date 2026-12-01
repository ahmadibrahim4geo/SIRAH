import tempfile,unittest,zipfile,hashlib,json
from pathlib import Path
from scripts.build_packages import build
class PackageTests(unittest.TestCase):
    def test_standalone_deterministic(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            build(a,"standalone");build(b,"standalone")
            x=Path(a)/"sirah-standalone.zip";y=Path(b)/"sirah-standalone.zip"
            self.assertEqual(x.read_bytes(),y.read_bytes())
            with zipfile.ZipFile(x) as z:
                self.assertEqual(set(z.namelist()),{"SKILL.md","SIRAH.md","MANIFEST.json"})
                for row in json.loads(z.read("MANIFEST.json"))["files"]:
                    self.assertEqual(hashlib.sha256(z.read(row["path"])).hexdigest(),row["sha256"])
    def test_full_no_private_dirs(self):
        with tempfile.TemporaryDirectory() as td:
            m=build(td,"full")
            self.assertIn("SKILL.md",{f["path"] for f in m["files"]})
            self.assertFalse(any(x["path"].startswith(("private/","profile/","exports/","source/","tests/","examples/")) for x in m["files"]))
if __name__=="__main__":unittest.main()
