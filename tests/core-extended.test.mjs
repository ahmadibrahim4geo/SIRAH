import {test} from 'node:test';
import {strict as a} from 'node:assert';
import {planUpdate,correctFact,selectClaims,extractJobCandidates,unionExactDays,auditOrderedText} from '../scripts/career-core.mjs';
const c={claimId:"c1",subjectId:"person",predicate:"course",value:"Course A",originalText:"Completed Course A in 2024",date:"2024",sourceIds:["s1"],locators:["chat:1"],verificationStatus:"user_confirmed",semanticReview:true};
const p={version:"v1",claims:[c]};
test("same course different dates are not duplicate",()=>a.equal(planUpdate(p,[{...c,claimId:"c2",date:"2025"}])[0].action,"ADD"));
test("explicit correction preserves old version and marks affected variants",()=>{
 const n={...c,claimId:"c2",value:"Course B",originalText:"Completed Course B in 2024"};
 const proposal={proposalId:"q",version:"1",inputHash:"h",scope:"fact_correction",profileVersion:"v1",previousId:"c1",replacementId:"c2",replacementText:n.originalText,replacementValue:n.value};
 const decision={proposalId:"q",proposalVersion:"1",inputHash:"h",scope:"fact_correction",state:"accepted",factConfirmed:true};
 const r=correctFact(p,"c1",n,proposal,decision,"v2",[{variantId:"job1",entries:[{claimIds:["c1"]}]}]);
 a.deepEqual(r.affectedVariants,["job1"]);a.equal(p.claims[0].supersededBy,undefined);a.throws(()=>selectClaims(r.profile,["c1"]));a.equal(selectClaims(r.profile,["c2"])[0].text,n.originalText);
 a.throws(()=>correctFact(p,"c1",n,proposal,{...decision,factConfirmed:false},"v2"));
 a.throws(()=>correctFact(p,"c1",{...n,originalText:"invented"},proposal,decision,"v2"));
});
test("JD explicit headings retain source and uncertainty",()=>{const j=extractJobCandidates("Required qualifications:\n- GIS\nPreferred qualifications:\n- Python\nResponsibilities:\n- Drafting","j");a.deepEqual(j.requirements.map(r=>r.priority),["required","preferred","unclear"]);a.equal(j.requirements[0].sourceSpan,"line:2");a.equal(j.status,"PARTIAL");});
test("overlapping exact dates counted once; partial dates rejected",()=>{a.equal(unionExactDays([{start:"2024-01-01",end:"2024-01-05"},{start:"2024-01-04",end:"2024-01-06"}]).days,6);a.throws(()=>unionExactDays([{start:"2024",end:"2024-02-01"}]));});
test("ATS order not invented",()=>{a.equal(auditOrderedText([{text:"A"},{text:"B"}],"B A").status,"FAIL");a.equal(auditOrderedText([{text:"A"},{text:"B"}],"A B").status,"PARTIAL");a.equal(auditOrderedText([],null).status,"NOT_RUN");});
