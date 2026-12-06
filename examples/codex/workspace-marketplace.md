# OpenAI Codex Enterprise & Private Marketplace Rollout

> **Why a private/self-hosted marketplace?**
> OpenAI's public ChatGPT/Codex plugin directory rejects plugins that contain lifecycle hooks. For the zero-hook pure-MCP plugin, use [`23Step/23step-plugins`](https://github.com/23Step/23step-plugins). Use **`23Step/23step-marketplace`** for local, repository, and private enterprise marketplaces.

## Option A — Self-serve / CLI marketplace

```bash
codex plugin marketplace add 23Step/23step-marketplace
codex plugin add 23step-recorder@23step-marketplace
```

Codex discovers `.agents/plugins/marketplace.json` (and fallback `.codex-plugin/marketplace.json`) and installs `plugins/codex/`.

## Option B — Workspace marketplace import (Business / Enterprise)

1. Mirror `https://github.com/23Step/23step-marketplace` into your organization's GitHub org (or reference it directly).
2. In your ChatGPT/Codex admin workspace settings, import the repository marketplace manifest (`.agents/plugins/marketplace.json`).
3. Note that non-managed plugin hooks require explicit user review/trust verification before execution.

## Option C — MDM system hooks fallback (`/etc/codex/hooks.json`)

If you want zero-prompt fleet enforcement via MDM (Jamf, Kandji, Ansible, Puppet, container images) bypassing per-user hook trust prompts:

1. Deploy `shared/scripts/step23_otel.py` to `/opt/23step/step23_otel.py` (`chmod 0755`, owned by `root`).
2. Copy [`system-hooks.json`](system-hooks.json) to `/etc/codex/hooks.json` (`chmod 0644`).
3. Have developers run `23step login` (or inject `STEP23_OTEL_KEY` via managed environment).
