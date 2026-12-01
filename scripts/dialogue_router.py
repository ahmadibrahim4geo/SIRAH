"""Capability-aware planning and open-issue dialogue.
Role labels are AI lenses. Questions use reviewed issue fields, never infer facts."""
from scripts.advisory_session import require_operation,digest
NARROW={"read_only","analyze","proofread","format_only","edit_selected","ats_audit","translate"}
ROLES={
"read_only":["profile-analyst","integrity-reviewer"],
"analyze":["profile-analyst","integrity-reviewer"],
"advisory":["career-advisor","profile-analyst","integrity-reviewer"],
"proofread":["language-editor","integrity-reviewer"],
"format_only":["resume-designer","document-engineer","quality-reviewer"],
"edit_selected":["resume-writer","integrity-reviewer","quality-reviewer"],
"create":["career-advisor","profile-curator","resume-writer","integrity-reviewer","quality-reviewer"],
"update":["career-advisor","profile-curator","integrity-reviewer","version-manager"],
"tailor":["jd-analyst","hr-lens","recruiter-lens","hiring-manager-lens","domain-expert-lens","resume-writer","ats-reviewer","integrity-reviewer","quality-reviewer"],
"translate":["translator","language-editor","integrity-reviewer"],
"ats_audit":["ats-reviewer","integrity-reviewer"],
}
EXTRA={"certificate":"credential-analyst","repository":"portfolio-analyst","portfolio":"portfolio-analyst","folder":"source-discovery","research":"academic-cv-lens","spreadsheet":"source-discovery","software":"technical-skills-analyst"}
def route(contract,source_kinds,capabilities,*,complete_cv=False,accessible_jd=False,technical=False):
    require_operation(contract,"read")
    mode=contract["mode"]
    roles=list(ROLES[mode])
    if mode in {"create","update","advisory","tailor"}:
        roles+=list(dict.fromkeys(EXTRA[k] for k in source_kinds if k in EXTRA))
    requested=[x for x in ("local_files","ocr","repository","export") if capabilities.get(x) is True]
    return {"mode":mode,"roles":[{"roleId":r,"kind":"AI_ANALYTICAL_LENS"} for r in dict.fromkeys(roles)],
        "directTailor":mode=="tailor" and complete_cv is True and accessible_jd is True,
        "longInterviewAllowed":mode in {"create","update","advisory"} or mode=="tailor" and not (complete_cv and accessible_jd),
        "availableCapabilities":requested,
        "fallbacks":{k:"BLOCKED; request authorized upload or text" for k in ("local_files","ocr","repository") if capabilities.get(k) is not True},
        "exportFallback":None if capabilities.get("export") is True else "NOT_RUN; provide requested text only",
        "persistenceConsent":contract.get("persistenceConsent") is True,
        "technicalLens":mode=="tailor" and technical is True}
def questions(contract,issues,answered_keys=(),*,complete_cv=False,accessible_jd=False):
    # Issues are prepared from actual source coverage by the agent. Known facts
    # and answered questions are omitted; direct narrow tasks do not interview.
    require_operation(contract,"read")
    if contract["mode"] in NARROW:return []
    seen=set(answered_keys);pending=[]
    for i in issues:
        if i.get("key") in seen or i.get("state") not in {"unknown","conflicting"} or i.get("material") is not True:continue
        if contract["mode"]=="tailor" and complete_cv and accessible_jd and i.get("jobRelevant") is not True:continue
        if not all(isinstance(i.get(k),str) and i[k].strip() for k in ("key","question","reason","topic")):raise ValueError("incomplete review issue")
        if i.get("leading") is True:raise ValueError("leading question rejected")
        seen.add(i["key"]);pending.append(i)
    pending.sort(key=lambda x:(0 if x.get("critical") is True else 1,x["key"]))
    if not pending:return []
    first=pending[0]["topic"]
    return [{"key":i["key"],"question":i["question"],"reason":i["reason"]} for i in pending if i["topic"]==first][:3]
def affected_proposals(proposals,changed_source_ids):
    changed=set(changed_source_ids)
    return [p["proposalId"] for p in proposals if changed.intersection(p.get("sourceIds",[]))]
