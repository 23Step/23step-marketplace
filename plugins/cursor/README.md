# 23step Recorder — Cursor Plugin

Full **`23step-recorder`** bundle for **Cursor** Private/Team Marketplaces:

- **Lifecycle hooks** (`hooks/hooks.json` → `${CURSOR_PLUGIN_ROOT}/scripts/cursor_step23_otel.py`, which loads sibling `scripts/step23_otel.py`) across all 18 Cursor agent lifecycle events (`sessionStart` through `preCompact`).
- **Mid-turn feedback & optional CDP capture** (auto-uses the local `23step` daemon when installed).
- **Streamable HTTP MCP server** (`mcp.json` → `https://mcp.23step.com/mcp`, OAuth 2.1).
- **Cursor rule** (`rules/23step.mdc`), **OAuth 2.1 login CLI** (`scripts/step23_login.py`), and shared skills.

## Install

1. Add `23Step/23step-marketplace` (or your organization's fork/mirror) as a **Private Team Marketplace** in Cursor Admin Dashboard, or add it as a custom marketplace in Cursor Settings.
2. Install **`23step-recorder`** (admins can mark it **Default Off**, **Default On**, or **Required**).
3. Ensure plugin/third-party hooks are enabled in Cursor settings.

See [`../../examples/cursor/team-marketplace.md`](../../examples/cursor/team-marketplace.md) for enterprise rollout details and Cursor CLI caveats.
