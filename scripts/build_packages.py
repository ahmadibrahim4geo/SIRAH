"""Deterministic source packages; explicit allowlist; no user workspace or secrets."""
from pathlib import Path
import hashlib, json, re, zipfile, argparse
ROOT=Path(__file__).resolve().parents[1]
STATIC={"README.md","README.ar.md","AGENTS.md","SKILL.md","NOTICE.md","SECURITY.md","ROADMAP.md","CHANGELOG.md","CONTRIBUTING.md"}
DIRS={"core":{".md",".json"},"skills":{".md"},"schemas":{".json"},"scripts":{".py",".mjs"},"adapters":{".py"},"templates":{".json",".md"},"docs":{".md"},"packages/standalone":{".md"}}
def paths(kind):
    if kind=="standalone":
        return [ROOT/"packages/standalone/SKILL.md",ROOT/"packages/standalone/SIRAH.md"]
    if kind!="full": raise ValueError("unknown package")
    out=[ROOT/x for x in sorted(STATIC) if (ROOT/x).is_file()]
    for directory,exts in DIRS.items():
        for p in (ROOT/directory).rglob("*"):
            rel=p.relative_to(ROOT)
            if any(x.startswith(".") or x in {"__pycache__","private","profile","exports","source","workspace","drafts","jobs","audit","dist"} for x in rel.parts):
                continue
            if p.is_file() and p.suffix in exts:out.append(p)
    return sorted(set(out))
def build(outdir,kind):
    outdir=Path(outdir).resolve(strict=True)
    if outdir.is_relative_to(ROOT):raise ValueError("output outside repo required")
    selected=paths(kind)
    data={}
    for p in selected:
        if any(q.is_symlink() for q in [p,*p.parents] if q!=ROOT and q.is_relative_to(ROOT)) or not p.resolve().is_relative_to(ROOT):
            raise ValueError("linked source rejected")
        name=p.relative_to(ROOT).as_posix()
        if kind=="standalone":name=p.name
        data[name]=p.read_bytes()
    manifest={"kind":kind,"status":"development_snapshot_not_host_certified","files":[{"path":n,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)} for n,b in sorted(data.items())]}
    data["MANIFEST.json"]=json.dumps(manifest,indent=2,sort_keys=True).encode()+b"\n"
    dest=outdir/f"sirah-{kind}.zip"
    with dest.open("xb") as f,zipfile.ZipFile(f,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,body in sorted(data.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,body)
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    with (outdir/(dest.name+".sha256")).open("x",encoding="ascii") as f:f.write(digest+"  "+dest.name+"\n")
    return manifest
if __name__=="__main__":
    p=argparse.ArgumentParser(description="Build source-only development package in an external directory")
    p.add_argument("directory");p.add_argument("kind",choices=["standalone","full"]);a=p.parse_args();print(json.dumps({"files":len(build(a.directory,a.kind)["files"])}))
