# Compatibility
A self-contained text instruction snapshot exists in packages/standalone. It was assembled from the canonical policies; host smoke tests and native installation NOT_RUN. ChatGPT, Claude/Claude Code, Codex, Gemini, Cursor, OpenCode and Copilot remain target platforms, not certified integrations. No mandatory paid API. Text-only fallback, no native capability assumptions. Generic package builder authored; Node execution and reproducible checksums pending.

Package builder now emits deterministic source-only standalone and full ZIPs with manifest and SHA-256. [CI run 46678404019](https://github.com/ahmadibrahim4geo/SIRAH/actions/runs/46678404019) verified standalone rebuild, deterministic standalone ZIP and both checksums. These are source bundles, not installed plugins. Native host tests and actual installation remain NOT_RUN.

Project paths reviewed from vendor documentation. See [Platform installation](PLATFORM_INSTALLATION.md). A standard agent-skill ZIP has a top-level sirah directory. Installation file tests are distinct from native host discovery/behavior, NOT_RUN. No marketplace release.
