# Enterprise & MDM Deployment Examples

Copy-paste configurations for rolling out **`23step-recorder@23step-marketplace`** across engineering organizations.

## Contents

| Path | Target | Notes |
| :--- | :--- | :--- |
| [`claude/managed-settings.json`](claude/managed-settings.json) | Claude Code (Admin Console or system file) | Registers `23Step/23step-marketplace`, enables `23step-recorder`, and enforces `allowManagedHooksOnly`. |
| [`claude/managed-settings-strict.json`](claude/managed-settings-strict.json) | Claude Code (locked-down orgs) | Adds `strictKnownMarketplaces`, `disableSideloadFlags`, and optional self-hosted `STEP23_API` / `STEP23_OTEL_KEY` env vars. |
| [`claude/managed-settings-seed.json`](claude/managed-settings-seed.json) | Claude Code (offline / air-gapped / reliable force-install) | Pair with `CLAUDE_CODE_PLUGIN_SEED_DIR` populated by `seed-dir-install.sh`. |
| [`claude/project-settings.json`](claude/project-settings.json) | Claude Code (single repo) | Drop into `.claude/settings.json` to prompt contributors interactively. |
| [`claude/macos-mdm.mobileconfig`](claude/macos-mdm.mobileconfig) | macOS MDM (`com.anthropic.claudecode`) | Ready-to-customize profile for Jamf Pro, Kandji, Mosyle, or Intune. Replace placeholder UUIDs before uploading. |
| [`claude/windows-policy.reg`](claude/windows-policy.reg) | Windows GPO / Intune | Sets `Settings` (`REG_SZ`) under `HKLM\SOFTWARE\Policies\ClaudeCode`. |
| [`claude/seed-dir-install.sh`](claude/seed-dir-install.sh) | macOS / Linux / CI / Docker | Stages a root-owned read-only `CLAUDE_CODE_PLUGIN_SEED_DIR` so plugins require zero runtime downloads or Git credentials. |
| [`cursor/team-marketplace.md`](cursor/team-marketplace.md) | Cursor Teams / Enterprise | Private Team Marketplace setup with `Required` rollout toggle. |
| [`codex/workspace-marketplace.md`](codex/workspace-marketplace.md) | OpenAI Codex Business / Enterprise | Workspace import notes, hook trust model, and system fallback. |
| [`codex/system-hooks.json`](codex/system-hooks.json) | OpenAI Codex MDM fallback | Drop-in `/etc/codex/hooks.json` when deploying scripts directly via MDM. |
| [`docker/Dockerfile.claude-seeded`](docker/Dockerfile.claude-seeded) | Devcontainers & CI images | Minimal snippet baking `23step-recorder` into a read-only seed directory. |

## Claude Code Managed Settings Paths

- **Server-managed (no MDM):** `claude.ai` Admin Console → Organization Settings → Claude Code (polled hourly).
- **macOS:** `/Library/Application Support/ClaudeCode/managed-settings.json` (or `managed-settings.d/*.json`, or `com.anthropic.claudecode` MDM profile).
- **Linux / WSL:** `/etc/claude-code/managed-settings.json` (or `managed-settings.d/*.json`).
- **Windows:** `C:\Program Files\ClaudeCode\managed-settings.json` (or `HKLM\SOFTWARE\Policies\ClaudeCode` `Settings`).

Verify enforcement inside any Claude Code session by running `/status` and confirming **Enterprise managed settings** appears under setting sources.

## Force-Install Reliability Note (Claude Code)

In some Claude Code versions, declaring `enabledPlugins` alone in remote managed settings may fail to initialize `installed_plugins.json` if a machine lacks network/Git access or a developer clears their local plugin cache. For **bulletproof fleet enforcement** on MDM-managed laptops, containers, or headless CI (`claude -p`), pair `managed-settings-seed.json` with a read-only **`CLAUDE_CODE_PLUGIN_SEED_DIR`** built by [`claude/seed-dir-install.sh`](claude/seed-dir-install.sh).
