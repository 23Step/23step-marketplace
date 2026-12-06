# 23step Recorder — Claude Code & GitHub Copilot CLI Plugin

Full **`23step-recorder`** bundle for **Claude Code** (and compatible with **GitHub Copilot CLI**):

- **Lifecycle hooks** (`hooks/hooks.json` → `${CLAUDE_PLUGIN_ROOT}/scripts/step23_otel.py --claude`) covering `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, and `Stop`.
- **Mid-turn live feedback** fetched automatically via `X-Step23-Feedback-Seq` / `GET /runs/{id}/feedback` (or the local `23step` daemon socket).
- **Optional headless CDP screenshot capture** whenever the `23step` CLI is installed locally.
- **Streamable HTTP MCP server** (`.mcp.json` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`).
- **Agent skills** (`setup-23step-recorder`, `inspect-run`, `resolve-plugin-tasks`, `query-lore-wiki`).

## Install

```bash
# Claude Code
claude plugin marketplace add 23Step/23step-marketplace
claude plugin install 23step-recorder@23step-marketplace --scope user

# Single-session local test (no marketplace registration)
claude --plugin-dir ./plugins/claude

# GitHub Copilot CLI
copilot plugin marketplace add 23Step/23step-marketplace
copilot plugin install 23step-recorder@23step-marketplace
```

## Authenticate

```bash
# If 23step CLI is installed:
23step login

# Or run the bundled zero-dependency Python helper:
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/step23_login.py"
```

For organization-wide Managed Settings, MDM (`.mobileconfig` / Windows Registry), and offline `CLAUDE_CODE_PLUGIN_SEED_DIR` rollouts, see [`../../examples/claude/`](../../examples/claude/).
