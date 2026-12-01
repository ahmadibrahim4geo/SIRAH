---
name: quality-assurance
description: Validate actual outputs before acceptance. Use only for an authorized SIRAH task.
---
# Validate actual outputs before acceptance
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Check scope, evidence, source preservation, semantics, language, ATS risk, actual rendering, privacy and output existence. PASS only for executed checks.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.
