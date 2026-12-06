# 23step Recorder — Antigravity Plugin

Full **`23step-recorder`** plugin for **Antigravity**:

- **Lifecycle hooks** (`hooks.json` → `./scripts/step23_otel.py`) covering `SessionStart`, `PreInvocation`, `PostInvocation`, `PreToolUse`, `PostToolUse`, and `Stop`.
- **Mid-turn feedback & optional CDP capture** (auto-uses the local `23step` daemon when installed).
- **Streamable HTTP MCP server** (`mcp_config.json` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Rules** (`rules/AGENTS.md`), **browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`), and shared skills.

## Install

Clone this repository (or deploy `plugins/antigravity/` via MDM to `~/.gemini/config/plugins/23step-recorder/`):

```bash
git clone --depth 1 https://github.com/23Step/23step-marketplace.git
mkdir -p ~/.gemini/config/plugins
cp -R 23step-marketplace/plugins/antigravity ~/.gemini/config/plugins/23step-recorder
```

## Authenticate

```bash
23step login
# Or without the CLI installed:
python3 ~/.gemini/config/plugins/23step-recorder/scripts/step23_login.py
```
