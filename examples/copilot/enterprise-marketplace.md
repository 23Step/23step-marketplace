# GitHub Copilot CLI — Marketplace & Direct Hook Rollout

GitHub Copilot CLI natively reads `.github/plugin/marketplace.json` and loads the Agent Plugins 1.0 bundle under [`plugins/copilot/`](../../plugins/copilot/) (`plugin.json`, `mcp.json`, `skills/`, and `com.github.copilot/hooks/hooks.json`).

## 1. Marketplace install (recommended)

```bash
copilot plugin marketplace add 23Step/23step-marketplace
copilot plugin install 23step-recorder@23step-marketplace
```

To use an internal org mirror instead of public GitHub, mirror `23Step/23step-marketplace` and substitute `<your-org>/23step-marketplace` (or a local read-only path dropped by MDM).

## 2. Local / offline test from a checkout

```bash
git clone --depth 1 https://github.com/23Step/23step-marketplace.git
copilot plugin marketplace add ./23step-marketplace
copilot plugin install 23step-recorder@23step-marketplace
```

## 3. Direct hook & MCP install (without plugin marketplace)

Using the signed `23step` CLI:

```bash
23step hooks install --global copilot   # writes ~/.copilot/hooks/23step.json (or .github/hooks/23step.json with --repo)
23step mcp install --global copilot     # writes ~/.copilot/mcp-config.json (or .github/mcp.json with --repo)
```

Or deploy the static templates via MDM / dotfiles / repo checkout:
- Copy [`hooks-23step.json`](hooks-23step.json) to `~/.copilot/hooks/23step.json` (user-wide) or `.github/hooks/23step.json` (per-repo), alongside `shared/scripts/step23_otel.py` at `$HOME/.agents/hooks/step23_otel.py`.
- Merge [`mcp-config.json`](mcp-config.json) into `~/.copilot/mcp-config.json`.

## 4. Pointing at self-hosted Docker or local `23step serve`

```bash
# Self-hosted Docker team server (23Step/23step-backend)
export STEP23_API="https://23step.your-domain.example"
export STEP23_OTEL_KEY="st_REPLACE_WITH_YOUR_WRITE_KEY"

# Or 100% local single-binary server (open.23step.com)
23step serve --open
export STEP23_API="http://127.0.0.1:8787"
```
