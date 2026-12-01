---
name: local-folder-analysis
description: Inspect an explicitly authorized local folder. Use only for an authorized SIRAH task.
---
# Inspect an explicitly authorized local folder
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Check real filesystem access. List only supported regular files under the canonical root, reject links/reparse points and path escapes, bound size/count, preserve source bytes. Report skipped entries and never scan wider or open macros.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.
