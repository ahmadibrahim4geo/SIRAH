# Task routing
Task and execution capability are independent. Identify the request, authorized roots/URLs, protected fields, requested formats, locale and approval conditions before work. Use [task contract](task-contract.md) and [registry](skill-registry.json). Load only needed modules by exact folder ID.

| Mode | Skill folder IDs (under skills/) |
|---|---|
| read_only / advisory / analyze | intake-advisory, resume-ingestion, cv-review |
| create / rebuild | career-profile, cv-creator, fact-verification, cv-design, document-export, quality-assurance |
| proofread | language-ar or language-en, fact-verification, quality-assurance |
| format_only / reference_design | cv-design, reference-template-analysis, quality-assurance |
| edit_selected / rewrite | cv-editor, fact-verification, quality-assurance |
| update | multi-source-intake, incremental-profile-update, master-cv-management, evidence-conflict-resolution |
| tailor | job-analysis, evidence-matching, cv-tailoring, fact-verification, ats-audit, quality-assurance |
| translate | translation-localization, language-ar or language-en, fact-verification |
| ats_audit / career_report / compare | ats-audit or cv-review, career-report, fact-verification |
| export | document-export, quality-assurance |
| cover_letter / portfolio / interview | career-companions, fact-verification, appropriate language |

Additional source routing: explicit local folder → local-folder-analysis; certificates → certificate-analysis; authorized GitHub link → github-repository-analysis; software/project documents → portfolio-project-analysis; software names → technical-skills-discovery; disputes → evidence-conflict-resolution.
Language selection depends on actual output language, not the source language alone.
Review-only never edits. Tailoring never mutates the master profile or CV. Missing capabilities never justify fabrication.
