# Installation (development skill directory)
Reviewed 2026-12-01: [Agent Skills specification](https://agentskills.io/specification). A named directory contains matching SKILL.md metadata.

| Host | Project path | Documentation |
|---|---|---|
| codex | .agents/skills/sirah | [Vendor documentation](https://developers.openai.com/api/reference/cli) |
| claude-code | .claude/skills/sirah | [Vendor documentation](https://code.claude.com/docs/en/skills) |
| gemini-cli | .gemini/skills/sirah | [Vendor documentation](https://geminicli.com/docs/cli/tutorials/skills-getting-started/) |
| cursor | .cursor/skills/sirah | [Vendor documentation](https://cursor.com/docs/agent-sdk/reference/skills) |
| opencode | .opencode/skills/sirah | [Vendor documentation](https://opencode.ai/docs/skills) |
| github-copilot | .github/skills/sirah | [Vendor documentation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) |

From the repository root, explicitly authorize a project-level installation:

    python -m scripts.install_skill codex "D:\Examples\MyProject" --authorize

Choose the desired target and an existing project. The installer copies the reviewed source allowlist, refuses links and existing destinations, and writes a manifest. It does not install third-party tools or publish a plugin. If a partial copy fails, inspect the incomplete destination. No automatic destructive uninstall; review the exact installed sirah directory and use host removal procedures or manually remove it after ensuring it has no user data. Test discovery and invocation in the actual host before claiming compatibility. For chatbots use packages/standalone/SIRAH.md. Native ChatGPT marketplace package is not supplied; no host smoke tests yet.
