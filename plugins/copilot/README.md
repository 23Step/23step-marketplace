# 23step Recorder — GitHub Copilot CLI Plugin

Full **`23step-recorder`** bundle for **GitHub Copilot CLI** (Agent Plugins 1.0 layout, discovered via `.github/plugin/marketplace.json`):

- **Lifecycle hooks** (`com.github.copilot/hooks/hooks.json`, `version: 1` → `${PLUGIN_ROOT}/scripts/step23_otel.py --copilot --event <event>`) covering `sessionStart`, `sessionEnd`, `userPromptSubmitted`, `preToolUse`, `postToolUse`, `agentStop`, `subagentStart`, `subagentStop`, and `errorOccurred` with both `bash` and `powershell` commands.
- **Structured payload normalization** — parses JSON-string `toolArgs`, unwraps `{resultType, textResultForLlm}` `toolResult` objects (marking failed/denied tool runs as errors), and records `errorOccurred` events cleanly.
- **Mid-turn feedback & optional CDP capture** — injects reviewer feedback via `additionalContext` on `userPromptSubmitted` and `postToolUse` (keeping `preToolUse` safe and non-blocking), and auto-uses the local `23step` daemon for headless browser CDP screenshots when installed.
- **Streamable HTTP MCP server** (`mcp.json`, `type: "streamable-http"` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`) and shared agent skills.

> For the zero-hook, pure-MCP inspection bundle, see [`23Step/23step-plugins`](https://github.com/23Step/23step-plugins).

## Install

```bash
copilot plugin marketplace add 23Step/23step-marketplace
copilot plugin install 23step-recorder@23step-marketplace
```

Or from a local clone (offline / MDM review):

```bash
git clone --depth 1 https://github.com/23Step/23step-marketplace.git
copilot plugin marketplace add ./23step-marketplace
copilot plugin install 23step-recorder@23step-marketplace
```

For repository/global `.github/hooks/23step.json` templates, `~/.copilot/mcp-config.json`, and internal org mirroring, see [`../../examples/copilot/`](../../examples/copilot/).
