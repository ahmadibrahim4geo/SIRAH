import unittest
from scripts.privacy_scan import scan
class PrivacyTests(unittest.TestCase):
    def test_private_paths(self):
        for p in ["private/cv.txt","profile/data.json","data.private.json","source/cv.docx",".env","test.pdf"]:
            self.assertIn("private-or-unapproved-path",scan(p,b"x"))
    def test_synthetic_secret(self):
        self.assertIn("github-token",scan("sample.txt",b"ghp_"+b"A"*36))
        self.assertIn("private-key",scan("sample.txt",b"-----BEGIN "+b"PRIVATE KEY-----"))
    def test_normal_code(self):self.assertEqual(scan("scripts/code.py",b"print('safe')"),[])
if __name__=="__main__":unittest.main()
