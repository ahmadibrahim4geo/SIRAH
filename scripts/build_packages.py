"""Deterministic source packages; explicit allowlist; no user workspace or secrets."""
from pathlib import Path
import hashlib, json, re, zipfile, argparse
ROOT=Path(__file__).resolve().parents[1]
ALLOWLIST=ROOT/"scripts/package-allowlist.json"
def paths(kind):
    if kind=="standalone":
        return [ROOT/"packages/standalone/SKILL.md",ROOT/"packages/standalone/SIRAH.md"]
    if kind not in {"full","agent-skill"}:raise ValueError("unknown package")
    approved=json.loads(ALLOWLIST.read_text(encoding="utf-8"))
    if not isinstance(approved,list) or len(approved)!=len(set(approved)):raise ValueError("invalid source allowlist")
    out=[]
    for name in approved:
        if not isinstance(name,str) or "\\" in name or name.startswith("/") or any(x in ("",".","..","private","profile","exports","source","workspace","drafts","jobs","audit","dist") or x.startswith(".") for x in name.split("/")):
            raise ValueError("unsafe allowlist member")
        p=ROOT/name
        if not p.is_file() or not p.resolve().is_relative_to(ROOT):raise ValueError("missing or unsafe approved source")
        out.append(p)
    return sorted(out)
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
        if kind=="agent-skill":name="sirah/"+name
        data[name]=p.read_bytes()
    manifest={"kind":kind,"status":"development_snapshot_not_host_certified","files":[{"path":n,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)} for n,b in sorted(data.items())]}
    data["sirah/MANIFEST.json" if kind=="agent-skill" else "MANIFEST.json"]=json.dumps(manifest,indent=2,sort_keys=True).encode()+b"\n"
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
    p.add_argument("directory");p.add_argument("kind",choices=["standalone","full","agent-skill"]);a=p.parse_args();print(json.dumps({"files":len(build(a.directory,a.kind)["files"])}))
