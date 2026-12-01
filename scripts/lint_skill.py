"""Offline structural checks for skill metadata, registry and local links."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]
def run():
    registry=json.loads((ROOT/"core/skill-registry.json").read_text())
    names=set();paths=[ROOT/"SKILL.md",ROOT/"packages/standalone/SKILL.md"]
    for r in registry:
        ident=r["id"];p=ROOT/r["path"]
        if ident in names or p!=ROOT/"skills"/ident/"SKILL.md":raise ValueError("invalid registry mapping")
        names.add(ident);paths.append(p)
    links=0
    for p in paths:
        s=p.read_text(encoding="utf-8")
        m=re.match(r"\A---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n---\n",s)
        if not m or len(m[1])>64 or len(m[2])>1024:raise ValueError("invalid frontmatter "+str(p.relative_to(ROOT)))
        expected="sirah" if p==ROOT/"SKILL.md" else "sirah-standalone" if p==ROOT/"packages/standalone/SKILL.md" else p.parent.name
        if m[1]!=expected:raise ValueError("wrong skill name")
        for target in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)",s):
            if re.match(r"(https?://|#|mailto:)",target):continue
            dest=(p.parent/target.split("#",1)[0]).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():raise ValueError("broken local link "+str(p.relative_to(ROOT))+" "+target)
            links+=1
    for p in (ROOT/"packages/standalone").glob("*.md"):
        for target in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)",p.read_text(encoding="utf-8")):
            if re.match(r"(https?://|#|mailto:)",target):continue
            dest=(p.parent/target.split("#",1)[0]).resolve()
            if not dest.is_relative_to(p.parent) or not dest.exists():raise ValueError("standalone external dependency")
    return {"skills":len(paths),"registeredModules":len(registry),"localLinks":links,"status":"PASS"}
if __name__=="__main__":print("SKILL_LINT="+json.dumps(run()))
