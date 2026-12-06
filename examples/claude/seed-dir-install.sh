#!/usr/bin/env bash
# Build a read-only CLAUDE_CODE_PLUGIN_SEED_DIR containing 23step-recorder so
# Claude Code loads the plugin in place at startup without runtime cloning or
# Git credentials. Ideal for MDM laptops, air-gapped fleets, devcontainers,
# and headless CI (`claude -p`).
#
# Requires `claude` CLI on PATH (so Claude Code itself generates the exact
# current schema of known_marketplaces.json and installed_plugins.json).
#
# Usage:
#   sudo ./seed-dir-install.sh [source-repo-or-path] [seed-dest-dir]
#
# Examples:
#   sudo ./seed-dir-install.sh 23Step/23step-marketplace /opt/23step/claude-seed
#   sudo ./seed-dir-install.sh /path/to/local/23step-marketplace /opt/23step/claude-seed
set -euo pipefail

SOURCE="${1:-23Step/23step-marketplace}"
SEED_DIR="${2:-/opt/23step/claude-seed}"
PLUGIN_REF="23step-recorder@23step-marketplace"

if ! command -v claude >/dev/null 2>&1; then
  echo "ERROR: 'claude' CLI must be on PATH to stage a seed directory." >&2
  exit 1
fi

STAGE_DIR=$(mktemp -d "${TMPDIR:-/tmp}/23step-claude-seed.XXXXXX")
cleanup() { rm -rf "${STAGE_DIR}"; }
trap cleanup EXIT

echo "==> Staging marketplace (${SOURCE}) into temporary CLAUDE_CONFIG_DIR..."
CLAUDE_CONFIG_DIR="${STAGE_DIR}" claude plugin marketplace add "${SOURCE}"

echo "==> Installing ${PLUGIN_REF} into staged plugins cache..."
CLAUDE_CONFIG_DIR="${STAGE_DIR}" claude plugin install "${PLUGIN_REF}" --scope user

if [[ ! -d "${STAGE_DIR}/plugins" ]]; then
  echo "ERROR: expected ${STAGE_DIR}/plugins after install." >&2
  exit 1
fi

PARENT_DIR=$(dirname "${SEED_DIR}")
NEXT_DIR="${SEED_DIR}.next.$$"
PREV_DIR="${SEED_DIR}.prev.$$"

mkdir -p "${PARENT_DIR}"
rm -rf "${NEXT_DIR}" "${PREV_DIR}"
cp -R "${STAGE_DIR}/plugins" "${NEXT_DIR}"
chmod -R u+rwX,go+rX,go-w "${NEXT_DIR}"

if [[ -d "${SEED_DIR}" ]]; then
  mv "${SEED_DIR}" "${PREV_DIR}"
fi
mv "${NEXT_DIR}" "${SEED_DIR}"
rm -rf "${PREV_DIR}"

echo "==> Installed read-only plugin seed dir at ${SEED_DIR}"
cat <<EOF

Next steps:
  1. Export CLAUDE_CODE_PLUGIN_SEED_DIR="${SEED_DIR}" in your system/MDM/container environment
     (e.g. /etc/profile.d/23step.sh, launchd plist, or Dockerfile ENV).
  2. Deploy examples/claude/managed-settings-seed.json to:
       - macOS: /Library/Application Support/ClaudeCode/managed-settings.json
       - Linux: /etc/claude-code/managed-settings.json
  3. Have developers run '23step login' (or inject STEP23_OTEL_KEY via managed env).
EOF
