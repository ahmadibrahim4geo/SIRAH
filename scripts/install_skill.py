"""Explicit local project installation; never overwrite an existing skill."""
from pathlib import Path,PurePosixPath
import json,shutil,argparse,tempfile,hashlib
from scripts.build_packages import ROOT,paths
TARGETS=json.loads((ROOT/"scripts/platform-targets.json").read_text(encoding="utf-8"))["targets"]
def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(),"st_file_attributes",0)&1024)
def install(project,platform,*,authorized=False):
    if not authorized:raise PermissionError("explicit installation authorization required")
    if platform not in TARGETS:raise ValueError("unsupported platform")
    project=Path(project)
    if linked(project):raise ValueError("linked project root")
    project=project.resolve(strict=True)
    if not project.is_dir() or project.is_relative_to(ROOT):raise ValueError("select an existing separate project")
    parts=PurePosixPath(TARGETS[platform]["path"]).parts
    parent=project
    for part in parts[:-1]:
        if part in (".",".."):raise ValueError("unsafe target")
        parent=parent/part
        if parent.exists() or parent.is_symlink():
            if linked(parent) or not parent.is_dir() or not parent.resolve().is_relative_to(project):raise ValueError("unsafe target parent")
        else:parent.mkdir()
    dest=parent/parts[-1]
    if dest.exists() or dest.is_symlink():raise FileExistsError("existing skill not replaced")
    manifest=[]
    with tempfile.TemporaryDirectory(prefix=".sirah-stage-",dir=parent) as td:
        staging=Path(td)/"sirah";staging.mkdir()
        for p in paths("full"):
            rel=p.relative_to(ROOT)
            if any(linked(q) for q in [p,*p.parents] if q!=ROOT and q.is_relative_to(ROOT)) or not p.resolve().is_relative_to(ROOT):raise ValueError("linked source")
            out=staging/rel;out.parent.mkdir(parents=True,exist_ok=True)
            data=p.read_bytes();out.write_bytes(data)
            manifest.append({"path":rel.as_posix(),"sha256":hashlib.sha256(data).hexdigest()})
        if not (staging/"SKILL.md").read_text(encoding="utf-8").startswith("---\nname: sirah\n"):raise ValueError("invalid skill identity")
        (staging/"INSTALL_MANIFEST.json").write_text(json.dumps({"platform":platform,"files":manifest,"hostTest":"NOT_RUN"},indent=2)+"\n",encoding="utf-8")
        dest.mkdir()
        for p in staging.iterdir():
            if p.is_dir():shutil.copytree(p,dest/p.name)
            else:shutil.copy2(p,dest/p.name)
    return {"path":str(dest),"files":len(manifest),"status":"PASS_FILE_INSTALL_ONLY","hostTest":"NOT_RUN"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description="Install SIRAH into a selected project")
    p.add_argument("platform",choices=sorted(TARGETS));p.add_argument("project");p.add_argument("--authorize",action="store_true")
    a=p.parse_args();print(json.dumps(install(a.project,a.platform,authorized=a.authorize)))
