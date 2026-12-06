# Cursor Private Team Marketplace Rollout

Available on **Cursor Teams** and **Enterprise** plans.

## 1. Mirror or connect this repository

1. Fork or mirror `https://github.com/23Step/23step-marketplace` into your organization's GitHub org (recommended if your security policy requires pinning/reviewing updates before rollout), or link `23Step/23step-marketplace` directly.
2. Open the **Cursor Admin Dashboard** → **Plugins & MCPs** (or **Integrations** → **Private Team Marketplaces**).
3. Add the GitHub repository. Cursor reads `.cursor-plugin/marketplace.json` and exposes **`23step-recorder`** (pointing to `./plugins/cursor`). Pushing tagged updates automatically refreshes the catalog via the GitHub integration webhook.

## 2. Choose an enforcement level

Set **`23step-recorder`** to one of:
- **Default Off** — discoverable inside Cursor for opt-in teams.
- **Default On** — enabled automatically for new/synced seats (users can toggle off).
- **Required** — mandated across the organization or selected sub-teams.

## 3. Enable plugin hooks & handle Cursor CLI

- **IDE setting:** Verify that third-party/plugin hooks are permitted in your organization's Cursor policy settings.
- **Cursor CLI (`cursor-agent`):** Some Cursor CLI releases handle plugin-scoped hooks separately from the IDE. If you also need guaranteed recording in standalone `cursor-agent` terminal runs, deploy `~/.cursor/hooks.json` (or run `23step hooks install --global cursor`) via MDM alongside the team plugin.
- **Local sideloading lock-down:** Enterprise tiers leave **Allow Local Plugin Imports** off by default so developers only install from your vetted Private Team Marketplace.

## 4. Developer authentication

Hooks fail open silently until authenticated. Developers run `23step login` (or `python3 <plugin-root>/scripts/step23_login.py`), or IT injects `STEP23_OTEL_KEY` (and optional `STEP23_API` for self-hosted deployments).
