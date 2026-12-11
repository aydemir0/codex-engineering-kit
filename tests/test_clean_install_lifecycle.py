from __future__ import annotations

import json
import os
import shutil
import stat
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from pathlib import Path

from scripts import cek_lifecycle
from scripts.cek_lifecycle import LifecycleError, install, main, uninstall, update, verify, verify_clean


class FakeCodex:
    def __init__(self, *, version: str = "codex-cli 0.155.1", marketplace_root: str | None = None):
        self.version = version
        self.marketplace_root = marketplace_root
        self.plugin_installed = False
        self.plugin_version = "1.0.0"
        self.plugin_marketplace_name = "codex-engineering-kit-dev"
        self.marketplace_remove_leaves_entry = False
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str], env: dict[str, str]) -> dict[str, object]:
        self.calls.append(args)
        if args == ["--version"]:
            return {"returncode": 0, "stdout": self.version, "stderr": ""}
        if args == ["plugin", "marketplace", "list", "--json"]:
            marketplaces = (
                [{"name": "codex-engineering-kit-dev", "root": self.marketplace_root}]
                if self.marketplace_root is not None
                else []
            )
            return {"returncode": 0, "stdout": json.dumps({"marketplaces": marketplaces}), "stderr": ""}
        if len(args) == 5 and args[:3] == ["plugin", "marketplace", "add"] and args[-1] == "--json":
            self.marketplace_root = args[3]
            return {
                "returncode": 0,
                "stdout": json.dumps({"marketplaceName": "codex-engineering-kit-dev"}),
                "stderr": "",
            }
        if args == ["plugin", "marketplace", "remove", "codex-engineering-kit-dev", "--json"]:
            if not self.marketplace_remove_leaves_entry:
                self.marketplace_root = None
            return {"returncode": 0, "stdout": "{}", "stderr": ""}
        if args == ["plugin", "list", "--json"]:
            installed = []
            if self.plugin_installed:
                installed.append(
                    {
                        "name": "codex-engineering-kit",
                        "marketplaceName": self.plugin_marketplace_name,
                        "version": self.plugin_version,
                        "installed": True,
                        "enabled": True,
                    }
                )
            return {
                "returncode": 0,
                "stdout": json.dumps({"installed": installed, "available": []}),
                "stderr": "",
            }
        if args == ["plugin", "add", "codex-engineering-kit@codex-engineering-kit-dev", "--json"]:
            self.plugin_installed = True
            installed_path = (
                Path(env["CODEX_HOME"])
                / "plugins"
                / "cache"
                / "codex-engineering-kit-dev"
                / "codex-engineering-kit"
                / self.plugin_version
            )
            if installed_path.exists():
                shutil.rmtree(installed_path)
            shutil.copytree(Path(self.marketplace_root), installed_path)
            return {
                "returncode": 0,
                "stdout": json.dumps(
                    {
                        "name": "codex-engineering-kit",
                        "marketplaceName": "codex-engineering-kit-dev",
                        "version": self.plugin_version,
                        "installedPath": str(installed_path),
                    }
                ),
                "stderr": "",
            }
        if args == ["plugin", "remove", "codex-engineering-kit@codex-engineering-kit-dev", "--json"]:
            self.plugin_installed = False
            return {"returncode": 0, "stdout": "{}", "stderr": ""}
        return {"returncode": 2, "stdout": "", "stderr": f"unexpected command: {args}"}


class CleanInstallLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="cek-clean-install-test-")
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.project = self.root / "project"
        self.home = self.root / "codex-home"
        (self.repo / ".codex-plugin").mkdir(parents=True)
        (self.repo / ".agents" / "plugins").mkdir(parents=True)
        (self.repo / ".codex" / "agents").mkdir(parents=True)
        (self.repo / "hooks").mkdir()
        (self.repo / "skills" / "example").mkdir(parents=True)
        self.project.mkdir()
        self._write_source("1.0.0", "reviewer-v1")

    def test_source_profile_overlap_fails_before_native_commands_or_writes(self) -> None:
        sentinel = self.root / "foreign-owner.txt"
        sentinel.write_bytes(b"preserve foreign state")
        for action in (install, verify, update, uninstall, verify_clean):
            for home in (self.repo, self.repo / "nested-profile", self.repo.parent):
                with self.subTest(action=action.__name__, home=home.name):
                    native = Mock()
                    with self.assertRaisesRegex(LifecycleError, "CEK_SOURCE_PROFILE_OVERLAP"):
                        action(self.repo, self.project, home, native)
                    native.assert_not_called()
                    self.assertEqual(sentinel.read_bytes(), b"preserve foreign state")
                    self.assertFalse((self.repo / "nested-profile").exists())
                    self.assertFalse((self.project / ".codex").exists())

    def test_preflight_rejects_reparse_metadata_before_native_commands(self) -> None:
        root = self.root.resolve()
        boundaries = (root / "project" / ".codex", root / "codex-home" / "plugins" / "cache")
        original_lstat = Path.lstat
        for boundary in boundaries:
            with self.subTest(boundary=boundary.name):
                def lstat(path, *args, **kwargs):
                    if path == boundary:
                        return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)
                    return original_lstat(path, *args, **kwargs)

                native = Mock()
                with patch.object(Path, "lstat", lstat), patch.object(
                    stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, create=True
                ):
                    with self.assertRaisesRegex(LifecycleError, "unsafe reparse/symlink boundary"):
                        install(self.repo, self.project, self.home, native)
                native.assert_not_called()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write_source(self, version: str, reviewer: str) -> None:
        (self.repo / ".codex-plugin" / "plugin.json").write_text(
            json.dumps({"name": "codex-engineering-kit", "version": version}),
            encoding="utf-8",
        )
        (self.repo / ".agents" / "plugins" / "marketplace.json").write_text(
            json.dumps(
                {
                    "name": "codex-engineering-kit-dev",
                    "plugins": [
                        {
                            "name": "codex-engineering-kit",
                            "source": {"source": "local", "path": "."},
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        (self.repo / ".codex" / "agents" / "reviewer.toml").write_text(
            reviewer,
            encoding="utf-8",
        )
        (self.repo / "hooks" / "hooks.json").write_text('{"hooks": {}}', encoding="utf-8")
        for relative in ("hooks/scripts/hook_dispatch.py", "runtime/state.py"):
            asset = self.repo / relative
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_text("# Hook runtime fixture\n", encoding="utf-8")
        (self.repo / "skills" / "example" / "SKILL.md").write_text("example", encoding="utf-8")

    def test_clean_install_update_uninstall_and_reinstall(self) -> None:
        codex = FakeCodex()
        project_sentinel = self.project / "user-owned.txt"
        home_sentinel = self.home / "user-owned.txt"
        project_sentinel.write_text("keep project", encoding="utf-8")
        self.home.mkdir()
        home_sentinel.write_text("keep home", encoding="utf-8")

        installed = install(self.repo, self.project, self.home, codex)
        self.assertEqual(installed["status"], "installed")
        self.assertEqual(
            (self.project / ".codex" / "agents" / "reviewer.toml").read_text(encoding="utf-8"),
            "reviewer-v1",
        )
        self.assertEqual(verify(self.repo, self.project, self.home, codex)["status"], "verified")

        self._write_source("1.0.1", "reviewer-v2")
        codex.plugin_version = "1.0.1"
        updated = update(self.repo, self.project, self.home, codex)
        self.assertEqual(updated["fromVersion"], "1.0.0")
        self.assertEqual(updated["toVersion"], "1.0.1")
        self.assertEqual(verify(self.repo, self.project, self.home, codex)["status"], "verified")

        removed = uninstall(self.repo, self.project, self.home, codex)
        self.assertEqual(removed["status"], "uninstalled")
        self.assertEqual(verify_clean(self.repo, self.project, self.home, codex)["status"], "clean")
        self.assertTrue(project_sentinel.is_file())
        self.assertTrue(home_sentinel.is_file())
        self.assertFalse((self.project / ".codex" / "agents" / "reviewer.toml").exists())

        self.assertEqual(install(self.repo, self.project, self.home, codex)["status"], "installed")
        self.assertEqual(verify(self.repo, self.project, self.home, codex)["status"], "verified")

    def test_install_refuses_unowned_reviewer_before_cli_mutation(self) -> None:
        target = self.project / ".codex" / "agents" / "reviewer.toml"
        target.parent.mkdir(parents=True)
        target.write_text("user-owned", encoding="utf-8")
        codex = FakeCodex()

        with self.assertRaisesRegex(LifecycleError, "unowned project-local reviewer"):
            install(self.repo, self.project, self.home, codex)

        self.assertEqual(codex.calls, [["--version"]])
        self.assertEqual(target.read_text(encoding="utf-8"), "user-owned")

    @unittest.skipUnless(os.name == "nt", "Windows plugin cache uses Windows file attributes")
    def test_windows_install_requires_source_without_git_directory(self) -> None:
        (self.repo / ".git").mkdir()
        native = Mock()

        with self.assertRaisesRegex(LifecycleError, "CEK_WINDOWS_SOURCE_EXPORT_REQUIRED"):
            install(self.repo, self.project, self.home, native)

        native.assert_not_called()
        self.assertFalse(self.home.exists())
        self.assertFalse((self.project / cek_lifecycle.PROJECT_STATE).exists())

    def test_verify_rejects_changed_hook_manifest_and_runtime_files(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        installed_path = (
            self.home
            / "plugins"
            / "cache"
            / "codex-engineering-kit-dev"
            / "codex-engineering-kit"
            / "1.0.0"
        )
        for relative in ("hooks/hooks.json", "hooks/scripts/hook_dispatch.py", "runtime/state.py"):
            with self.subTest(asset=relative):
                asset = installed_path / relative
                original = asset.read_bytes()
                asset.write_bytes(b"changed fixture")
                with self.assertRaisesRegex(LifecycleError, "packaged plugin asset"):
                    verify(self.repo, self.project, self.home, codex)
                asset.write_bytes(original)

    def test_install_requires_hook_runtime_before_registering_plugin(self) -> None:
        (self.repo / "runtime" / "state.py").unlink()
        codex = FakeCodex()
        with self.assertRaisesRegex(LifecycleError, "runtime/state.py"):
            install(self.repo, self.project, self.home, codex)
        self.assertFalse(codex.plugin_installed)
        self.assertIsNone(codex.marketplace_root)

    def test_documented_cli_dispatches_install(self) -> None:
        codex = FakeCodex()
        with patch("scripts.cek_lifecycle.require_complete_package"), patch("scripts.cek_lifecycle.require_native_host", return_value={}), patch(
            "scripts.cek_lifecycle.run_codex",
            side_effect=lambda _executable, args, env, timeout_seconds=120: codex(args, env),
        ):
            exit_code = main(
                [
                    "install",
                    "--repo",
                    str(self.repo),
                    "--project",
                    str(self.project),
                    "--codex-home",
                    str(self.home),
                    "--codex",
                    "fake-codex",
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertTrue((self.project / ".codex" / "agents" / "reviewer.toml").is_file())

    def test_update_refuses_modified_owned_reviewer(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        target = self.project / ".codex" / "agents" / "reviewer.toml"
        target.write_text("user change", encoding="utf-8")
        before = list(codex.calls)

        with self.assertRaisesRegex(LifecycleError, "modified project-local reviewer"):
            update(self.repo, self.project, self.home, codex)

        self.assertEqual(codex.calls, before + [["--version"]])
        self.assertEqual(target.read_text(encoding="utf-8"), "user change")

    def test_update_resumes_after_interrupted_manifest_write(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        self._write_source("1.0.1", "reviewer-v2")
        codex.plugin_version = "1.0.1"
        save = cek_lifecycle._atomic_json

        def save_until_profile_manifest(path, payload):
            if path.name == cek_lifecycle.GLOBAL_STATE_NAME:
                raise OSError("fixture interrupted profile manifest write")
            save(path, payload)

        with patch.object(cek_lifecycle, "_atomic_json", save_until_profile_manifest):
            with self.assertRaisesRegex(OSError, "fixture interrupted"):
                update(self.repo, self.project, self.home, codex)

        with self.assertRaisesRegex(LifecycleError, "CEK_UPDATE_PENDING"):
            verify(self.repo, self.project, self.home, codex)
        with self.assertRaisesRegex(LifecycleError, "CEK_UPDATE_PENDING"):
            uninstall(self.repo, self.project, self.home, codex)

        self.assertEqual(
            update(self.repo, self.project, self.home, codex),
            {"status": "updated", "fromVersion": "1.0.0", "toVersion": "1.0.1"},
        )
        self.assertEqual(verify(self.repo, self.project, self.home, codex)["status"], "verified")
        self.assertFalse((self.home / cek_lifecycle.UPDATE_INTENT).exists())

    def test_profile_lock_refuses_a_second_managed_operation(self) -> None:
        codex = FakeCodex()
        self.home.mkdir()
        with cek_lifecycle._profile_lock(self.home):
            with self.assertRaisesRegex(LifecycleError, "CEK_PROFILE_BUSY"):
                install(self.repo, self.project, self.home, codex)
        self.assertEqual(codex.calls, [])
        self.assertEqual(install(self.repo, self.project, self.home, codex)["status"], "installed")

    def test_update_refuses_same_name_plugin_from_another_marketplace(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        codex.plugin_marketplace_name = "other-marketplace"
        before = list(codex.calls)

        with self.assertRaisesRegex(LifecycleError, "different marketplace"):
            update(self.repo, self.project, self.home, codex)

        self.assertEqual(codex.calls, before + [["--version"], ["plugin", "marketplace", "list", "--json"], ["plugin", "list", "--json"]])

    def test_uninstall_preserves_modified_reviewer_and_unrelated_files(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        target = self.project / ".codex" / "agents" / "reviewer.toml"
        target.write_text("user change", encoding="utf-8")
        unrelated = self.project / ".codex" / "agents" / "user-agent.toml"
        unrelated.write_text("keep", encoding="utf-8")

        result = uninstall(self.repo, self.project, self.home, codex)

        self.assertEqual(result["preserved"], [".codex/agents/reviewer.toml"])
        self.assertEqual(target.read_text(encoding="utf-8"), "user change")
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep")
        self.assertFalse((self.project / ".codex" / "codex-engineering-kit.install.json").exists())

    def test_preexisting_marketplace_survives_managed_uninstall(self) -> None:
        codex = FakeCodex(marketplace_root=str(self.repo.resolve()))

        install(self.repo, self.project, self.home, codex)
        uninstall(self.repo, self.project, self.home, codex)

        self.assertEqual(codex.marketplace_root, str(self.repo.resolve()))
        self.assertNotIn(
            ["plugin", "marketplace", "remove", "codex-engineering-kit-dev", "--json"],
            codex.calls,
        )

    def test_uninstall_refuses_marketplace_rebinding_before_mutation(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        codex.marketplace_root = str((self.root / "different-repo").resolve())
        before = list(codex.calls)

        with self.assertRaisesRegex(LifecycleError, "different local root"):
            uninstall(self.repo, self.project, self.home, codex)

        self.assertEqual(codex.calls, before + [["--version"], ["plugin", "marketplace", "list", "--json"]])
        self.assertTrue((self.home / "codex-engineering-kit.install.json").is_file())

    def test_verify_clean_refuses_a_surviving_cek_marketplace(self) -> None:
        codex = FakeCodex()
        install(self.repo, self.project, self.home, codex)
        codex.marketplace_remove_leaves_entry = True

        with self.assertRaisesRegex(LifecycleError, "marketplace removal was not confirmed"):
            uninstall(self.repo, self.project, self.home, codex)

        with self.assertRaisesRegex(LifecycleError, "managed lifecycle state remains"):
            verify_clean(self.repo, self.project, self.home, codex)

    def test_install_refuses_marketplace_name_bound_to_another_checkout(self) -> None:
        codex = FakeCodex(marketplace_root=str((self.root / "different-repo").resolve()))

        with self.assertRaisesRegex(LifecycleError, "different local root"):
            install(self.repo, self.project, self.home, codex)

        self.assertFalse(codex.plugin_installed)
        self.assertFalse((self.project / ".codex").exists())

    def test_unsupported_cli_fails_before_any_write(self) -> None:
        codex = FakeCodex(version="codex-cli 0.154.0")

        with self.assertRaisesRegex(LifecycleError, "requires Codex CLI 0.155.1"):
            install(self.repo, self.project, self.home, codex)

        self.assertFalse(self.home.exists())
        self.assertFalse((self.project / ".codex").exists())
        self.assertEqual(codex.calls, [["--version"]])


if __name__ == "__main__":
    unittest.main()
