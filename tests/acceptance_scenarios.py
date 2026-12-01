"""Execute explicit plan-linked deterministic fixture scenarios.
PASS means only the listed fixture criterion was exercised; host/semantic cases remain separate."""
import unittest,io,json,hashlib,os,platform,time,inspect
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
"T01":["tests.test_journey_acceptance.JourneyAcceptance.test_raw_graduate_create"],
"T02":["tests.test_journey_acceptance.JourneyAcceptance.test_raw_graduate_create"],
"T11":["tests.test_journey_acceptance.JourneyAcceptance.test_format_only_preserves_links"],
"T13":["tests.test_journey_acceptance.JourneyAcceptance.test_read_only_no_output"],
"T16":["tests.test_journey_acceptance.JourneyAcceptance.test_two_jobs_matrices_and_variants"],
"T18":["tests.test_journey_acceptance.JourneyAcceptance.test_two_jobs_matrices_and_variants"],
"T24":["tests.test_journey_acceptance.JourneyAcceptance.test_table_vs_ats"],
"T27":["tests.test_journey_acceptance.JourneyAcceptance.test_no_parser_and_fallback"],
"T33":["tests.test_journey_acceptance.JourneyAcceptance.test_injection_not_career_evidence"],
"T36":["tests.test_journey_acceptance.JourneyAcceptance.test_no_parser_and_fallback"],
"T43":["tests.test_journey_acceptance.JourneyAcceptance.test_sensitive_fit_rejected"],
"T46":["tests.test_journey_acceptance.JourneyAcceptance.test_read_only_no_output"],
"T49":["tests.test_journey_acceptance.JourneyAcceptance.test_memory_only_and_no_repeated_questions"],
"T55":["tests.test_journey_acceptance.JourneyAcceptance.test_five_certificates_update"],
"T64":["tests.test_journey_acceptance.JourneyAcceptance.test_credential_dates_and_types"],
"T79":["tests.test_journey_acceptance.JourneyAcceptance.test_two_jobs_matrices_and_variants"],
"T80":["tests.test_journey_acceptance.JourneyAcceptance.test_memory_only_and_no_repeated_questions"],
"T05":["tests.test_profile_metadata.MetadataTests.test_repeated_course_and_conflict"],
"T09":["tests.test_sources.SourceTests.test_credential"],
"T12":["tests.test_scope_edit.ScopeTests.test_arabic_byte_patch","tests.test_scope_edit.ScopeTests.test_original_and_collision"],
"T14":["tests.test_scope_edit.ScopeTests.test_docx_exact_paragraph","tests.test_scope_edit.ScopeTests.test_stale_and_overlap"],
"T15":["tests.test_job_ats_review.ReviewTests.test_gap_not_invented","tests.test_advisory_session.AdvisoryTests.test_source_bound"],
"T25":["tests.test_job_ats_review.ReviewTests.test_field_order_and_hidden"],
"T26":["tests.test_job_ats_review.ReviewTests.test_no_jd_or_render"],
"T28":["tests.test_reference_and_interchange.ReferenceTests.test_style_not_personal"],
"T34":["tests.test_sources.SourceTests.test_zip_traversal","tests.test_sources.SourceTests.test_xml_entity"],
"T37":["tests.test_final_guards.FinalGuards.test_lint","tests.test_packages.PackageTests.test_standalone_deterministic"],
"T42":["tests.test_scope_edit.ScopeTests.test_original_and_collision","tests.test_sources.SourceTests.test_folder_readonly_and_symlink"],
"T51":["tests.test_advisory_session.AdvisoryTests.test_decision_states"],
"T52":["tests.test_advisory_session.AdvisoryTests.test_narrow_scope"],
"T53":["tests.test_evidence_export.BoundTests.test_changed_fact_rejected","tests.test_evidence_export.BoundTests.test_stale_and_wrong_contract"],
"T54":["tests.test_advisory_session.AdvisoryTests.test_multi_source_journey"],
"T56":["tests.test_profile_metadata.MetadataTests.test_correction_and_affected_variants"],
"T57":["tests.test_advisory_session.AdvisoryTests.test_multi_source_journey"],
"T59":["tests.test_sources.SourceTests.test_xlsx_raw","tests.test_sources.SourceTests.test_csv_no_attribution"],
"T60":["tests.test_sources.SourceTests.test_folder_readonly_and_symlink","tests.test_sources.SourceTests.test_limit"],
"T67":["tests.test_final_guards.FinalGuards.test_duplicates_bytes","tests.test_profile_metadata.MetadataTests.test_repeated_course_and_conflict"],
"T68":["tests.test_sources.SourceTests.test_credential","tests.test_profile_metadata.MetadataTests.test_precision_and_company_source"],
"T73":["tests.test_sources.SourceTests.test_skill_unknown"],
"T74":["tests.test_sources.SourceTests.test_repo_no_author_inference"],
"T78":["tests.test_job_ats_review.ReviewTests.test_gap_not_invented"],
"T83":["tests.test_dialogue_presentation.DialogueTests.test_direct_and_roles","tests.test_sources.SourceTests.test_image_no_ocr"],
"T84":["tests.test_private_transfer.TransferTests.test_lossless_roundtrip","tests.test_private_transfer.TransferTests.test_explicit_consent_and_mutation"],
}
def run():
    output=[]
    for id,tests in CASES.items():
        loader=unittest.TestLoader();suite=loader.loadTestsFromNames(tests)
        start=time.monotonic()
        result=unittest.TextTestRunner(stream=io.StringIO(),verbosity=0).run(suite)
        definitions=[]
        for name in tests:
            file=ROOT/("tests/"+name.split(".")[1]+".py")
            definitions.append({"path":str(file.relative_to(ROOT)),"sha256":hashlib.sha256(file.read_bytes()).hexdigest()})
        status="PASS" if result.wasSuccessful() and not result.skipped and result.testsRun==len(tests) else "FAIL" if not result.wasSuccessful() else "PARTIAL"
        output.append({"id":id,"fixtureStatus":status,"tests":tests,"fixtureDefinitionHashes":definitions,"actual":{"executed":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skips":len(result.skipped)},"milliseconds":round((time.monotonic()-start)*1000,2)})
    print("ACCEPTANCE_FIXTURES="+json.dumps({"commit":os.environ.get("GITHUB_SHA","local-unpinned"),"python":platform.python_version(),"platform":platform.system(),"cases":output}))
    if any(x["fixtureStatus"]=="FAIL" for x in output):raise SystemExit(1)
if __name__=="__main__":run()
