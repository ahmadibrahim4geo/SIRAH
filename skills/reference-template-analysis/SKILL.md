---
name: reference-template-analysis
description: Extract visual design only from a reference CV. Use only for an authorized SIRAH task.
---
# Extract visual design only from a reference CV
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Inspect actual layout/style, separate content and metadata; no personal data in reusable assets. Record colors, hierarchy, spacing, lines, optional table and direction. No copying personal CV.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.

For local DOCX design-token analysis use ../../scripts/reference_style.py and ../../docs/REFERENCE_AND_INTERCHANGE.md. Treat font labels as source tokens and inspect the rendered reference before reuse.
