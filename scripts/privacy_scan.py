"""Conservative repository/package release guard; report paths/categories only."""
import argparse,re,subprocess,zipfile
from pathlib import Path,PurePosixPath
PRIVATE_PARTS={"private","profile","exports","source","workspace","drafts","jobs","audit","dist","__pycache__"}
BAD_SUFFIX={".docx",".pdf",".xlsx",".jpg",".jpeg",".png",".key",".pem",".pfx",".sqlite",".db"}
PATTERNS={
"private-key":re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
"github-token":re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b"),
"aws-access-key":re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
"openai-style-key":re.compile(rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b"),
}
def scan(path,data):
    p=PurePosixPath(path);hits=[]
    if p.is_absolute() or ".." in p.parts or any(x.lower() in PRIVATE_PARTS for x in p.parts) or p.name.lower().endswith(".private.json") or p.name.startswith(".env") or p.suffix.lower() in BAD_SUFFIX:hits.append("private-or-unapproved-path")
    for name,pattern in PATTERNS.items():
        if pattern.search(data):hits.append(name)
    return hits
def tracked(root,staged=False):
    root=Path(root);args=["git","ls-files","-z","--cached"]
    if staged:args=["git","diff","--cached","--name-only","--diff-filter=ACMR","-z"]
    files=subprocess.check_output(args,cwd=root).split(b"\0");issues=[]
    for raw in files:
        if not raw:continue
        path=raw.decode("utf-8")
        data=subprocess.check_output(["git","show",":"+path],cwd=root)
        issues.extend({"path":path,"category":x} for x in scan(path,data))
    return issues
def archive(path):
    issues=[]
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            issues.extend({"path":n,"category":x} for x in scan(n,z.read(n)))
    return issues
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--staged",action="store_true");p.add_argument("--zip",nargs="*");a=p.parse_args()
    issues=tracked(Path(__file__).resolve().parents[1],a.staged)
    for z in a.zip or []:issues.extend(archive(z))
    import json
    print(json.dumps({"status":"FAIL" if issues else "PASS","issues":issues,"limitations":["known patterns and path rules only; not proof of zero PII or secrets"]}))
    raise SystemExit(bool(issues))
