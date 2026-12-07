# 23step Marketplace (`23step-recorder`)

Official self-hosted and enterprise agent plugin marketplace for **[23step](https://23step.com)** across **Claude Code**, **Cursor**, **OpenAI Codex**, **GitHub Copilot CLI**, **Gemini CLI**, and **Antigravity**.

This repository packages the full **`23step-recorder`** bundle (pinned to tagged releases of [`23Step/23step`](https://github.com/23Step/23step)):

- **OTLP lifecycle telemetry hooks** (`step23_otel.py` / `cursor_step23_otel.py`, zero third-party Python dependencies) recording prompts, tool calls, commands, thoughts, responses, subagents, and diffs.
- **Mid-turn live feedback & instructions** pulled automatically via `X-Step23-Feedback-Seq` / `GET /runs/{id}/feedback` (or the local `23step` daemon socket when present).
- **Optional headless CDP screenshot capture** — automatically starts the local `23step` daemon when the signed `23step` CLI is installed (`brew install 23step/tap/23step`) and Chrome/Playwright exposes a loopback DevTools port (`127.0.0.1:9222`).
- **Streamable HTTP MCP server** (`https://mcp.23step.com/mcp`) with native **MCP OAuth 2.1** for run inspection and Session Marketplace reports (**Catch**, **Aegis**, **Attest**, **Lore**, **Stride**, **SchemaWatch**, **TestForge**, **ShipLog**).
- **Zero-dependency browser OAuth 2.1 PKCE login CLI** (`scripts/step23_login.py`).
- **Shared agent skills** (`setup-23step-recorder`, `inspect-run`, `resolve-plugin-tasks`, `query-lore-wiki`).

> **Looking for the zero-hook, pure-MCP marketplace (public store submissions)?**
> Use **[`23Step/23step-plugins`](https://github.com/23Step/23step-plugins)** instead. We keep `23step-plugins` strictly hook-free so it stays eligible for public directories that prohibit lifecycle hooks (such as the public OpenAI Codex/ChatGPT catalog). The two catalogs use distinct names (`23step@23step` vs `23step-recorder@23step-marketplace`) so they never collide.

---

## Quickstart by Harness

| Harness | Bundle | Catalog / Entry | Install |
| :--- | :--- | :--- | :--- |
| **Claude Code** | [`plugins/claude/`](plugins/claude/) | `.claude-plugin/marketplace.json` | `claude plugin marketplace add 23Step/23step-marketplace`<br>`claude plugin install 23step-recorder@23step-marketplace --scope user` |
| **GitHub Copilot CLI** | [`plugins/copilot/`](plugins/copilot/) | `.github/plugin/marketplace.json` | `copilot plugin marketplace add 23Step/23step-marketplace`<br>`copilot plugin install 23step-recorder@23step-marketplace` |
| **Cursor** | [`plugins/cursor/`](plugins/cursor/) | `.cursor-plugin/marketplace.json` | Add `23Step/23step-marketplace` as a Private Team Marketplace (or custom marketplace) → install `23step-recorder` |
| **OpenAI Codex** | [`plugins/codex/`](plugins/codex/) | `.agents/plugins/marketplace.json` | `codex plugin marketplace add 23Step/23step-marketplace`<br>`codex plugin add 23step-recorder@23step-marketplace` |
| **Gemini CLI** | [`plugins/gemini/`](plugins/gemini/) | `gemini-extension.json` (root) | `gemini extensions install https://github.com/23Step/23step-marketplace` |
| **Antigravity** | [`plugins/antigravity/`](plugins/antigravity/) | Self-contained bundle | Copy `plugins/antigravity/` to `~/.gemini/config/plugins/23step-recorder/` |

### Single-session test in Claude Code (no marketplace registration)

```bash
git clone --depth 1 https://github.com/23Step/23step-marketplace.git
claude --plugin-dir ./23step-marketplace/plugins/claude
```

---

## Authenticate

Hooks **fail open and stay silent** until a `runs:write` telemetry key is present.

### Interactive developer sign-in (Browser OAuth 2.1 PKCE)

```bash
# If the 23step CLI is installed:
23step login

# Or run the bundled zero-dependency Python login CLI inside any plugin copy:
python3 scripts/step23_login.py
python3 scripts/step23_login.py --status
```

This opens `https://app.23step.com/oauth/authorize`, requests `runs:write` consent, creates a revocable key in **Account › API keys**, and saves it atomically to `~/.config/23step-otel-key` (`chmod 600`) without printing the token. Pass `--no-browser` over SSH/remote terminals.

For **MCP inspection tools**, approve OAuth 2.1 inside your harness when prompted (or run `/mcp auth 23step`).

### Managed fleets, CI, & self-hosted servers

Set environment variables via Managed Settings `env`, shell profile, or CI secrets:

| Variable | Purpose |
| :--- | :--- |
| `STEP23_OTEL_KEY` | Scoped `st_` telemetry write key (`runs:write`) — skips local key file prompt |
| `STEP23_API` / `STEP23_OTEL_ENDPOINT` | Custom endpoint for self-hosted Docker (`23Step/23step`) or local `23step serve` (`http://127.0.0.1:8787`) |
| `STEP23_OTEL_KEY_FILE` | Override key file path (default `~/.config/23step-otel-key`) |
| `STEP23_PAUSED=1` | Temporarily pause telemetry recording (or use `23step pause` / `.23stepignore`) |

---

## Organization-Wide & MDM Rollout

Ready-to-use enterprise templates live in **[`examples/`](examples/)**:

- **Claude Code Managed Settings** (server-managed via `claude.ai` Admin Console, or file-based `managed-settings.json` / `managed-settings.d/`):
  - Standard org catalog: [`examples/claude/managed-settings.json`](examples/claude/managed-settings.json)
  - Locked-down strict allowlist + `allowManagedHooksOnly` + `disableSideloadFlags`: [`examples/claude/managed-settings-strict.json`](examples/claude/managed-settings-strict.json)
  - Air-gapped / offline `CLAUDE_CODE_PLUGIN_SEED_DIR`: [`examples/claude/managed-settings-seed.json`](examples/claude/managed-settings-seed.json) + [`examples/claude/seed-dir-install.sh`](examples/claude/seed-dir-install.sh)
  - Per-repo `.claude/settings.json`: [`examples/claude/project-settings.json`](examples/claude/project-settings.json)
  - macOS MDM profile (Jamf / Kandji / Mosyle / Intune): [`examples/claude/macos-mdm.mobileconfig`](examples/claude/macos-mdm.mobileconfig)
  - Windows Group Policy / Registry (`HKLM\SOFTWARE\Policies\ClaudeCode`): [`examples/claude/windows-policy.reg`](examples/claude/windows-policy.reg)
- **Cursor Private Team Marketplace** (`Default Off` / `Default On` / `Required`): [`examples/cursor/team-marketplace.md`](examples/cursor/team-marketplace.md)
- **OpenAI Codex Enterprise / `/etc/codex/` fallback**: [`examples/codex/workspace-marketplace.md`](examples/codex/workspace-marketplace.md) + [`examples/codex/system-hooks.json`](examples/codex/system-hooks.json)
- **GitHub Copilot CLI Enterprise / `.github/hooks/` fallback**: [`examples/copilot/enterprise-marketplace.md`](examples/copilot/enterprise-marketplace.md) + [`examples/copilot/hooks-23step.json`](examples/copilot/hooks-23step.json) + [`examples/copilot/mcp-config.json`](examples/copilot/mcp-config.json)
- **Pre-seeded Docker / devcontainer image**: [`examples/docker/Dockerfile.claude-seeded`](examples/docker/Dockerfile.claude-seeded)

### Mirroring this repo internally

Security teams that disallow external GitHub marketplaces can fork or mirror this repository internally (it contains only manifests, skills, static icons, and inspectable stdlib-only Python scripts — no compiled binaries). Update `extraKnownMarketplaces` / `strictKnownMarketplaces` to point at your internal mirror URL, or pre-seed machines with [`examples/claude/seed-dir-install.sh`](examples/claude/seed-dir-install.sh).

---

## Optional: Live Headless Browser CDP Screenshots

The plugin itself works with **zero installed binaries** for telemetry, transcripts, mid-turn feedback, and MCP. To also attach live headless browser screenshots (and the floating desktop HUD), install the signed `23step` CLI alongside the plugin:

```bash
brew install 23step/tap/23step                 # macOS (or APT/RPM/pip — see github.com/23Step/23step)
brew install --cask 23step/tap/23step-overlay  # optional floating HUD
```

Whenever the agent launches headless Chrome/Playwright with `--remote-debugging-address=127.0.0.1 --remote-debugging-port=9222` (or another free loopback port), the bundled `step23_otel.py` hook detects it and automatically starts `23step start --headless --cdp ...`.

## Coexistence & Deduplication

`step23_otel.py` performs atomic cross-hook event deduplication (`claim_cross_hook_event`). If a repository also checks in `.agents/hooks.json`, `.claude/settings.json`, `.cursor/hooks.json`, `.codex/hooks.json`, `.github/hooks/23step.json`, or `.gemini/settings.json`, both plugin and repo hooks stay safe without duplicating runs or events.

---

## Updating Bundled Hooks & Validating

Hook source of truth lives in [`23Step/23step`](https://github.com/23Step/23step). See [`shared/UPSTREAM.json`](shared/UPSTREAM.json) for the pinned tag and commit SHA.

```bash
# Refresh step23_otel.py and cursor_step23_otel.py from a tagged 23Step/23step release:
./scripts/sync-from-client.sh v0.4.4

# Or sync local shared/ edits across all 6 bundles and validate:
python3 -B scripts/sync_and_validate.py --sync
python3 -B scripts/sync_and_validate.py --check

# Run local mock-server tests (PKCE login, all 5 hook scripts, cross-hook dedup, feedback, fail-open):
python3 -B -m unittest discover -s tests -v
```

Maintainers can also trigger the **Sync Hooks from 23Step/23step** GitHub Actions workflow (`workflow_dispatch`) to open a version-bump PR automatically.

## License

[Apache-2.0](LICENSE) — plugin bundles, skills, and MDM templates in this repository are distributed under Apache-2.0 (upstream [`23Step/23step`](https://github.com/23Step/23step) is GNU AGPL-3.0 with commercial Enterprise modules in `server/ee/`).
