# Final validation guide
`python -m scripts.lint_skill` checks frontmatter, registry and local links including standalone. `python -m tests.acceptance_scenarios` executes a mapped subset of deterministic fixture tests and emits per-case evidence, source-definition hashes, runtime and commit. These are not full installed-host behavior evaluations. The [behavior pack](../evals/README.md) covers all 85 criteria for actual host execution. The complete plan matrix remains authoritative. No blanket acceptance for semantic, visual or platform-dependent scenarios.

Input additions: exact-byte duplicate inventory (no deletion), bounded explicit repository lists with per-item coverage and no access bypass, literal Markdown escaping. Direct live network path remains subject to real host capability.
