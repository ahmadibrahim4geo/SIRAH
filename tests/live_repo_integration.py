"""Opt-in test of the public adapter against SIRAH's public repository.
No personal profile input, account inventory, or code execution; optional CI-scoped read token."""
import json,urllib.error,os
from adapters.github_snapshot import inspect_public
def run():
    try:
        r=inspect_public("https://github.com/ahmadibrahim4geo/SIRAH",authorized=True,read_token=os.environ.get("SIRAH_CI_READ_TOKEN") or None)
    except (OSError,ValueError,KeyError) as e:
        print("LIVE_REPO_RESULT="+json.dumps({"status":"BLOCKED","reason":type(e).__name__,"httpStatus":getattr(e,"code",None)}))
        return
    assert r["repo"].casefold()=="ahmadibrahim4geo/sirah"
    assert r["technologiesConfirmed"]==[] and r["testExecution"]=="NOT_RUN"
    assert r["attributionStatus"]=="needs_user_confirmation"
    coverage=r["coverage"]
    full=all(coverage.get(x)=="PASS" for x in ("metadata","commit","readme","tree"))
    if full:
        assert "SIRAH" in r["readmeDeclared"] and "SKILL.md" in r["filePathsObserved"]
    print("LIVE_REPO_RESULT="+json.dumps({"status":"PASS" if full else "PARTIAL","revision":r["revision"],"coverage":coverage,"fileCount":len(r["filePathsObserved"]),"attribution":r["attributionStatus"],"testExecution":r["testExecution"]}))
if __name__=="__main__":run()
