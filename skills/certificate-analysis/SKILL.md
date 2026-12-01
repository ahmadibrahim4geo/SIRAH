---
name: certificate-analysis
description: Extract and classify certificates and credentials. Use only for an authorized SIRAH task.
---
# Extract and classify certificates and credentials
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Preserve exact title, issuer, holder, type, issue/completion/validity dates, precision and duration. Distinguish course, attendance, degree, license and certification. OCR uncertain text stays pending; no independent authenticity claim. Text self-report accepted.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.
