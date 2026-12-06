#!/usr/bin/env bash
# Refresh bundled step23_otel.py and cursor_step23_otel.py from a tagged release
# (or branch) of https://github.com/23Step/23step, sync all 5 harness plugin
# bundles, validate manifests, and run the local test suite.
#
# Usage:
#   scripts/sync-from-client.sh [git-ref] [semver-override]
#
# Examples:
#   scripts/sync-from-client.sh v0.4.4
#   scripts/sync-from-client.sh main 0.4.5-rc.1
set -euo pipefail

REF="${1:-main}"
VERSION_OVERRIDE="${2:-}"
UPSTREAM_URL="${STEP23_CLIENT_REPO:-https://github.com/23Step/23step.git}"

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "${SCRIPT_DIR}/.." && pwd)

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/23step-client-sync.XXXXXX")
cleanup() { rm -rf "${TMP_DIR}"; }
trap cleanup EXIT

echo "==> Cloning ${UPSTREAM_URL} (${REF})..."
git clone --depth 1 --branch "${REF}" "${UPSTREAM_URL}" "${TMP_DIR}/client"

ARGS=(--from-client "${TMP_DIR}/client" --ref "${REF}" --sync)
if [[ -n "${VERSION_OVERRIDE}" ]]; then
  ARGS+=(--version "${VERSION_OVERRIDE}")
fi

echo "==> Syncing & validating plugin bundles..."
PYTHONDONTWRITEBYTECODE=1 python3 -B "${REPO_ROOT}/scripts/sync_and_validate.py" "${ARGS[@]}"

echo "==> Running unit tests..."
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s "${REPO_ROOT}/tests" -v

echo "==> Done. Review 'git status' / 'git diff' and commit when ready."
