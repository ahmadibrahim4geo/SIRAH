---
name: resume-ingestion
description: Read and understand existing CV. Use only for an authorized SIRAH task.
---
# Read and understand existing CV
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Inspect actual file and sections, text/tables/links/order/RTL, record coverage and source hash. No rewriting in read-only mode. Scanned PDF requires actual OCR, not guesses.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.
