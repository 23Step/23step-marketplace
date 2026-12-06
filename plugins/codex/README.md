# 23step Recorder — OpenAI Codex Plugin

Full **`23step-recorder`** bundle for **OpenAI Codex** local, repository, and private enterprise marketplaces:

- **Lifecycle hooks** (`hooks/hooks.json` → `${CODEX_PLUGIN_ROOT}/scripts/step23_otel.py --codex`) covering `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, and `Stop`.
- **Mid-turn feedback & optional CDP capture** (auto-uses the local `23step` daemon when installed).
- **Streamable HTTP MCP server** (`.mcp.json` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`) and shared skills.

> **Note:** OpenAI's public ChatGPT/Codex directory does not accept plugins with lifecycle hooks. For the public zero-hook pure-MCP bundle, see [`23Step/23step-plugins`](https://github.com/23Step/23step-plugins).

## Install

```bash
codex plugin marketplace add 23Step/23step-marketplace
codex plugin add 23step-recorder@23step-marketplace
```

For ChatGPT Business/Enterprise workspace import and `/etc/codex/hooks.json` MDM fallback, see [`../../examples/codex/`](../../examples/codex/).
