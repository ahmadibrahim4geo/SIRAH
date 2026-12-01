---
name: cv-editor
description: Edit an existing CV in the requested scope. Use only for an authorized SIRAH task.
---
# Edit an existing CV in the requested scope
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Preserve original and compare before/after; spelling-only and format-only cannot change professional facts. Show material proposed changes and ask when needed; no fake tracked changes.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.

For exact narrow local edits read ../../docs/SCOPE_EDIT.md and use ../../scripts/scope_edit.py. Do not reconstruct the CV if a patch is unsupported. Verify the actual meaning of all edits; an approval flag alone is not semantic proof.
