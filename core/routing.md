# Task routing
Task and execution capability are independent. Before any work identify mode, authorized roots/URLs, protected fields, formats, locale and approval conditions. Source modes: chat, upload, local, repository, web, hybrid. If unsupported return BLOCKED/NOT_RUN and offer text input/output.

| Mode | Work |
|---|---|
| read_only / advisory / analyze | intake-advisory, resume-ingestion, cv-review; no edit |
| create / rebuild | career-profile, cv-creator, fact-verification, language, design, export, QA |
| proofread | language, fact-verification, QA; no content reordering |
| format_only / reference_design | cv-design, reference-template-analysis, QA; no new facts |
| edit_selected / rewrite | cv-editor, evidence, QA; only approved scope |
| update | multi-source-intake, incremental-profile-update, master-cv-management, evidence |
| tailor | job-analysis, evidence-matching, cv-tailoring, fact-verification, ats-audit, QA |
| translate | translation-localization, language, fact-verification, QA |
| ats_audit / career_report / compare | relevant audit, evidence, report; no editing |
| export | document-export, QA; use validated draft |
| cover_letter | career-companions, evidence, language |

Activate only necessary modules. For certificates, local files, repo links or software lists load the corresponding specialist module. Missing capabilities never justify fabrication.
