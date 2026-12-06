"""Hermetic tests for 23step-marketplace recorder hooks, OAuth 2.1 PKCE login, and manifests."""
from __future__ import annotations

import importlib.util
import io
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from mock_23step_server import Mock23StepMCPServer  # noqa: E402

LOGIN_PATH = ROOT / "shared" / "scripts" / "step23_login.py"
spec = importlib.util.spec_from_file_location("step23_login", LOGIN_PATH)
assert spec and spec.loader
step23_login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step23_login)


class MarketplaceRecorderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.token = "st_mock_recorder_0123456789abcdef0123456789"
        cls.server = Mock23StepMCPServer(cls.token)
        cls.server.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stop()

    def setUp(self) -> None:
        self.server.trace_batches.clear()
        self.server.recorded_runs.clear()
        self.server.finalized_runs.clear()

    def _hook_env(self, home_dir: str, *, with_key: bool = True) -> dict[str, str]:
        env = {
            **os.environ,
            "HOME": home_dir,
            "STEP23_OTEL_ENDPOINT": self.server.base_url,
            "STEP23_API": self.server.base_url,
            "STEP23_OTEL_TIMEOUT": "5",
            "STEP23_DISABLE_DAEMON": "1",
        }
        env.pop("STEP23_PAUSED", None)
        env.pop("STEP23_OTEL_KEY_FILE", None)
        env.pop("STEP23_TOKEN", None)
        if with_key:
            env["STEP23_OTEL_KEY"] = self.token
        else:
            env.pop("STEP23_OTEL_KEY", None)
        return env

    def test_sync_and_validate_check_passes(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "sync_and_validate.py"), "--check"],
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("23step-marketplace", proc.stdout)

    def test_resolve_endpoints_prod_dev_and_custom(self) -> None:
        self.assertEqual(
            step23_login.resolve_endpoints("", "", dev=False),
            ("https://api.23step.com", "https://app.23step.com"),
        )
        self.assertEqual(
            step23_login.resolve_endpoints("", "", dev=True),
            ("https://dev.23step.com", "https://dev.23step.com"),
        )
        self.assertEqual(
            step23_login.resolve_endpoints("https://selfhost.example.com/", "", dev=False),
            ("https://selfhost.example.com", "https://selfhost.example.com"),
        )
        self.assertEqual(step23_login.default_key_file("https://dev.23step.com").name, "23step-dev-key")
        self.assertEqual(step23_login.default_key_file("https://evil.example/?next=dev.23step.com").name, "23step-otel-key")

    def test_browser_login_pkce_writes_0600_and_status_succeeds(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            key_file = Path(td) / "nested" / "23step-otel-key"
            stderr_buf = io.StringIO()

            def open_fake(auth_url: str) -> None:
                def hit() -> None:
                    with urllib.request.urlopen(auth_url, timeout=10.0) as resp:
                        resp.read()

                threading.Thread(target=hit, daemon=True).start()

            res = step23_login.run_browser_login(
                api_base=self.server.base_url,
                auth_base=self.server.base_url,
                client_id="23step-recorder",
                scopes="runs:write",
                key_name="unit-test-recorder",
                key_file=key_file,
                timeout=10.0,
                open_browser=open_fake,
                stderr=stderr_buf,
            )
            self.assertEqual(res["api_key"], self.token)
            self.assertNotIn(self.token, stderr_buf.getvalue())
            self.assertEqual(key_file.read_text(encoding="utf-8").strip(), self.token)
            self.assertEqual(os.stat(key_file).st_mode & 0o777, 0o600)

            code, _ = step23_login.verify_telemetry_key(self.server.base_url, self.token)
            self.assertEqual(code, 200)

    def test_browser_login_rejects_state_mismatch(self) -> None:
        def tamper_state(auth_url: str) -> None:
            parsed = urllib.parse.urlparse(auth_url)
            cb = urllib.parse.parse_qs(parsed.query)["redirect_uri"][0]
            bad_cb = f"{cb}?code=stoc_fake&state=wrong-state"

            def hit() -> None:
                try:
                    with urllib.request.urlopen(bad_cb, timeout=5.0) as resp:
                        resp.read()
                except urllib.error.HTTPError as exc:
                    exc.close()
                except Exception:
                    pass

            threading.Thread(target=hit, daemon=True).start()

        with self.assertRaises(RuntimeError) as ctx:
            step23_login.run_browser_login(
                api_base=self.server.base_url,
                auth_base=self.server.base_url,
                timeout=5.0,
                open_browser=tamper_state,
                stderr=io.StringIO(),
            )
        self.assertIn("state mismatch", str(ctx.exception).lower())

    def test_hooks_fail_open_when_unauthenticated(self) -> None:
        claude_hook = ROOT / "plugins" / "claude" / "scripts" / "step23_otel.py"
        with tempfile.TemporaryDirectory() as home:
            payload = json.dumps(
                {
                    "hook_event_name": "UserPromptSubmit",
                    "session_id": f"unauth-{secrets.token_hex(6)}",
                    "prompt": "Should silently no-op without credentials",
                }
            )
            proc = subprocess.run(
                [sys.executable, "-B", str(claude_hook), "--claude"],
                input=payload,
                text=True,
                capture_output=True,
                env=self._hook_env(home, with_key=False),
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(len(self.server.trace_batches), 0)

    def test_cross_hook_dedup_between_plugin_and_repo_hooks(self) -> None:
        plugin_hook = ROOT / "plugins" / "claude" / "scripts" / "step23_otel.py"
        with tempfile.TemporaryDirectory() as td:
            repo_hook = Path(td) / ".agents" / "hooks" / "step23_otel.py"
            repo_hook.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(plugin_hook, repo_hook)

            sid = f"dedup-{secrets.token_hex(6)}"
            payload = json.dumps(
                {
                    "hook_event_name": "UserPromptSubmit",
                    "session_id": sid,
                    "prompt": "Ensure plugin and repo hooks never double-record",
                }
            )
            env = self._hook_env(td, with_key=True)
            p1 = subprocess.run(
                [sys.executable, "-B", str(plugin_hook), "--claude"],
                input=payload,
                text=True,
                capture_output=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            count_after_first = len(self.server.trace_batches)
            self.assertGreaterEqual(count_after_first, 1)

            p2 = subprocess.run(
                [sys.executable, "-B", str(repo_hook), "--claude"],
                input=payload,
                text=True,
                capture_output=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertEqual(
                len(self.server.trace_batches),
                count_after_first,
                "Expected cross-hook dedup to suppress duplicate trace upload",
            )

    def test_codex_gemini_and_antigravity_bundles_upload(self) -> None:
        cases = [
            (
                "codex",
                [str(ROOT / "plugins" / "codex" / "scripts" / "step23_otel.py"), "--codex"],
                {"hook_event_name": "UserPromptSubmit", "prompt": "Codex plugin smoke check"},
            ),
            (
                "gemini",
                [str(ROOT / "plugins" / "gemini" / "scripts" / "step23_otel.py")],
                {"hook_event_name": "BeforeAgent", "prompt": "Gemini plugin smoke check"},
            ),
            (
                "antigravity",
                [str(ROOT / "plugins" / "antigravity" / "scripts" / "step23_otel.py")],
                {"hook_event_name": "PreInvocation", "prompt": "Antigravity plugin smoke check"},
            ),
        ]
        for label, argv, base_payload in cases:
            with self.subTest(harness=label), tempfile.TemporaryDirectory() as home:
                before = len(self.server.trace_batches)
                payload = {**base_payload, "session_id": f"{label}-{secrets.token_hex(6)}"}
                proc = subprocess.run(
                    [sys.executable, "-B", *argv],
                    input=json.dumps(payload),
                    text=True,
                    capture_output=True,
                    env=self._hook_env(home, with_key=True),
                    timeout=20,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertGreater(len(self.server.trace_batches), before, f"{label} did not upload OTLP batch")

    def test_cursor_bundle_loads_sibling_agent_hook_and_uploads(self) -> None:
        cursor_hook = ROOT / "plugins" / "cursor" / "scripts" / "cursor_step23_otel.py"
        with tempfile.TemporaryDirectory() as home:
            payload = json.dumps(
                {
                    "hook_event_name": "beforeSubmitPrompt",
                    "conversation_id": f"cursor-{secrets.token_hex(6)}",
                    "prompt": "Cursor plugin sibling loader smoke check",
                }
            )
            proc = subprocess.run(
                [sys.executable, "-B", str(cursor_hook)],
                input=payload,
                text=True,
                capture_output=True,
                env=self._hook_env(home, with_key=True),
                timeout=20,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertGreaterEqual(len(self.server.trace_batches), 1)

    def test_copilot_bundle_lifecycle_uploads_normalized_spans(self) -> None:
        copilot_hook = ROOT / "plugins" / "copilot" / "scripts" / "step23_otel.py"
        with tempfile.TemporaryDirectory() as home:
            sid = f"copilot-{secrets.token_hex(6)}"
            env = {**self._hook_env(home, with_key=True), "STEP23_NO_WATCHER": "1"}

            def invoke(ev_name: str, body: dict) -> dict:
                proc = subprocess.run(
                    [sys.executable, "-B", str(copilot_hook), "--copilot", "--event", ev_name, "--no-step-link"],
                    input=json.dumps({"sessionId": sid, "cwd": home, **body}),
                    text=True,
                    capture_output=True,
                    env=env,
                    timeout=20,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return json.loads(proc.stdout.strip() or "{}")

            self.assertEqual(invoke("sessionStart", {"source": "cli"}), {})
            invoke("userPromptSubmitted", {"prompt": "Copilot CLI plugin smoke check"})
            self.assertEqual(
                invoke("preToolUse", {"toolName": "bash", "toolArgs": '{"command": "echo hi"}'}),
                {},
            )
            invoke(
                "postToolUse",
                {
                    "toolName": "bash",
                    "toolArgs": '{"command": "echo hi"}',
                    "toolResult": {"resultType": "failure", "textResultForLlm": "boom"},
                },
            )
            invoke("errorOccurred", {"error": {"name": "ToolError", "message": "failed"}})
            invoke("agentStop", {"stopReason": "complete"})

            spans = []
            for batch in self.server.trace_batches:
                for rs in batch.get("resourceSpans", []):
                    for ss in rs.get("scopeSpans", []):
                        spans.extend(ss.get("spans", []))
            seen_events = set()
            post_status = ""
            err_msg = ""
            for sp in spans:
                attrs = {kv["key"]: kv["value"].get("stringValue", "") for kv in sp.get("attributes", [])}
                self.assertEqual(attrs.get("gen_ai.client.name"), "copilot")
                ev = attrs.get("gen_ai.client.hook.event", "")
                seen_events.add(ev)
                if ev == "PostToolUse":
                    post_status = attrs.get("gen_ai.client.status", "")
                if ev == "ErrorOccurred":
                    err_msg = attrs.get("gen_ai.client.error", "")

            self.assertTrue({"UserPromptSubmit", "PreToolUse", "PostToolUse", "ErrorOccurred"}.issubset(seen_events), seen_events)
            self.assertEqual(post_status, "error")
            self.assertEqual(err_msg, "ToolError: failed")

    def test_real_copilot_cli_marketplace_install_and_mcp(self) -> None:
        copilot_bin = shutil.which("copilot")
        if not copilot_bin:
            if os.environ.get("STEP23_REQUIRE_COPILOT_CLI") == "1":
                self.fail("STEP23_REQUIRE_COPILOT_CLI=1 set, but `copilot` CLI is not in PATH")
            self.skipTest("copilot CLI not installed in PATH")

        expected_version = json.loads((ROOT / "shared" / "UPSTREAM.json").read_text(encoding="utf-8"))["version"]
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}

            def run_cp(*args: str) -> subprocess.CompletedProcess[str]:
                proc = subprocess.run(
                    [copilot_bin, *args],
                    text=True,
                    capture_output=True,
                    env=env,
                    timeout=30,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"copilot {' '.join(args)} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}",
                )
                return proc

            run_cp("plugin", "marketplace", "add", str(ROOT))
            browse = run_cp("plugin", "marketplace", "browse", "23step-marketplace")
            self.assertIn("23step-recorder", browse.stdout)

            inst = run_cp("plugin", "install", "23step-recorder@23step-marketplace")
            combined_inst = inst.stdout + "\n" + inst.stderr
            self.assertIn("Installed 4 skills", combined_inst)
            self.assertNotIn("Skipped MCP server", combined_inst)
            self.assertNotIn("unknown transport", combined_inst)

            listed = json.loads(run_cp("plugin", "list", "--json").stdout)
            entry = next((p for p in listed if p.get("name") == "23step-recorder"), None)
            self.assertIsNotNone(entry, listed)
            assert entry is not None
            self.assertTrue(entry.get("enabled"), entry)
            self.assertEqual(entry.get("marketplace"), "23step-marketplace")
            self.assertEqual(entry.get("version"), expected_version)
            self.assertEqual(Path(entry["rootPath"]).resolve(), (ROOT / "plugins" / "copilot").resolve())

            mcp_get = run_cp("mcp", "get", "23step")
            combined_mcp = mcp_get.stdout + "\n" + mcp_get.stderr
            self.assertNotIn("Skipped MCP server", combined_mcp)
            self.assertIn("Status: Enabled", mcp_get.stdout)
            self.assertIn("URL: https://mcp.23step.com/mcp", mcp_get.stdout)
            self.assertIn("Source: Plugin", mcp_get.stdout)
            self.assertIn("Tools: * (all)", mcp_get.stdout)

            run_cp("plugin", "uninstall", "23step-recorder@23step-marketplace")

    def test_windows_registry_example_contains_valid_json(self) -> None:
        reg_text = (ROOT / "examples" / "claude" / "windows-policy.reg").read_text(encoding="utf-8")
        line = next(ln for ln in reg_text.splitlines() if ln.startswith('"Settings"='))
        raw_escaped = line.split("=", 1)[1].strip()
        unescaped = json.loads(raw_escaped)
        parsed = json.loads(unescaped)
        self.assertIn("23step-marketplace", parsed["extraKnownMarketplaces"])
        self.assertTrue(parsed["enabledPlugins"]["23step-recorder@23step-marketplace"])


if __name__ == "__main__":
    unittest.main()
