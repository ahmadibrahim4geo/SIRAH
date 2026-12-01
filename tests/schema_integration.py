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
    print("SCHEMA_RESULTS="+json.dumps({"metaSchemas":len(schemas),"validRecords":len(checks)+1,"negativeCases":3,"status":"PASS"}))
if __name__=="__main__":run()
