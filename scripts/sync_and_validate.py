#!/usr/bin/env python3
"""Sync shared assets, skills, and hook scripts across all 6 harness bundles and validate.

Maintains the official full `23step-recorder` bundle in `23Step/23step-marketplace`
(OTLP lifecycle hooks + Streamable HTTP MCP OAuth 2.1 + browser login CLI + skills):
  - Claude Code        (`plugins/claude`)
  - GitHub Copilot CLI (`plugins/copilot`)
  - Cursor             (`plugins/cursor`)
  - OpenAI Codex       (`plugins/codex`)
  - Gemini CLI         (`plugins/gemini` + mirrored repo root extension)
  - Antigravity        (`plugins/antigravity`)

For the strictly zero-hook pure-MCP catalog (public marketplace submissions), see
https://github.com/23Step/23step-plugins.

Usage:
  python3 scripts/sync_and_validate.py --sync
  python3 scripts/sync_and_validate.py --check
  python3 scripts/sync_and_validate.py --from-client /path/to/23step --version 0.4.5 --sync
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_DIR = ROOT / "shared"
SHARED_SKILLS = SHARED_DIR / "skills"
SHARED_ASSETS = SHARED_DIR / "assets"
SHARED_SCRIPTS = SHARED_DIR / "scripts"
UPSTREAM_META = SHARED_DIR / "UPSTREAM.json"

SHARED_OTEL = SHARED_SCRIPTS / "step23_otel.py"
SHARED_CURSOR_OTEL = SHARED_SCRIPTS / "cursor_step23_otel.py"
SHARED_LOGIN = SHARED_SCRIPTS / "step23_login.py"

MARKETPLACE_NAME = "23step-marketplace"
PLUGIN_NAME = "23step-recorder"
EXPECTED_REPO_URL = "https://github.com/23Step/23step-marketplace"
EXPECTED_MCP_URL = "https://mcp.23step.com/mcp"

SKILL_TARGETS = [
    ROOT / "skills",  # Root Gemini CLI extension auto-discovery
    ROOT / "plugins" / "claude" / "skills",
    ROOT / "plugins" / "copilot" / "skills",
    ROOT / "plugins" / "cursor" / "skills",
    ROOT / "plugins" / "codex" / "skills",
    ROOT / "plugins" / "gemini" / "skills",
    ROOT / "plugins" / "antigravity" / "skills",
]

ASSET_TARGETS = [
    (ROOT / "plugins" / "claude" / "assets", [("logo.png", "icon.png")]),
    (ROOT / "plugins" / "cursor" / "assets", [("logo.svg", "logo.svg")]),
    (ROOT / "plugins" / "codex" / "assets", [("logo.svg", "logo.svg"), ("logo.png", "logo.png")]),
    (ROOT / "plugins" / "antigravity" / "assets", [("logo.svg", "logo.svg")]),
]

SCRIPT_TARGETS: list[tuple[Path, list[Path]]] = [
    (ROOT / "scripts", [SHARED_OTEL, SHARED_LOGIN]),  # Root Gemini CLI extension scripts
    (ROOT / "plugins" / "claude" / "scripts", [SHARED_OTEL, SHARED_LOGIN]),
    (ROOT / "plugins" / "copilot" / "scripts", [SHARED_OTEL, SHARED_LOGIN]),
    (ROOT / "plugins" / "cursor" / "scripts", [SHARED_OTEL, SHARED_CURSOR_OTEL, SHARED_LOGIN]),
    (ROOT / "plugins" / "codex" / "scripts", [SHARED_OTEL, SHARED_LOGIN]),
    (ROOT / "plugins" / "gemini" / "scripts", [SHARED_OTEL, SHARED_LOGIN]),
    (ROOT / "plugins" / "antigravity" / "scripts", [SHARED_OTEL, SHARED_LOGIN]),
]

ROOT_GEMINI_MIRRORS = [
    (ROOT / "plugins" / "gemini" / "gemini-extension.json", ROOT / "gemini-extension.json"),
    (ROOT / "plugins" / "gemini" / "GEMINI.md", ROOT / "GEMINI.md"),
    (ROOT / "plugins" / "gemini" / "hooks" / "hooks.json", ROOT / "hooks" / "hooks.json"),
]

VERSIONED_JSON_FILES = [
    ROOT / ".claude-plugin" / "marketplace.json",
    ROOT / ".github" / "plugin" / "marketplace.json",
    ROOT / ".cursor-plugin" / "marketplace.json",
    ROOT / ".agents" / "plugins" / "marketplace.json",
    ROOT / ".codex-plugin" / "marketplace.json",
    ROOT / "plugins" / "claude" / ".claude-plugin" / "plugin.json",
    ROOT / "plugins" / "copilot" / "plugin.json",
    ROOT / "plugins" / "cursor" / ".cursor-plugin" / "plugin.json",
    ROOT / "plugins" / "codex" / "plugin.json",
    ROOT / "plugins" / "codex" / ".codex-plugin" / "plugin.json",
    ROOT / "plugins" / "gemini" / "gemini-extension.json",
    ROOT / "plugins" / "antigravity" / "plugin.json",
]

# Scripts that legitimately reference dev.23step.com behind explicit `--dev` flags.
DEV_URL_ALLOWED_FILENAMES = {
    "sync_and_validate.py",
    "step23_otel.py",
    "cursor_step23_otel.py",
    "step23_login.py",
    "test_marketplace.py",
}

ANTIGRAVITY_ALLOWED_FIELDS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}

CURSOR_EXPECTED_EVENTS = (
    "sessionStart",
    "sessionEnd",
    "subagentStart",
    "subagentStop",
    "preToolUse",
    "postToolUse",
    "postToolUseFailure",
    "beforeShellExecution",
    "afterShellExecution",
    "beforeMCPExecution",
    "afterMCPExecution",
    "beforeReadFile",
    "afterFileEdit",
    "beforeSubmitPrompt",
    "afterAgentResponse",
    "afterAgentThought",
    "stop",
    "preCompact",
)

GEMINI_EXPECTED_EVENTS = (
    "SessionStart",
    "SessionEnd",
    "BeforeAgent",
    "AfterAgent",
    "BeforeModel",
    "AfterModel",
    "BeforeTool",
    "AfterTool",
    "Notification",
)

CLAUDE_CODEX_EXPECTED_EVENTS = (
    "SessionStart",
    "UserPromptSubmit",
    "PreToolUse",
    "PostToolUse",
    "Stop",
)

COPILOT_EXPECTED_EVENTS = (
    "sessionStart",
    "sessionEnd",
    "userPromptSubmitted",
    "preToolUse",
    "postToolUse",
    "agentStop",
    "subagentStart",
    "subagentStop",
    "errorOccurred",
)

ANTIGRAVITY_EXPECTED_EVENTS = (
    "SessionStart",
    "PreInvocation",
    "PostInvocation",
    "PreToolUse",
    "PostToolUse",
    "Stop",
)

SECRET_PATTERN = re.compile(r"\bst_(?!REPLACE_WITH_YOUR_|YOUR_|test_|mock_|example_)[A-Za-z0-9_-]{16,}\b")
KEBAB_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")


def _copy_exec(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    os.chmod(dst, 0o755)


def sync_from_client(client_dir: Path, ref_override: str = "", version_override: str = "") -> str:
    """Rebuild standalone `step23_otel.py` and refresh `cursor_step23_otel.py` from `23Step/23step`."""
    sync_hooks = client_dir / "scripts" / "sync-hooks.py"
    if not sync_hooks.is_file():
        raise SystemExit(f"Expected {sync_hooks} inside 23Step/23step checkout")

    SHARED_SCRIPTS.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, "-B", str(sync_hooks), "--bundle-out", str(SHARED_OTEL)],
        check=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    os.chmod(SHARED_OTEL, 0o755)

    cursor_candidates = [
        client_dir / "cli" / "internal" / "hooksinstall" / "embedded" / "cursor_step23_otel.py",
        client_dir / ".cursor" / "hooks" / "step23_otel.py",
    ]
    cursor_src = next((p for p in cursor_candidates if p.is_file()), None)
    if cursor_src is None:
        raise SystemExit(f"Could not find cursor hook wrapper in {client_dir}")
    _copy_exec(cursor_src, SHARED_CURSOR_OTEL)

    sha = ""
    detected_ref = ref_override.strip()
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(client_dir), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not detected_ref:
            detected_ref = subprocess.check_output(
                ["git", "-C", str(client_dir), "describe", "--tags", "--exact-match"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
    except subprocess.CalledProcessError:
        pass

    prev = json.loads(UPSTREAM_META.read_text(encoding="utf-8")) if UPSTREAM_META.is_file() else {}
    version = version_override.strip()
    if not version and detected_ref.startswith("v") and SEMVER_PATTERN.match(detected_ref[1:]):
        version = detected_ref[1:]
    if not version:
        version = str(prev.get("version") or "0.4.4")

    meta = {
        "repository": "https://github.com/23Step/23step",
        "ref": detected_ref or sha or str(prev.get("ref") or "main"),
        "version": version,
        "sha": sha or str(prev.get("sha") or ""),
        "syncedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    UPSTREAM_META.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return version


def set_manifest_version(version: str) -> None:
    if not SEMVER_PATTERN.match(version):
        raise SystemExit(f"Invalid semver version: {version!r}")
    for path in VERSIONED_JSON_FILES:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if "version" in doc:
            doc["version"] = version
        if isinstance(doc.get("metadata"), dict) and "version" in doc["metadata"]:
            doc["metadata"]["version"] = version
        if isinstance(doc.get("plugins"), list):
            for entry in doc["plugins"]:
                if isinstance(entry, dict) and "version" in entry:
                    entry["version"] = version
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    if UPSTREAM_META.is_file():
        meta = json.loads(UPSTREAM_META.read_text(encoding="utf-8"))
        meta["version"] = version
        UPSTREAM_META.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def sync_dir_tree(src: Path, targets: list[Path]) -> None:
    for target in targets:
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src, target)


def sync_all() -> None:
    sync_dir_tree(SHARED_SKILLS, SKILL_TARGETS)

    for target_dir, mappings in ASSET_TARGETS:
        target_dir.mkdir(parents=True, exist_ok=True)
        expected_names = {dst_name for _, dst_name in mappings}
        for existing in list(target_dir.iterdir()):
            if existing.name not in expected_names:
                if existing.is_dir():
                    shutil.rmtree(existing)
                else:
                    existing.unlink()
        for src_name, dst_name in mappings:
            shutil.copy2(SHARED_ASSETS / src_name, target_dir / dst_name)

    for target_dir, scripts in SCRIPT_TARGETS:
        target_dir.mkdir(parents=True, exist_ok=True)
        if target_dir != ROOT / "scripts":
            expected_names = {s.name for s in scripts}
            for existing in list(target_dir.iterdir()):
                if existing.name not in expected_names:
                    if existing.is_dir():
                        shutil.rmtree(existing)
                    else:
                        existing.unlink()
        for src in scripts:
            _copy_exec(src, target_dir / src.name)

    for src, dst in ROOT_GEMINI_MIRRORS:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def load_json(path: Path, errors: list[str]):
    if not path.is_file():
        errors.append(f"Missing required JSON file: {path.relative_to(ROOT)}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        errors.append(f"Invalid JSON in {path.relative_to(ROOT)}: {exc}")
        return None


def parse_frontmatter(md_text: str) -> dict[str, str] | None:
    lines = md_text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        if ":" in line:
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip()
    return None


def check_no_secrets_or_dev_urls(errors: list[str]) -> None:
    for p in ROOT.rglob("*"):
        if ".git" in p.parts or "__pycache__" in p.parts or not p.is_file():
            continue
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".ico", ".pyc"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.name not in DEV_URL_ALLOWED_FILENAMES and "dev.23step.com" in text:
            errors.append(f"Development URL found in {p.relative_to(ROOT)}")
        if SECRET_PATTERN.search(text):
            errors.append(f"Potential hardcoded API key found in {p.relative_to(ROOT)}")


def check_shared_sync(errors: list[str]) -> None:
    canonical_skills = sorted(p.relative_to(SHARED_SKILLS) for p in SHARED_SKILLS.rglob("*") if p.is_file())
    if not canonical_skills:
        errors.append("No shared skills found under shared/skills")
    for rel in canonical_skills:
        if rel.name == "SKILL.md":
            fm = parse_frontmatter((SHARED_SKILLS / rel).read_text(encoding="utf-8"))
            if not fm or not fm.get("name") or not fm.get("description"):
                errors.append(f"Missing YAML frontmatter name/description in shared/skills/{rel}")
    for target in SKILL_TARGETS:
        if not target.is_dir():
            errors.append(f"Missing synced skills directory: {target.relative_to(ROOT)}")
            continue
        actual = sorted(p.relative_to(target) for p in target.rglob("*") if p.is_file())
        if actual != canonical_skills:
            errors.append(f"Skill tree drift in {target.relative_to(ROOT)}")
            continue
        for rel in canonical_skills:
            if (target / rel).read_bytes() != (SHARED_SKILLS / rel).read_bytes():
                errors.append(f"Skill file out of sync: {(target / rel).relative_to(ROOT)}")

    for target_dir, mappings in ASSET_TARGETS:
        for src_name, dst_name in mappings:
            src = SHARED_ASSETS / src_name
            dst = target_dir / dst_name
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                errors.append(f"Asset out of sync: {dst.relative_to(ROOT)}")

    for target_dir, scripts in SCRIPT_TARGETS:
        for src in scripts:
            dst = target_dir / src.name
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                errors.append(f"Script out of sync: {dst.relative_to(ROOT)}")
            elif not os.access(dst, os.X_OK):
                errors.append(f"Script is not executable: {dst.relative_to(ROOT)}")

    for src, dst in ROOT_GEMINI_MIRRORS:
        if not dst.is_file() or dst.read_bytes() != src.read_bytes():
            errors.append(f"Root Gemini mirror out of sync: {dst.relative_to(ROOT)}")


def check_versions_and_catalogs(errors: list[str]) -> str:
    upstream = load_json(UPSTREAM_META, errors) or {}
    expected_version = str(upstream.get("version") or "")
    if not SEMVER_PATTERN.match(expected_version):
        errors.append(f"Invalid version in shared/UPSTREAM.json: {expected_version!r}")

    catalogs = [
        (ROOT / ".claude-plugin" / "marketplace.json", "./plugins/claude"),
        (ROOT / ".github" / "plugin" / "marketplace.json", "./plugins/copilot"),
        (ROOT / ".cursor-plugin" / "marketplace.json", "./plugins/cursor"),
        (ROOT / ".agents" / "plugins" / "marketplace.json", "./plugins/codex"),
        (ROOT / ".codex-plugin" / "marketplace.json", "./plugins/codex"),
    ]
    for path, expected_source in catalogs:
        doc = load_json(path, errors)
        if not isinstance(doc, dict):
            continue
        rel = path.relative_to(ROOT)
        if doc.get("name") != MARKETPLACE_NAME:
            errors.append(f"{rel}: expected name '{MARKETPLACE_NAME}', got {doc.get('name')!r}")
        meta_ver = (doc.get("metadata") or {}).get("version")
        if expected_version and meta_ver != expected_version:
            errors.append(f"{rel}: metadata.version {meta_ver!r} != {expected_version!r}")
        plugins = doc.get("plugins")
        if not isinstance(plugins, list) or len(plugins) != 1:
            errors.append(f"{rel}: expected exactly 1 plugin entry")
            continue
        entry = plugins[0]
        if entry.get("name") != PLUGIN_NAME:
            errors.append(f"{rel}: plugin name {entry.get('name')!r} != '{PLUGIN_NAME}'")
        if entry.get("source") != expected_source:
            errors.append(f"{rel}: plugin source {entry.get('source')!r} != {expected_source!r}")
        if expected_version and entry.get("version") != expected_version:
            errors.append(f"{rel}: plugin version {entry.get('version')!r} != {expected_version!r}")
        src_dir = (ROOT / expected_source).resolve()
        if not src_dir.is_dir():
            errors.append(f"{rel}: plugin source directory missing: {expected_source}")
    return expected_version


def validate_claude(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "claude"
    manifest = load_json(pdir / ".claude-plugin" / "plugin.json", errors)
    if isinstance(manifest, dict):
        if manifest.get("name") != PLUGIN_NAME or not KEBAB_PATTERN.match(manifest["name"]):
            errors.append("Claude plugin.json has invalid name")
        if expected_version and manifest.get("version") != expected_version:
            errors.append("Claude plugin.json version mismatch")
        if manifest.get("repository") != EXPECTED_REPO_URL:
            errors.append("Claude plugin.json repository mismatch")
        icon = manifest.get("icon")
        if not icon or not (pdir / icon).is_file():
            errors.append(f"Claude plugin icon missing: {icon}")
    mcp = load_json(pdir / ".mcp.json", errors)
    if isinstance(mcp, dict):
        srv = (mcp.get("mcpServers") or {}).get("23step") or {}
        if srv.get("type") != "http" or srv.get("url") != EXPECTED_MCP_URL:
            errors.append("Claude .mcp.json must declare HTTP MCP server for https://mcp.23step.com/mcp")
    hooks = load_json(pdir / "hooks" / "hooks.json", errors)
    if isinstance(hooks, dict):
        table = hooks.get("hooks") or {}
        for ev in CLAUDE_CODEX_EXPECTED_EVENTS:
            if ev not in table:
                errors.append(f"Claude hooks.json missing event '{ev}'")
        raw = json.dumps(hooks)
        if "${CLAUDE_PLUGIN_ROOT}/scripts/step23_otel.py" not in raw or "--claude" not in raw:
            errors.append("Claude hooks.json must invoke ${CLAUDE_PLUGIN_ROOT}/scripts/step23_otel.py --claude")


def validate_copilot(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "copilot"
    manifest = load_json(pdir / "plugin.json", errors)
    if isinstance(manifest, dict):
        if manifest.get("name") != PLUGIN_NAME or not KEBAB_PATTERN.match(manifest["name"]):
            errors.append("Copilot plugin.json has invalid name")
        if expected_version and manifest.get("version") != expected_version:
            errors.append("Copilot plugin.json version mismatch")
        if manifest.get("repository") != EXPECTED_REPO_URL:
            errors.append("Copilot plugin.json repository mismatch")
        if manifest.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
            errors.append("Copilot plugin.json must declare Agent Plugins 1.0 $schema")
    mcp = load_json(pdir / "mcp.json", errors)
    if isinstance(mcp, dict):
        srv = (mcp.get("mcpServers") or {}).get("23step") or {}
        if srv.get("type") != "http" or srv.get("url") != EXPECTED_MCP_URL:
            errors.append("Copilot mcp.json must declare HTTP MCP server for https://mcp.23step.com/mcp")
        if srv.get("tools") != ["*"]:
            errors.append("Copilot mcp.json must set tools: ['*']")
    hooks = load_json(pdir / "com.github.copilot" / "hooks" / "hooks.json", errors)
    if isinstance(hooks, dict):
        if hooks.get("version") != 1:
            errors.append("Copilot hooks.json must declare version: 1")
        table = hooks.get("hooks") or {}
        for ev in COPILOT_EXPECTED_EVENTS:
            entries = table.get(ev)
            if not isinstance(entries, list) or not entries:
                errors.append(f"Copilot hooks.json missing event '{ev}'")
                continue
            bash_cmd = str((entries[0] or {}).get("bash") or "")
            ps_cmd = str((entries[0] or {}).get("powershell") or "")
            expected_suffix = f"--copilot --event {ev}"
            if "${PLUGIN_ROOT}/scripts/step23_otel.py" not in bash_cmd or expected_suffix not in bash_cmd:
                errors.append(f"Copilot hooks.json '{ev}' bash command must invoke ${{PLUGIN_ROOT}}/scripts/step23_otel.py {expected_suffix}")
            if "${PLUGIN_ROOT}/scripts/step23_otel.py" not in ps_cmd or expected_suffix not in ps_cmd:
                errors.append(f"Copilot hooks.json '{ev}' powershell command must invoke ${{PLUGIN_ROOT}}/scripts/step23_otel.py {expected_suffix}")


def validate_cursor(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "cursor"
    manifest = load_json(pdir / ".cursor-plugin" / "plugin.json", errors)
    if isinstance(manifest, dict):
        if manifest.get("name") != PLUGIN_NAME:
            errors.append("Cursor plugin.json has invalid name")
        if expected_version and manifest.get("version") != expected_version:
            errors.append("Cursor plugin.json version mismatch")
        if manifest.get("hooks") != "hooks/hooks.json" or manifest.get("mcpServers") != "mcp.json":
            errors.append("Cursor plugin.json must reference hooks/hooks.json and mcp.json")
        logo = manifest.get("logo")
        if not logo or not (pdir / logo).is_file():
            errors.append(f"Cursor plugin logo missing: {logo}")
    mcp = load_json(pdir / "mcp.json", errors)
    if isinstance(mcp, dict):
        srv = (mcp.get("mcpServers") or {}).get("23step") or {}
        if srv.get("url") != EXPECTED_MCP_URL:
            errors.append("Cursor mcp.json must point to https://mcp.23step.com/mcp")
    hooks = load_json(pdir / "hooks" / "hooks.json", errors)
    if isinstance(hooks, dict):
        if hooks.get("version") != 1:
            errors.append("Cursor hooks.json must declare version: 1")
        table = hooks.get("hooks") or {}
        for ev in CURSOR_EXPECTED_EVENTS:
            if ev not in table:
                errors.append(f"Cursor hooks.json missing event '{ev}'")
        if "${CURSOR_PLUGIN_ROOT}/scripts/cursor_step23_otel.py" not in json.dumps(hooks):
            errors.append("Cursor hooks.json must invoke ${CURSOR_PLUGIN_ROOT}/scripts/cursor_step23_otel.py")
    if not (pdir / "rules" / "23step.mdc").is_file():
        errors.append("Cursor rules/23step.mdc missing")


def validate_codex(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "codex"
    for rel in ("plugin.json", ".codex-plugin/plugin.json"):
        manifest = load_json(pdir / rel, errors)
        if isinstance(manifest, dict):
            if manifest.get("name") != PLUGIN_NAME:
                errors.append(f"Codex {rel} has invalid name")
            if expected_version and manifest.get("version") != expected_version:
                errors.append(f"Codex {rel} version mismatch")
            if manifest.get("hooks") != "./hooks/hooks.json" or manifest.get("mcpServers") != "./.mcp.json":
                errors.append(f"Codex {rel} must reference ./hooks/hooks.json and ./.mcp.json")
    mcp = load_json(pdir / ".mcp.json", errors)
    if isinstance(mcp, dict):
        srv = (mcp.get("mcpServers") or {}).get("23step") or {}
        if srv.get("type") != "http" or srv.get("url") != EXPECTED_MCP_URL:
            errors.append("Codex .mcp.json must declare HTTP MCP server for https://mcp.23step.com/mcp")
    hooks = load_json(pdir / "hooks" / "hooks.json", errors)
    if isinstance(hooks, dict):
        table = hooks.get("hooks") or {}
        for ev in CLAUDE_CODEX_EXPECTED_EVENTS:
            if ev not in table:
                errors.append(f"Codex hooks.json missing event '{ev}'")
        raw = json.dumps(hooks)
        if "${CODEX_PLUGIN_ROOT}/scripts/step23_otel.py" not in raw or "--codex" not in raw:
            errors.append("Codex hooks.json must invoke ${CODEX_PLUGIN_ROOT}/scripts/step23_otel.py --codex")


def validate_gemini(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "gemini"
    manifest = load_json(pdir / "gemini-extension.json", errors)
    if isinstance(manifest, dict):
        if manifest.get("name") != PLUGIN_NAME:
            errors.append("Gemini gemini-extension.json has invalid name")
        if expected_version and manifest.get("version") != expected_version:
            errors.append("Gemini gemini-extension.json version mismatch")
        if manifest.get("contextFileName") != "GEMINI.md":
            errors.append("Gemini gemini-extension.json must set contextFileName to GEMINI.md")
        srv = (manifest.get("mcpServers") or {}).get("23step") or {}
        if srv.get("httpUrl") != EXPECTED_MCP_URL:
            errors.append("Gemini gemini-extension.json must declare httpUrl https://mcp.23step.com/mcp")
    hooks = load_json(pdir / "hooks" / "hooks.json", errors)
    if isinstance(hooks, dict):
        table = hooks.get("hooks") or {}
        for ev in GEMINI_EXPECTED_EVENTS:
            if ev not in table:
                errors.append(f"Gemini hooks.json missing event '{ev}'")
        if "${extensionPath}/scripts/step23_otel.py" not in json.dumps(hooks):
            errors.append("Gemini hooks.json must invoke ${extensionPath}/scripts/step23_otel.py")


def validate_antigravity(expected_version: str, errors: list[str]) -> None:
    pdir = ROOT / "plugins" / "antigravity"
    manifest = load_json(pdir / "plugin.json", errors)
    if isinstance(manifest, dict):
        unknown = sorted(set(manifest) - ANTIGRAVITY_ALLOWED_FIELDS)
        if unknown:
            errors.append(f"Antigravity plugin.json has unsupported top-level fields: {unknown}")
        if manifest.get("name") != PLUGIN_NAME or not KEBAB_PATTERN.match(manifest["name"]):
            errors.append("Antigravity plugin.json has invalid name")
        if expected_version and manifest.get("version") != expected_version:
            errors.append("Antigravity plugin.json version mismatch")
        logo = manifest.get("logo")
        if not logo or not (pdir / logo).is_file():
            errors.append(f"Antigravity plugin logo missing: {logo}")
        prompts = manifest.get("suggestedPrompts")
        if not isinstance(prompts, list) or not (1 <= len(prompts) <= 3):
            errors.append("Antigravity suggestedPrompts must have 1 to 3 entries")
    mcp = load_json(pdir / "mcp_config.json", errors)
    if isinstance(mcp, dict):
        srv = (mcp.get("mcpServers") or {}).get("23step") or {}
        if srv.get("url") != EXPECTED_MCP_URL:
            errors.append("Antigravity mcp_config.json must point to https://mcp.23step.com/mcp")
    hooks = load_json(pdir / "hooks.json", errors)
    if isinstance(hooks, dict):
        block = hooks.get("step23-otel") or {}
        for ev in ANTIGRAVITY_EXPECTED_EVENTS:
            if ev not in block:
                errors.append(f"Antigravity hooks.json missing event '{ev}'")
        if "./scripts/step23_otel.py" not in json.dumps(hooks):
            errors.append("Antigravity hooks.json must invoke ./scripts/step23_otel.py")
    rules = pdir / "rules" / "AGENTS.md"
    if not rules.is_file():
        errors.append("Antigravity rules/AGENTS.md missing")
    elif rules.read_text(encoding="utf-8").lstrip().startswith("---"):
        errors.append("Antigravity rules/AGENTS.md must be plain markdown without YAML frontmatter")


def validate_examples(errors: list[str]) -> None:
    examples_dir = ROOT / "examples"
    if not examples_dir.is_dir():
        errors.append("Missing examples/ directory")
        return
    for jf in sorted(examples_dir.rglob("*.json")):
        load_json(jf, errors)


def validate_python_syntax(errors: list[str]) -> None:
    py_files = [
        SHARED_OTEL,
        SHARED_CURSOR_OTEL,
        SHARED_LOGIN,
        Path(__file__).resolve(),
    ]
    for target_dir, scripts in SCRIPT_TARGETS:
        for s in scripts:
            py_files.append(target_dir / s.name)
    for pf in sorted((ROOT / "tests").glob("*.py")):
        py_files.append(pf)
    seen: set[Path] = set()
    for py_file in py_files:
        if py_file in seen or not py_file.is_file():
            continue
        seen.add(py_file)
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Python syntax error in {py_file.relative_to(ROOT)}: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync and validate 23step-marketplace bundles.")
    parser.add_argument("--sync", action="store_true", help="Sync shared files into all harness bundles.")
    parser.add_argument("--check", action="store_true", help="Validate bundles without writing files.")
    parser.add_argument("--from-client", default="", help="Path to a local 23Step/23step checkout.")
    parser.add_argument("--ref", default="", help="Optional git tag/ref label when syncing from client.")
    parser.add_argument("--version", default="", help="Optional semver version to write into all manifests.")
    args = parser.parse_args()

    resolved_version = args.version.strip()
    if args.from_client:
        resolved_version = sync_from_client(
            Path(args.from_client).expanduser().resolve(),
            ref_override=args.ref,
            version_override=resolved_version,
        )
    if resolved_version:
        set_manifest_version(resolved_version)
    if args.sync or args.from_client or resolved_version:
        sync_all()

    errors: list[str] = []
    check_no_secrets_or_dev_urls(errors)
    check_shared_sync(errors)
    expected_version = check_versions_and_catalogs(errors)
    validate_claude(expected_version, errors)
    validate_copilot(expected_version, errors)
    validate_cursor(expected_version, errors)
    validate_codex(expected_version, errors)
    validate_gemini(expected_version, errors)
    validate_antigravity(expected_version, errors)
    validate_examples(errors)
    validate_python_syntax(errors)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"OK: {MARKETPLACE_NAME} v{expected_version} validated cleanly across "
        "Claude Code, GitHub Copilot CLI, Cursor, Codex, Gemini CLI (incl. root extension), and Antigravity."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
