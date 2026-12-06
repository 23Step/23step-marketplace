# 23step Recorder — Gemini CLI Extension

Full **`23step-recorder`** extension for **Gemini CLI**:

- **Lifecycle hooks** (`hooks/hooks.json` → `${extensionPath}/scripts/step23_otel.py`) covering `SessionStart`, `SessionEnd`, `BeforeAgent`, `AfterAgent`, `BeforeModel`, `AfterModel`, `BeforeTool`, `AfterTool`, and `Notification`.
- **Mid-turn feedback & optional CDP capture** (auto-uses the local `23step` daemon when installed).
- **Streamable HTTP MCP server** (`gemini-extension.json` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Context file** (`GEMINI.md`), **browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`), and shared skills.

## Install

Install directly from the repository root (which mirrors this bundle):

```bash
gemini extensions install https://github.com/23Step/23step-marketplace
```

## Authenticate

```bash
23step login
# Or without the CLI installed:
python3 ~/.gemini/extensions/23step-recorder/scripts/step23_login.py
```
