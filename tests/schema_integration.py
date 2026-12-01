"""Actual optional validator integration; synthetic records only."""
import json,copy
from scripts.schema_validation import ROOT,validate_record
from scripts.advisory_session import contract,source_record,candidate,propose,decide,update_profile,master_cv,tailored_cv
def run():
    from jsonschema import Draft202012Validator
    schemas=list(ROOT.glob("*.schema.json"));assert len(schemas)==19
    for p in schemas:Draft202012Validator.check_schema(json.loads(p.read_text()))
    p=json.loads((ROOT.parent/"examples/synthetic-profile.json").read_text())
    assert validate_record("career-profile",p)["status"]=="PASS"
    bad=copy.deepcopy(p);bad["claims"][0]["sourceIds"]=[]
    assert validate_record("career-profile",bad)["status"]=="FAIL"
    bad=copy.deepcopy(p);bad["claims"]*=2
    assert validate_record("career-profile",bad)["status"]=="FAIL"
    bad=copy.deepcopy(p);bad["claims"][0]["semanticReview"]=False
    assert validate_record("career-profile",bad)["status"]=="FAIL"
    c=contract("create","t",["chat"],execution="EXECUTE_LOCAL")
    source=source_record("chat","chat","fixture",[{"locator":"turn:1","text":"Used QGIS for mapping"}],authorized=True)
    f=candidate(c,[source],claim_id="c1",subject_id="synthetic",predicate="skill",value="QGIS",original_text="Used QGIS for mapping",refs=[{"sourceId":"chat","locator":"turn:1","quote":"Used QGIS for mapping"}])
    q=propose(c,"v1",f,"q")
    d={"schemaVersion":"1.0","decisionId":"d","proposalId":"q","proposalVersion":"1","inputHash":q["inputHash"],"scope":"confirm_fact","state":"accepted","factConfirmed":True,"semanticReviewed":True}
    fact=decide(c,"v1",f,q,d,[source])
    profile=update_profile(c,{"schemaVersion":"1.0","profileId":"synthetic","version":"v1","locale":"en","claims":[]},[fact],"v2")
    master=master_cv(c,profile,["c1"],"m1")
    variant=tailored_cv(contract("tailor","t2",["chat"]),profile,master,"j1",["c1"],"variant")
    checks={"task-contract":c,"source-record":source,"claim-record":fact,"review-decision":d,"career-profile":profile,"master-cv":master,"resume-variant":variant}
    for kind,r in checks.items():
        result=validate_record(kind,r);assert result["status"]=="PASS",(kind,result)
    base={"schemaVersion":"1.0"}
    more={
        "advisory-session":{**base,"sessionId":"s","taskId":"t","inputVersions":{"profile":"v1"},"questions":[{"key":"role","question":"What was your role?"}],"decisions":[d],"persistenceConsent":False},
        "audit-report":{**base,"runId":"run","checks":[{"id":"scope","status":"PASS"}],"limitations":["synthetic only"]},
        "certificate":{**base,"titleOriginal":"Course A","issuer":"Synthetic Issuer","holderMatch":"unknown","credentialType":"completion","claimIds":[],"sourceIds":["chat"],"authenticityStatus":"not_verified"},
        "job-description":{**base,"jobId":"j","originalText":"QGIS required","requirements":[{"id":"r","text":"QGIS required","priority":"required","sourceSpan":"1","reviewStatus":"reviewed"}]},
        "match-record":{**base,"requirementId":"r","claimIds":[],"matchStatus":"unknown","explanation":"No reviewed evidence"},
        "profile-update":{**base,"updateId":"u","fromVersion":"v1","candidateClaims":[f],"decisions":[d],"approvedChanges":[{"claimId":"c1","action":"ADD"}]},
        "project":{**base,"projectId":"p","title":"Prototype","status":"prototype","roleClaimIds":[],"technologiesObserved":["Python"],"technologiesConfirmed":[],"attributionStatus":"needs_user_confirmation"},
        "review-issue":{**base,"issueId":"i","original":"Example","proposed":"Example","reason":"No change","claimIds":[]},
        "role-activation":{**base,"roleId":"hr-lens","taskId":"t","activationReason":"review","permittedSources":["chat"],"status":"PASS"},
        "source-inventory":{**base,"sourceId":"chat","type":"chat","locator":"turn:1","readStatus":"READ","coverage":"synthetic"},
        "technical-skill":{**base,"skillId":"skill","originalName":"QGIS","useContext":None,"claimIds":[]},
        "template-spec":{**base,"templateId":"classic","version":"1","style":{"headingColor":"1F4E79"},"direction":"auto"},
    }
    all_records={**checks,**more}
    assert len(all_records)==19
    for kind,r in all_records.items():
        assert validate_record(kind,r)["status"]=="PASS",kind
        broken=copy.deepcopy(r);broken.pop("schemaVersion")
        assert validate_record(kind,broken)["status"]=="FAIL",kind
    print("SCHEMA_RESULTS="+json.dumps({"metaSchemas":len(schemas),"validRecords":len(all_records)+1,"negativeCases":len(all_records)+3,"status":"PASS"}))
if __name__=="__main__":run()
