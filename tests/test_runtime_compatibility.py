"""Runtime identity contract tests; fake binaries never execute."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from runtime.assurance import native_host
from scripts import cek_lifecycle


ROOT = Path(__file__).resolve().parents[1]


class RuntimeCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.exe = self.root / "codex.exe"
        self.host = self.root / "codex-code-mode-host.exe"
        self.exe.write_bytes(b"synthetic CLI identity fixture")
        self.host.write_bytes(b"synthetic host identity fixture")
        self.cli_sha = hashlib.sha256(self.exe.read_bytes()).hexdigest()
        self.host_sha = hashlib.sha256(self.host.read_bytes()).hexdigest()

    def version(self, text="codex-cli 0.155.1", code=0):
        return subprocess.CompletedProcess([], code, text.encode(), b"")

    def test_documented_runtime_matches_native_and_installer_policy(self):
        self.assertEqual(cek_lifecycle.SUPPORTED_RUNTIME, "codex-cli 0.155.1")
        self.assertEqual(native_host.RUNTIME_VERSION, "0.155.1")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        install = (ROOT / "docs/install.md").read_text(encoding="utf-8")
        self.assertIn("0.173.0 Code Mode preflight", readme)
        self.assertIn("0.173.0 for managed plugin and reviewer operations", install)
        for text in (readme, install):
            for line in text.splitlines():
                if line.startswith("python scripts/cek_lifecycle.py "):
                    self.assertIn("--codex <runtime>/bin/codex.exe", line)
        current = json.loads((ROOT / "release_contracts/compatibility.json").read_text(encoding="utf-8"))["currentProductRuntime"]
        self.assertEqual(current["cliVersion"], native_host.RUNTIME_VERSION)
        self.assertEqual(native_host.HOSTS[current["cliSHA256"]], current["hostSHA256"])
        self.assertEqual(current["modelDrivenWorkflow"], "PASS")
        self.assertIn("One representative", current["scope"])
        self.assertIn("not a beta artifact rerun", current["scope"])
        for evidence in current["evidence"]:
            self.assertTrue((ROOT / evidence).is_file())
        self.assertIn(current["packageSHA256"], install)
        self.assertIn(current["packageUrl"], install)

    def test_identity_and_version_bind_before_real_host_probe(self):
        with patch.dict(native_host.HOSTS, {self.cli_sha: self.host_sha}, clear=True), \
             patch.object(native_host.subprocess, "run", return_value=self.version()) as version, \
             patch.object(native_host, "probe_host", return_value={"toolInvocation": "PASS"}) as probe:
            result = native_host.require_native_host(self.exe)
        self.assertEqual(result["runtimeVersion"], "0.155.1")
        self.assertEqual(result["runtimeSHA256"], self.cli_sha)
        self.assertEqual(version.call_args.args[0], [str(self.exe), "--version"])
        self.assertEqual(probe.call_args.kwargs["expected_sha256"], self.host_sha)
        self.assertNotIn("OPENAI_API_KEY", version.call_args.kwargs["env"])

    def test_version_disagreement_fails_before_host_execution(self):
        for banner, code in (("codex-cli 0.153.0", 0), ("codex-cli 0.155.1", 1), ("", 0)):
            with self.subTest(banner=banner, code=code), \
                 patch.dict(native_host.HOSTS, {self.cli_sha: self.host_sha}, clear=True), \
                 patch.object(native_host.subprocess, "run", return_value=self.version(banner, code)), \
                 patch.object(native_host, "probe_host") as probe:
                with self.assertRaises(native_host.NativeHostError):
                    native_host.require_native_host(self.exe)
                probe.assert_not_called()

    def test_unsupported_or_modified_binary_never_executes(self):
        with patch.dict(native_host.HOSTS, {}, clear=True), \
             patch.object(native_host.subprocess, "run") as version, \
             patch.object(native_host, "probe_host") as probe:
            with self.assertRaisesRegex(native_host.NativeHostError, "CODE_MODE_RUNTIME_UNSUPPORTED"):
                native_host.require_native_host(self.exe)
            version.assert_not_called()
            probe.assert_not_called()

    def test_modified_host_fails_without_starting_host(self):
        self.host.write_bytes(b"modified fixture host")
        with patch.dict(native_host.HOSTS, {self.cli_sha: self.host_sha}, clear=True), \
             patch.object(native_host.subprocess, "run", return_value=self.version()), \
             patch.object(native_host.subprocess, "Popen") as start:
            with self.assertRaisesRegex(native_host.NativeHostError, "CODE_MODE_HOST_DIGEST"):
                native_host.require_native_host(self.exe)
            start.assert_not_called()

    def test_missing_or_incomplete_package_fails_closed(self):
        self.host.unlink()
        with patch.object(native_host.subprocess, "run") as version:
            with self.assertRaisesRegex(native_host.NativeHostError, "CODE_MODE_HOST_MISSING"):
                native_host.require_native_host(self.exe)
            version.assert_not_called()

    def test_version_timeout_is_structured_and_blocks_host(self):
        with patch.dict(native_host.HOSTS, {self.cli_sha: self.host_sha}, clear=True), \
             patch.object(native_host.subprocess, "run", side_effect=subprocess.TimeoutExpired("fixture", 1)), \
             patch.object(native_host, "probe_host") as probe:
            with self.assertRaises(native_host.NativeHostError):
                native_host.require_native_host(self.exe)
            probe.assert_not_called()

    def test_cli_install_rejects_bad_identity_before_any_profile_write(self):
        (self.root / "project").mkdir()
        with patch("scripts.cek_lifecycle.require_complete_package"), \
             patch("scripts.cek_lifecycle.require_native_host", create=True,
                   side_effect=native_host.NativeHostError("CODE_MODE_RUNTIME_UNSUPPORTED")) as guard, \
             patch("scripts.cek_lifecycle.run_codex") as command:
            code = cek_lifecycle.main(["install", "--project", str(self.root / "project"),
                                      "--codex-home", str(self.root / "profile"), "--codex", str(self.exe)])
            self.assertEqual(code, 1)
            guard.assert_called_once()
            command.assert_not_called()
        self.assertFalse((self.root / "profile").exists())

    def test_complete_package_requires_every_approved_file(self):
        exe = self.root / "package/bin/codex.exe"
        expected = {}
        for name in native_host.PACKAGE_FILES:
            path = exe.parent.parent / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
            expected[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with patch.dict(native_host.PACKAGE_FILES, expected, clear=True):
            native_host.require_complete_package(exe)
            resource = exe.parent.parent / "codex-resources/codex-command-runner.exe"
            original = resource.read_bytes()
            resource.unlink()
            with self.assertRaises(native_host.NativeHostError):
                native_host.require_complete_package(exe)
            resource.write_bytes(original + b"altered")
            with self.assertRaisesRegex(native_host.NativeHostError, "PACKAGE_DIGEST"):
                native_host.require_complete_package(exe)

    def test_complete_package_does_not_read_entire_executable_into_memory(self):
        exe = self.root / "package/bin/codex.exe"
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"approved executable fixture")
        expected = hashlib.sha256(exe.read_bytes()).hexdigest()
        with patch.dict(native_host.PACKAGE_FILES, {"bin/codex.exe": expected}, clear=True), \
             patch.object(Path, "read_bytes", side_effect=AssertionError("whole-file read")):
            native_host.require_complete_package(exe)

    def test_managed_commands_execute_only_the_preflighted_path(self):
        profile = self.root / "profile"
        project = self.root / "project"
        profile.mkdir()
        project.mkdir()

        def verify_project(repo, project, home, run):
            run(["--version"], {"CODEX_HOME": str(home)})
            return {"status": "verified"}

        with patch.object(cek_lifecycle.shutil, "which", return_value=str(self.exe)), \
             patch.object(cek_lifecycle, "require_complete_package") as package, \
             patch.object(cek_lifecycle, "require_native_host") as host, \
             patch.object(cek_lifecycle, "run_codex") as command, \
             patch.object(cek_lifecycle, "verify", side_effect=verify_project), redirect_stdout(io.StringIO()):
            result = cek_lifecycle.main([
                "verify", "--project", str(project), "--codex-home", str(profile), "--codex", "codex",
            ])
        self.assertEqual(result, 0)
        package.assert_called_once_with(self.exe)
        host.assert_called_once_with(self.exe)
        command.assert_called_once_with(
            str(self.exe), ["--version"], {"CODEX_HOME": str(profile)},
            timeout_seconds=cek_lifecycle.DEFAULT_CODEX_TIMEOUT_SECONDS,
        )

    def test_incompatible_runtime_reports_how_to_find_the_approved_binary(self):
        error = io.StringIO()
        with patch.object(cek_lifecycle, "require_complete_package",
                          side_effect=native_host.NativeHostError("CODE_MODE_RUNTIME_PACKAGE_DIGEST")), \
             redirect_stderr(error):
            result = cek_lifecycle.main(["install", "--project", str(self.root), "--codex", str(self.exe)])
        self.assertEqual(result, 1)
        self.assertIn("CODE_MODE_RUNTIME_PACKAGE_DIGEST", error.getvalue())
        self.assertIn("--codex", error.getvalue())
        self.assertIn("docs/install.md", error.getvalue())

    def test_launcher_is_not_a_verified_native_package(self):
        with self.assertRaisesRegex(native_host.NativeHostError, "COMPLETE_PACKAGE_REQUIRED"):
            native_host.require_complete_package(self.root / "codex.cmd")

    def test_modern_layout_routes_only_to_grpc_after_verification(self):
        package = self.root / "current-package"
        hashes = {}
        for relative in native_host.MANAGED_PLUGIN_PACKAGE_FILES:
            path = package / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(relative.encode())
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        exe = package / "bin/codex.exe"
        with patch.dict(native_host.MANAGED_PLUGIN_PACKAGE_FILES, hashes, clear=True), \
             patch.object(native_host.subprocess, "run", return_value=self.version("codex-cli 0.173.0")) as invoke, \
             patch.object(native_host, "probe_grpc_host", return_value={"transport": "grpc+stdio://"}) as grpc, \
             patch.object(native_host, "probe_host") as legacy:
            self.assertEqual(cek_lifecycle.preflight_managed_runtime(exe), native_host.MANAGED_PLUGIN_VERSION)
            self.assertEqual(invoke.call_count, 0)
            result = native_host.require_native_host(exe)
            self.assertEqual(result["runtimeVersion"], "0.173.0")
            self.assertEqual(result["transport"], "grpc+stdio://")
            invoke.assert_called_once()
            grpc.assert_called_once()
            self.assertEqual(grpc.call_args.args, (exe.with_name("codex-code-mode-host.exe"),))
            self.assertEqual(grpc.call_args.kwargs["expected_sha256"], hashes["bin/codex-code-mode-host.exe"])
            legacy.assert_not_called()

            (package / "codex-package.json").write_bytes(b"changed manifest")
            with self.assertRaisesRegex(native_host.NativeHostError, "PACKAGE_DIGEST"):
                native_host.require_native_host(exe)
            invoke.assert_called_once()
            grpc.assert_called_once()

    def test_grpc_probe_uses_disposable_environment_and_checks_canary(self):
        node = self.root / ("node.exe" if native_host.os.name == "nt" else "node")
        node.touch()

        def run(command, **options):
            self.assertEqual(command[0], str(node))
            self.assertEqual(Path(command[1]).name, "native_host_grpc.cjs")
            self.assertEqual(len(command), 2)
            self.assertIs(options["stdin"], launch.return_value.stdout)
            self.assertIs(options["stdout"], launch.return_value.stdin)
            self.assertNotIn("NODE_OPTIONS", options["env"])
            self.assertNotIn("OPENAI_API_KEY", options["env"])
            cwd = options["cwd"]
            self.assertEqual(options["env"]["CODEX_HOME"], str(cwd / "unused-profile"))
            (cwd / "canary.txt").write_bytes(native_host.CANARY)
            return subprocess.CompletedProcess(command, 0, None, b"PASS\n")

        with patch.object(native_host.os, "get_exec_path", return_value=[str(self.root)]), \
             patch.dict(native_host.os.environ, {"NODE_OPTIONS": "hostile", "OPENAI_API_KEY": "fixture"}), \
             patch.object(native_host.subprocess, "Popen") as launch, \
             patch.object(native_host.subprocess, "run", side_effect=run):
            launch.return_value.wait.return_value = 0
            result = native_host.probe_grpc_host(self.host, expected_sha256=self.host_sha, timeout_seconds=5)
        self.assertEqual(launch.call_args.args[0], [str(self.host), "--listen", "grpc+stdio://"])
        self.assertNotIn("OPENAI_API_KEY", launch.call_args.kwargs["env"])
        launch.return_value.wait.assert_called_once()
        self.assertEqual(result["cleanShutdown"], "PASS")
        self.assertFalse(result["modelInvoked"])

    def test_grpc_probe_reports_timeout_without_accepting_evidence(self):
        node = self.root / ("node.exe" if native_host.os.name == "nt" else "node")
        node.touch()
        with patch.object(native_host.os, "get_exec_path", return_value=[str(self.root)]), \
             patch.object(native_host.subprocess, "Popen") as launch, \
             patch.object(native_host.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 5)):
            process = launch.return_value
            process.poll.return_value = None
            with self.assertRaisesRegex(native_host.NativeHostError, "CODE_MODE_HOST_TIMEOUT"):
                native_host.probe_grpc_host(self.host, expected_sha256=self.host_sha, timeout_seconds=5)
        process.stdin.close.assert_called_once_with()
        process.stdout.close.assert_called_once_with()
        process.kill.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=1)

    def test_grpc_probe_rejects_success_output_without_canary(self):
        node = self.root / ("node.exe" if native_host.os.name == "nt" else "node")
        node.touch()
        false_success = subprocess.CompletedProcess([], 0, None, b"PASS\n")
        with patch.object(native_host.os, "get_exec_path", return_value=[str(self.root)]), \
             patch.object(native_host.subprocess, "Popen") as launch, \
             patch.object(native_host.subprocess, "run", return_value=false_success), \
             self.assertRaisesRegex(native_host.NativeHostError, "CODE_MODE_HOST_ARTIFACT_FAILED"):
            launch.return_value.wait.return_value = 0
            native_host.probe_grpc_host(self.host, expected_sha256=self.host_sha, timeout_seconds=5)


if __name__ == "__main__":
    unittest.main()
