# Initial traceability
GOV-01–18 → core/policy.md, routing.md, quality-gates.md (instructional, not behavior-certified).
ADVISORY-01 → core/interactive-advisory.md, skills/intake-advisory, review-decision schema and reviewDecision (partial, version binding checked).
ROLE-01/02 → core/role-router.md (instructional, eval NOT_RUN).
PROFILE-02/UPDATE-01 → career-core.mjs, profile/master/variant schemas (selection and additive versioning checked; correction/supersession pending).
INTAKE/CRED/LOCAL/PORTFOLIO/SKILL-DISC → corresponding skills and schemas (guidance, native adapters not implemented).
ATS → auditText, ATS guidance (presence only; real parsers NOT_RUN).
All T01–T85 remain individually NOT_RUN until mapped complete scenario execution; focused unit checks listed separately.

## Checkpoint 3 trace evidence
See [CI](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46679599539) for executed fixture tests. PH-04/INTAKE/CRED/LOCAL: adapters/local_sources.py, career_candidates.py, test_sources.py (synthetic bounded ingestion; no actual OCR). PORTFOLIO: github_snapshot.py synthetic snapshot only. PH-03/PROFILE: core-extended tests confirmed correction, repeat course dates and exact overlap. PH-05: heading/bullet candidate extraction, still requires semantic review. PH-08/09: structured_resume.py and test_structured_resume.py confirm visual tokens, optional grid, ATS linear, RTL markup, content order and actual synthetic file creation; native display not verified. PH-11: contact opt-in, restricted rejection and archive safety fixture tests. PH-12: build_packages.py, test_packages.py and standalone rebuild verified. No individual T01–T85 accepted solely on these tests; full scenario acceptance requires additional evidence.

## Checkpoint 4
[52 focused tests](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46683003886) and [native PDF/OCR integration](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46682503738). ADVISORY-01/GOV-13–18: scripts/advisory_session.py, tests/test_advisory_session.py (scope, quote, decision binding). PH-09/CRED-01: scripts/pdf_conversion.py, tests/native_integration.py (actual conversion/extraction/OCR, visual review NOT_RUN). PH-12: scripts/install_skill.py, scripts/package-allowlist.json and tests/test_platform_install.py (file install only). The [85-case matrix](ACCEPTANCE_MATRIX.md) is separate from focused test counts.

## Checkpoint 5
GOV-02/05/13–16, ADVISORY-01: source hash v2, candidate reconstruction, confirmation fact/contract/version binding, strict export (scripts/advisory_session.py, scripts/evidence_export.py, tests/test_evidence_export.py). [57 deterministic cases](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46687065470). PH-03: [schema CI](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46686881844) checked 19 meta-schemas, 8 positive and 3 negative records. T85 pipeline implemented in tests/multisource_integration.py; pending native result, simulated decisions not live dialogue. PORTFOLIO-01: direct adapter BLOCKED in CI, connector read verified separately. No blanket T01–T85 acceptance.
