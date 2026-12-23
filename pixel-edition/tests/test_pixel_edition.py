#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests for AndariumX Pixel Edition v0.1."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PIXEL_EDITION_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PIXEL_EDITION_DIR.parent
DEFAULT_PROFILE = REPO_ROOT / "profiles" / "pixel-10-pro.json"
DEFAULT_MODULE_DIR = PIXEL_EDITION_DIR / "magisk-module"

if str(PIXEL_EDITION_DIR) not in sys.path:
    sys.path.insert(0, str(PIXEL_EDITION_DIR))

import validate_pixel_edition as vpe  # noqa: E402


class PixelEditionValidationTests(unittest.TestCase):
    def _copy_fixture(self, tmp_dir: Path) -> tuple[Path, Path]:
        profile_copy = tmp_dir / "pixel-10-pro.json"
        module_copy = tmp_dir / "magisk-module"
        shutil.copy2(DEFAULT_PROFILE, profile_copy)
        shutil.copytree(DEFAULT_MODULE_DIR, module_copy)
        return profile_copy, module_copy

    def _append_system_prop(self, module_dir: Path, line: str) -> None:
        prop_path = module_dir / "system.prop"
        content = prop_path.read_text(encoding="utf-8")
        prop_path.write_text(content + line + "\n", encoding="utf-8", newline="\n")

    def test_repo_profile_and_module_are_valid(self) -> None:
        errors = vpe.validate_all(DEFAULT_PROFILE, DEFAULT_MODULE_DIR)
        self.assertEqual(errors, [])

        profile = json.loads(DEFAULT_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["schemaVersion"], 1)
        self.assertEqual(profile["profileVersion"], "0.1.0")
        self.assertEqual(
            set(profile["safeSystemProperties"].keys()),
            {
                "ro.product.manufacturer",
                "ro.product.brand",
                "ro.product.model",
                "ro.product.marketname",
                "ro.andariumx.edition",
                "ro.andariumx.version",
                "ro.andariumx.reference_model",
                "ro.andariumx.reference_soc",
                "ro.andariumx.virtual",
            },
        )

    def test_rejects_protected_and_forbidden_properties(self) -> None:
        bad_cases = [
            ("ro.hardware.egl", "adreno", "protected prefix 'ro.hardware.'"),
            ("androidboot.selinux", "permissive", "protected prefix 'androidboot.'"),
            ("ro.serialno", "12345", "protectedPropertyKeys"),
            ("ro.boot.verifiedbootstate", "green", "protected prefix 'ro.boot.'"),
            ("ro.vendor.mesa", "x", "protected prefix 'ro.vendor.'"),
            ("ro.build.fingerprint", "fake", "protectedPropertyKeys"),
            ("ro.andariumx.note", "custom_keybox_blob", "forbidden pattern 'keybox'"),
        ]
        for key, value, expected_fragment in bad_cases:
            with self.subTest(key=key):
                with tempfile.TemporaryDirectory() as tmp:
                    profile_path, module_dir = self._copy_fixture(Path(tmp))
                    self._append_system_prop(module_dir, f"{key}={value}")
                    errors = vpe.validate_all(profile_path, module_dir)
                    self.assertTrue(errors, f"expected rejection for {key}={value}")
                    self.assertTrue(
                        any(expected_fragment in err for err in errors),
                        f"expected '{expected_fragment}' in {errors}",
                    )

    def test_rejects_verifiedbootstate_pattern_on_non_protected_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile_path, module_dir = self._copy_fixture(Path(tmp))
            self._append_system_prop(
                module_dir, "ro.andariumx.note=verifiedbootstate=green"
            )
            errors = vpe.validate_all(profile_path, module_dir)
            self.assertTrue(
                any("verifiedbootstate.*green" in err for err in errors),
                f"expected verifiedbootstate pattern error in {errors}",
            )

    def test_rejects_forbidden_profile_property(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile_path, module_dir = self._copy_fixture(Path(tmp))
            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            profile["safeSystemProperties"]["ro.hardware.egl"] = "adreno"
            profile_path.write_text(
                json.dumps(profile, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
            errors = vpe.validate_all(profile_path, module_dir)
            self.assertTrue(
                any("ro.hardware." in err for err in errors),
                f"expected protected prefix error in {errors}",
            )

    def test_rejects_keybox_and_setenforce_in_shell_script(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile_path, module_dir = self._copy_fixture(Path(tmp))
            script = module_dir / "post-fs-data.sh"
            content = script.read_text(encoding="utf-8")
            script.write_text(
                content + "setenforce 0\necho keybox > /dev/null\n",
                encoding="utf-8",
                newline="\n",
            )
            errors = vpe.validate_all(profile_path, module_dir)
            self.assertTrue(
                any("setenforce 0" in err for err in errors),
                f"expected setenforce error in {errors}",
            )
            self.assertTrue(
                any("keybox" in err for err in errors),
                f"expected keybox error in {errors}",
            )

    def test_rejects_profile_and_system_prop_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile_path, module_dir = self._copy_fixture(Path(tmp))
            prop_path = module_dir / "system.prop"
            content = prop_path.read_text(encoding="utf-8").replace(
                "ro.product.model=Pixel 10 Pro",
                "ro.product.model=Pixel 9 Pro",
            )
            prop_path.write_text(content, encoding="utf-8", newline="\n")
            errors = vpe.validate_all(profile_path, module_dir)
            self.assertTrue(
                any("value mismatch for 'ro.product.model'" in err for err in errors),
                f"expected mismatch error in {errors}",
            )

    def test_deterministic_zip_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            zip_a = tmp_path / "out-a" / "pixel-edition-v0.1.0.zip"
            zip_b = tmp_path / "out-b" / "pixel-edition-v0.1.0.zip"

            sha_a, size_a = vpe.build_deterministic_zip(DEFAULT_MODULE_DIR, zip_a)
            sha_b, size_b = vpe.build_deterministic_zip(DEFAULT_MODULE_DIR, zip_b)

            self.assertEqual(sha_a, sha_b)
            self.assertEqual(size_a, size_b)
            self.assertEqual(zip_a.read_bytes(), zip_b.read_bytes())

            sidecar_a = zip_a.with_name(f"{zip_a.name}.sha256")
            self.assertTrue(sidecar_a.is_file())
            self.assertEqual(
                sidecar_a.read_text(encoding="utf-8"),
                f"{sha_a}  {zip_a.name}\n",
            )

            with zipfile.ZipFile(zip_a, "r") as zf:
                names = zf.namelist()
                self.assertEqual(names, sorted(names))
                self.assertIn("MANIFEST.sha256", names)
                manifest_lines = [
                    line
                    for line in zf.read("MANIFEST.sha256").decode("utf-8").splitlines()
                    if line
                ]
                manifest_entries = {}
                for line in manifest_lines:
                    digest, rel = line.split("  ", 1)
                    manifest_entries[rel] = digest

                expected_files = sorted(n for n in names if n != "MANIFEST.sha256")
                self.assertEqual(sorted(manifest_entries.keys()), expected_files)
                for rel in expected_files:
                    actual_digest = hashlib.sha256(zf.read(rel)).hexdigest()
                    self.assertEqual(manifest_entries[rel], actual_digest)
                    info = zf.getinfo(rel)
                    self.assertEqual(info.date_time, vpe.FIXED_ZIP_TIMESTAMP)
                    mode = stat.S_IMODE(info.external_attr >> 16)
                    if rel.endswith(".sh") or rel.startswith("bin/"):
                        self.assertEqual(mode, 0o755, f"expected 0755 for {rel}")
                    else:
                        self.assertEqual(mode, 0o644, f"expected 0644 for {rel}")

    def test_bootloop_guard_static_and_runtime(self) -> None:
        post_fs = (DEFAULT_MODULE_DIR / "post-fs-data.sh").read_text(encoding="utf-8")
        service = (DEFAULT_MODULE_DIR / "service.sh").read_text(encoding="utf-8")
        uninstall = (DEFAULT_MODULE_DIR / "uninstall.sh").read_text(encoding="utf-8")

        for token in (
            "ANDARIUMX_STATE_DIR",
            "ANDARIUMX_MODDIR",
            "BOOTLOOP_MAX_ATTEMPTS",
            "boot_attempts",
            "$MODDIR/disable",
            "recovery.log",
            "$STATE_DIR/bin/andariumx-diag",
        ):
            self.assertIn(token, post_fs)

        for token in (
            "ANDARIUMX_STATE_DIR",
            "ANDARIUMX_BOOT_TIMEOUT_SECONDS",
            "ANDARIUMX_GETPROP_BIN",
            "sys.boot_completed",
            "boot_attempts",
            "last_healthy_boot",
        ):
            self.assertIn(token, service)

        self.assertIn("andariumx-diag", uninstall)
        self.assertIn("boot_attempts", uninstall)

        sh_bin = shutil.which("sh")
        if sh_bin is None:
            return

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mod_dir = tmp_path / "mod"
            state_dir = tmp_path / "state"
            shutil.copytree(DEFAULT_MODULE_DIR, mod_dir)

            env = os.environ.copy()
            env["ANDARIUMX_MODDIR"] = str(mod_dir)
            env["ANDARIUMX_STATE_DIR"] = str(state_dir)

            for expected_attempt in (1, 2, 3):
                proc = subprocess.run(
                    [sh_bin, str(mod_dir / "post-fs-data.sh")],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                attempts = (state_dir / "boot_attempts").read_text(encoding="utf-8").strip()
                self.assertEqual(attempts, str(expected_attempt))
                if expected_attempt < 3:
                    self.assertFalse((mod_dir / "disable").exists())

            self.assertTrue((state_dir / "bin" / "andariumx-diag").is_file())
            self.assertTrue((mod_dir / "disable").is_file())
            recovery_log = (state_dir / "recovery.log").read_text(encoding="utf-8")
            self.assertIn("bootloop_guard_triggered", recovery_log)

            mock_getprop = tmp_path / "mock-getprop.sh"
            mock_getprop.write_text(
                "#!/bin/sh\nif [ \"$1\" = \"sys.boot_completed\" ]; then echo 1; fi\n",
                encoding="utf-8",
                newline="\n",
            )
            mock_getprop.chmod(0o755)
            env["ANDARIUMX_GETPROP_BIN"] = str(mock_getprop)
            env["ANDARIUMX_BOOT_TIMEOUT_SECONDS"] = "2"

            proc = subprocess.run(
                [sh_bin, str(mod_dir / "service.sh")],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(
                (state_dir / "boot_attempts").read_text(encoding="utf-8").strip(),
                "0",
            )
            self.assertTrue((state_dir / "last_healthy_boot").is_file())

            diag_proc = subprocess.run(
                [sh_bin, str(mod_dir / "bin" / "andariumx-diag")],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(diag_proc.returncode, 0, diag_proc.stderr)
            payload = json.loads(diag_proc.stdout)
            for key in (
                "ro_product",
                "ro_andariumx",
                "build",
                "memory_mb",
                "cpu_count",
                "selinux",
                "magisk_version",
                "module_state",
                "graphics_renderer",
                "critical_services",
                "recent_errors",
            ):
                self.assertIn(key, payload)

            uninst_proc = subprocess.run(
                [sh_bin, str(mod_dir / "uninstall.sh")],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(uninst_proc.returncode, 0, uninst_proc.stderr)
            self.assertFalse((state_dir / "bin" / "andariumx-diag").exists())
            self.assertFalse((state_dir / "boot_attempts").exists())


if __name__ == "__main__":
    unittest.main()
