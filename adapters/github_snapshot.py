"""Bounded, opt-in public GitHub metadata intake; no repository code execution.
Network calls only to api.github.com. Optional explicitly supplied read-only token; no private account scanning.
"""
import base64, json, re, urllib.request, urllib.error, urllib.parse
MAX_RESPONSE = 2 * 1024 * 1024
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
def repo_slug(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.netloc!="github.com" or u.query or u.fragment:
        raise ValueError("only explicit https://github.com/owner/repo URLs")
    path=u.path.strip("/")
    if path.endswith(".git"): path=path[:-4]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}",path) or path.split("/")[1] in (".",".."):
        raise ValueError("repository slug required")
    return path
def _get(path,read_token=None):
    if not path.startswith("/repos/") or any(x in path for x in ("\r","\n","\\","..")):raise ValueError("unsafe API path")
    headers={"Accept":"application/vnd.github+json","User-Agent":"SIRAH-readonly","X-GitHub-Api-Version":"2022-11-28"}
    if read_token is not None:
        if not isinstance(read_token,str) or not re.fullmatch(r"[A-Za-z0-9_\-]{8,512}",read_token):raise ValueError("invalid read token")
        headers["Authorization"]="Bearer "+read_token
    req=urllib.request.Request("https://api.github.com"+path,headers=headers)
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=15) as f:
        raw=f.read(MAX_RESPONSE+1)
        if len(raw)>MAX_RESPONSE: raise ValueError("response too large")
        return json.loads(raw)
def summarize_snapshot(meta, commit, languages=None, releases=None, readme=None, tree=None):
    sha=commit.get("sha")
    if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{40}",sha): raise ValueError("commit SHA required")
    return {"revision":sha,"repo":meta.get("full_name"),"fork":meta.get("fork"),
        "archived":meta.get("archived"),"defaultBranch":meta.get("default_branch"),
        "technologiesObserved":sorted((languages or {}).keys()),
        "technologiesConfirmed":[],"attributionStatus":"needs_user_confirmation",
        "readmeDeclared":readme,"releaseEvidence":[{"tag":r.get("tag_name"),"publishedAt":r.get("published_at"),"prerelease":r.get("prerelease")} for r in (releases or []) if not r.get("draft")],
        "filePathsObserved":[v["path"] for v in (tree or {}).get("tree",[]) if v.get("type")=="blob"][:1000],
        "testExecution":"NOT_RUN","verificationStatus":"extracted_pending",
        "limitations":["repository statistics and releases are not pinned to the commit; README/tree requested at revision", "observations do not establish personal authorship, proficiency, actual feature execution or release quality"]}
def inspect_public(url,*,authorized=False,read_token=None):
    if not authorized: raise PermissionError("explicit GitHub access authorization required")
    slug=repo_slug(url)
    prefix="/repos/"+slug
    meta=_get(prefix,read_token)
    if meta.get("private") is not False: raise ValueError("public repositories only")
    branch=meta["default_branch"]
    commit=_get(prefix+"/commits/"+urllib.parse.quote(branch,safe=""),read_token)
    sha=commit["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}",sha): raise ValueError("invalid revision")
    coverage={"metadata":"PASS","commit":"PASS"}
    def optional(key,path):
        try:
            result=_get(path,read_token)
            coverage[key]="PARTIAL" if key=="releases_first_page" or key=="tree" and result.get("truncated") else "PASS"
            return result
        except (OSError,ValueError,KeyError):
            coverage[key]="BLOCKED"
            return None
    languages=optional("languages",prefix+"/languages")
    releases=optional("releases_first_page",prefix+"/releases?per_page=30")
    rm=optional("readme",prefix+"/readme?ref="+sha)
    readme=None
    if rm and rm.get("encoding")=="base64":
        try:
            decoded=base64.b64decode(rm["content"]).decode("utf-8")
            readme=decoded[:50000]
            if len(decoded)>50000:coverage["readme"]="PARTIAL"
        except (ValueError,KeyError,UnicodeError): coverage["readme"]="BLOCKED"
    else:
        coverage["readme"]="BLOCKED"
    tree_sha=commit.get("commit",{}).get("tree",{}).get("sha")
    tree=None
    if isinstance(tree_sha,str) and re.fullmatch(r"[0-9a-f]{40}",tree_sha):
        tree=optional("tree",prefix+"/git/trees/"+tree_sha+"?recursive=1")
        if tree and len(tree.get("tree",[]))>1000:coverage["tree"]="PARTIAL"
    else:
        coverage["tree"]="BLOCKED"
    result=summarize_snapshot(meta,commit,languages,releases,readme,tree)
    result["coverage"]=coverage
    result["status"]="PARTIAL"
    result["limitations"].append("one public repository, first release page only; source code contents and contributor history not read")
    return result


def inspect_many(urls,*,authorized=False,read_token=None):
    """Explicit bounded list, per-repository coverage, no automatic account crawl."""
    if not authorized:raise PermissionError("explicit repository list authorization required")
    if not isinstance(urls,list) or not 1<=len(urls)<=20:raise ValueError("1–20 explicit repository URLs required")
    out=[];seen=set()
    for url in urls:
        try:slug=repo_slug(url)
        except (TypeError,ValueError):
            out.append({"status":"BLOCKED","reason":"unsupported URL"});continue
        if slug.casefold() in seen:
            out.append({"repository":slug,"status":"SKIP","reason":"duplicate explicit URL"});continue
        seen.add(slug.casefold())
        try:
            out.append({"repository":slug,"snapshot":inspect_public(url,authorized=True,read_token=read_token),"status":"PARTIAL"})
        except (OSError,ValueError,KeyError) as e:
            out.append({"repository":slug,"status":"BLOCKED","reason":type(e).__name__,"httpStatus":getattr(e,"code",None)})
    return {"status":"PARTIAL","records":out,"limitations":["each repository has bounded independent coverage; no account crawling, no access bypass, first release page only"]}
