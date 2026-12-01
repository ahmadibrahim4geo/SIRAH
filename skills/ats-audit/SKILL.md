---
name: ats-audit
description: Check internal parseability, job match and readability. Use only for an authorized SIRAH task.
---
# Check internal parseability, job match and readability
Read ../../core/policy.md and ../../core/quality-gates.md. Respect TaskContract and host capabilities.

## Procedure
Report separate axes; no match without JD, no parse PASS without actual parser. Prefer one-column text and headings, no hidden keywords, preserve contact and reading order, compare extracted final file.

## Output and stop conditions
Return actual source coverage, relevant claim IDs/locators, proposed or approved outputs, unresolved issues and PASS/PARTIAL/BLOCKED/NOT_RUN as applicable. No changes outside scope, no private data publication. If a required tool or confirmation is unavailable, stop that operation and give a truthful alternative.

For executable reviewed job matching and actual file diagnostics, read ../../docs/JOB_AND_ATS_REVIEW.md. Keep private fit reports separate from application documents; require real semantic review.
