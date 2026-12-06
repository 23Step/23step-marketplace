---
name: setup-23step-recorder
description: Sign in to 23step via the browser OAuth 2.1 login CLI, verify session telemetry recording and MCP connectivity, and optionally enable local headless CDP screenshot capture. Use when setting up 23step-recorder, fixing missing runs, or checking recorder auth status.
---

# Set Up & Verify 23step Recorder

The **`23step-recorder`** plugin bundles:
- **OTLP lifecycle hooks** (`scripts/step23_otel.py`) streaming prompts, tool calls, commands, thoughts, responses, and diffs to `https://api.23step.com/v1/traces` (or `STEP23_API` / `STEP23_OTEL_ENDPOINT` for self-hosted deployments).
- **Mid-turn live feedback & instructions** pulled automatically via `X-Step23-Feedback-Seq` / `GET /runs/{id}/feedback` (or the local `23step` daemon socket when present).
- **Optional headless CDP screenshot capture** automatically enabled whenever the signed `23step` CLI (`brew install 23step/tap/23step`) is installed and headless Chrome/Playwright exposes a loopback DevTools port (`127.0.0.1:9222`).
- **Streamable HTTP MCP server** (`https://mcp.23step.com/mcp`) using native MCP OAuth 2.1.

Hooks fail open and stay silent until a `runs:write` key is configured.

## 1. Check current telemetry authentication status

```bash
# Using the 23step CLI if installed:
23step login --status

# Or using the bundled zero-dependency Python helper:
python3 "<plugin-root>/scripts/step23_login.py" --status
```

- **Exit 0:** A valid `runs:write` key is configured and accepted by `/v1/traces`.
- **Exit 1:** No key is saved yet (or the key was revoked). Continue to Step 2.

## 2. Sign in via browser OAuth 2.1 PKCE (Recommended)

```bash
# Using the 23step CLI if installed:
23step login

# Or using the bundled zero-dependency Python helper:
python3 "<plugin-root>/scripts/step23_login.py"
```

This opens `https://app.23step.com/oauth/authorize` in your browser, requests `runs:write` consent, creates a revocable machine key in **Account › API keys**, and writes it atomically to `~/.config/23step-otel-key` (`chmod 600`) without printing the secret.

- **Self-hosted / custom API:** pass `--api https://23step.internal.example.com` (and set `STEP23_API` in your shell or managed settings `env`).
- **Remote / SSH / headless terminal:** pass `--no-browser` and open the printed authorization URL manually.
- **Managed fleets / CI:** inject `STEP23_OTEL_KEY` (and optional `STEP23_API`) via Managed Settings `env` or CI secrets—never print or commit the value.

## 3. Authenticate MCP inspection (optional)

For interactive MCP read tools (`get_run_summary`, `inspect_step`, `search_run_logs`, `get_step_image`), click **Sign in / Authenticate** (or run `/mcp auth 23step`) to complete MCP OAuth 2.1 against `https://mcp.23step.com/mcp`.

## 4. Enable live headless CDP screenshots (optional)

Install the signed, notarized `23step` CLI so hooks automatically start the headless CDP capture daemon when your agent launches a browser:

```bash
brew install 23step/tap/23step   # macOS (or APT/RPM/pip — see github.com/23Step/23step)
```

Pause capture anytime via `23step pause`, `STEP23_PAUSED=1`, or creating `.23stepignore` in a repository.

## 5. Coexisting with repository hooks & pure-MCP `23step`

`step23_otel.py` performs atomic cross-hook event deduplication (`claim_cross_hook_event`), so plugin hooks coexist safely with repository-checked-in `.agents/hooks.json`, `.claude/settings.json`, `.cursor/hooks.json`, `.codex/hooks.json`, or `.gemini/settings.json` without duplicating runs.

## 6. Safety

Never print, echo, log, or commit `~/.config/23step-otel-key`, `STEP23_OTEL_KEY`, `STEP23_MCP_KEY`, `STEP23_TOKEN`, or any `st_` API key.
