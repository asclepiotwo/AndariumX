#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests for tools/pixel-dev/andariumx_dev.py using purely synthetic fixtures."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from typing import Sequence
import unittest
import zipfile

CLI_PATH = Path(__file__).resolve().parents[1] / "andariumx_dev.py"


def _load_cli():
    spec = importlib.util.spec_from_file_location("andariumx_dev_under_test", CLI_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


dev = _load_cli()


def _make_elf64_bytes(e_machine: int, p_align: int = 4096) -> bytes:
    """Build a minimal synthetic ELF64 little-endian binary with one PT_LOAD segment."""
    ehdr = bytearray(64)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4] = 2  # ELFCLASS64
    ehdr[5] = 1  # ELFDATA2LSB
    ehdr[6] = 1  # EV_CURRENT
    struct.pack_into("<H", ehdr, 16, 3)  # ET_DYN
    struct.pack_into("<H", ehdr, 18, e_machine)
    struct.pack_into("<I", ehdr, 20, 1)  # e_version
    struct.pack_into("<Q", ehdr, 32, 64)  # e_phoff
    struct.pack_into("<H", ehdr, 52, 64)  # e_ehsize
    struct.pack_into("<H", ehdr, 54, 56)  # e_phentsize
    struct.pack_into("<H", ehdr, 56, 1)  # e_phnum

    phdr = bytearray(56)
    struct.pack_into("<I", phdr, 0, 1)  # PT_LOAD
    struct.pack_into("<I", phdr, 4, 5)  # PF_R | PF_X
    struct.pack_into("<Q", phdr, 48, p_align)
    return bytes(ehdr + phdr)


def _make_nested_apk_bytes(entries: list[tuple[str, bytes, int]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w") as apk:
        for name, data, compress_type in entries:
            info = zipfile.ZipInfo(filename=name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = compress_type
            apk.writestr(info, data)
    return buf.getvalue()


class FakeRunner:
    """Simple recorded mock command runner for ADB tests."""

    def __init__(self, handler):
        self.handler = handler
        self.commands: list[list[str]] = []

    def __call__(self, cmd):
        argv = list(cmd)
        self.commands.append(argv)
        return self.handler(argv)


class AnonymizeTests(unittest.TestCase):
    def test_anonymize_text_redacts_sensitive_patterns(self) -> None:
        raw = (
            "lan=192.168.1.25:5555 pub=8.8.8.8 v6=2001:db8::1 mapped=::ffff:10.0.0.5 "
            "mail=alice.dev@example.org "
            r"win=C:\Users\alice\Documents\key.pem "
            "mac=/Users/bob/Desktop/id.txt "
            "lin=/home/carol/.android/adbkey "
            "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.secret "
            "access_token=tok_1234567890 "
            "[ro.serialno]: [SYNTHSERIAL01] "
            "ro.boot.serialno=SYNTHBOOT02 "
            "serialno=ZX99887766 "
            "time=12:34:56"
        )
        clean = dev.anonymize_text(raw)
        for leak in (
            "192.168.1.25",
            "8.8.8.8",
            "2001:db8::1",
            "10.0.0.5",
            "alice.dev@example.org",
            "alice",
            "bob",
            "carol",
            "eyJhbGciOiJIUzI1NiJ9.secret",
            "tok_1234567890",
            "SYNTHSERIAL01",
            "SYNTHBOOT02",
            "ZX99887766",
        ):
            self.assertNotIn(leak, clean)
        self.assertIn("[REDACTED_IP]:5555", clean)
        self.assertIn("[REDACTED_EMAIL]", clean)
        self.assertIn(r"C:\Users\<user>\Documents\key.pem", clean)
        self.assertIn("/Users/<user>/Desktop/id.txt", clean)
        self.assertIn("/home/<user>/.android/adbkey", clean)
        self.assertIn("Bearer [REDACTED_TOKEN]", clean)
        self.assertIn("[REDACTED_SERIAL]", clean)
        # Ordinary timestamps must not be corrupted as IPv6.
        self.assertIn("time=12:34:56", clean)

    def test_anonymize_data_redacts_keys_and_nested_strings(self) -> None:
        payload = {
            "target": "192.168.1.25:5555",
            "ro.serialno": "DEVSER1234",
            "token": "supersecretvalue",
            "email": "user@example.com",
            "nested": [r"C:\Users\dave\tmp.log", {"note": "seen 10.2.3.4 and fe80::1"}],
            "memory_total_mib": 4096,
            "ok": True,
        }
        clean = dev.anonymize_data(payload)
        self.assertEqual(clean["target"], "[REDACTED_TARGET]")
        self.assertEqual(clean["ro.serialno"], "[REDACTED_SERIAL]")
        self.assertEqual(clean["token"], "[REDACTED_TOKEN]")
        self.assertEqual(clean["email"], "[REDACTED_EMAIL]")
        self.assertNotIn("dave", clean["nested"][0])
        self.assertNotIn("10.2.3.4", clean["nested"][1]["note"])
        self.assertNotIn("fe80::1", clean["nested"][1]["note"])
        self.assertEqual(clean["memory_total_mib"], 4096)
        self.assertIs(clean["ok"], True)


class TargetValidationTests(unittest.TestCase):
    def test_accepts_local_private_loopback_and_link_local(self) -> None:
        for target in (
            "192.168.1.25:5555",
            "10.0.0.5:5555",
            "172.16.0.2:5555",
            "127.0.0.1:5555",
            "169.254.10.20:5555",
        ):
            ok, reason = dev.is_local_network_target(target)
            self.assertTrue(ok, f"Expected valid target {target}, got: {reason}")

    def test_rejects_public_injection_and_malformed_targets(self) -> None:
        for target in (
            "",
            "8.8.8.8:5555",
            "1.1.1.1:5555",
            "100.64.0.1:5555",
            "192.168.1.25;rm -rf /",
            "192.168.1.25:5555 && id",
            "192.168.1.25",
            "192.168.1.25:",
            "192.168.1.25:0",
            "192.168.1.25:70000",
            "192.168.1.25:abc",
            "192.168.1.25:05555",
            "localhost:5555",
            "999.168.1.25:5555",
        ):
            ok, _ = dev.is_local_network_target(target)
            self.assertFalse(ok, f"Expected rejected target: {target!r}")


class BuildModuleTests(unittest.TestCase):
    def _create_synthetic_module(self, root: Path) -> tuple[Path, Path]:
        mod_dir = root / "magisk-module"
        mod_dir.mkdir(parents=True)
        (mod_dir / "module.prop").write_bytes(
            b"id=andariumx_pixel_edition\r\n"
            b"name=AndariumX Pixel Edition\r\n"
            b"version=v0.1.0\r\n"
            b"versionCode=1\r\n"
            b"author=AndariumX\r\n"
            b"description=Synthetic test module\r\n"
        )
        (mod_dir / "service.sh").write_bytes(b"#!/system/bin/sh\r\necho ok\r\n")
        (mod_dir / "system.prop").write_bytes(b"ro.product.model=Pixel 10 Pro\r\n")
        (mod_dir / ".DS_Store").write_bytes(b"ignored")

        validator = root / "validate_pixel_edition.py"
        validator.write_text(
            "def validate_module(module_dir):\n"
            "    assert (module_dir / 'module.prop').is_file()\n"
            "    return []\n",
            encoding="utf-8",
        )
        return mod_dir, validator

    def test_build_module_is_deterministic_with_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mod_dir, validator = self._create_synthetic_module(root)
            out1 = root / "dist1"
            out2 = root / "dist2"

            res1 = dev.build_module(out_dir=out1, module_dir=mod_dir, validator_path=validator)
            res2 = dev.build_module(out_dir=out2, module_dir=mod_dir, validator_path=validator)

            zip1 = Path(res1["zip_path"])
            zip2 = Path(res2["zip_path"])
            self.assertEqual(zip1.read_bytes(), zip2.read_bytes())
            self.assertEqual(res1["sha256"], res2["sha256"])
            expected_sha = hashlib.sha256(zip1.read_bytes()).hexdigest()
            self.assertEqual(res1["sha256"], expected_sha)
            sha_text = Path(res1["sha256_path"]).read_text(encoding="utf-8")
            self.assertEqual(sha_text, f"{expected_sha}  {dev.MODULE_ZIP_NAME}\n")

            with zipfile.ZipFile(zip1, "r") as zf:
                names = zf.namelist()
                self.assertNotIn(".DS_Store", names)
                self.assertEqual(names, sorted(names))
                self.assertNotIn(b"\r", zf.read("service.sh"))
                self.assertNotIn(b"\r", zf.read("module.prop"))

    def test_build_module_with_real_pixel_edition_if_present(self) -> None:
        real_validator = dev.DEFAULT_VALIDATOR_PATH
        real_mod_dir = dev._resolve_module_dir(None)
        if not (real_validator.is_file() and (real_mod_dir / "module.prop").is_file()):
            self.skipTest("pixel-edition module/validator not present in this checkout yet")
        with tempfile.TemporaryDirectory() as tmp:
            res = dev.build_module(out_dir=Path(tmp))
            self.assertTrue(Path(res["zip_path"]).is_file())
            self.assertTrue(Path(res["sha256_path"]).is_file())
            self.assertGreater(res["size_bytes"], 0)


class DeployAndRollbackTests(unittest.TestCase):
    def _write_dummy_zip(self, path: Path) -> Path:
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("module.prop", "id=andariumx_pixel_edition\n")
        return path

    def test_deploy_rejects_public_ip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._write_dummy_zip(Path(tmp) / "m.zip")
            runner = FakeRunner(lambda argv: dev.CommandResult(0, "", ""))
            with self.assertRaises(dev.DevCliError):
                dev.deploy_module("8.8.8.8:5555", zp, runner=runner)
            self.assertEqual(runner.commands, [])

    def test_deploy_rejects_unauthorized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._write_dummy_zip(Path(tmp) / "m.zip")

            def handler(argv):
                if "get-state" in argv:
                    return dev.CommandResult(0, "unauthorized\n", "")
                return dev.CommandResult(0, "connected", "")

            runner = FakeRunner(handler)
            with self.assertRaisesRegex(dev.DevCliError, "unauthorized"):
                dev.deploy_module("192.168.1.25:5555", zp, runner=runner)

    def test_deploy_rejects_non_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._write_dummy_zip(Path(tmp) / "m.zip")

            def handler(argv):
                if "get-state" in argv:
                    return dev.CommandResult(0, "device\n", "")
                if argv[-1] == "id":
                    return dev.CommandResult(0, "uid=2000(shell) gid=2000(shell)\n", "")
                return dev.CommandResult(0, "", "")

            runner = FakeRunner(handler)
            with self.assertRaisesRegex(dev.DevCliError, "uid=0"):
                dev.deploy_module("192.168.1.25:5555", zp, runner=runner)

    def test_deploy_success_installs_verifies_cleans_and_reboots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._write_dummy_zip(Path(tmp) / "m.zip")

            def handler(argv):
                if "get-state" in argv:
                    return dev.CommandResult(0, "device\n", "")
                if argv[-1] == "id":
                    return dev.CommandResult(0, "uid=0(root) gid=0(root)\n", "")
                return dev.CommandResult(0, "ok\n", "")

            runner = FakeRunner(handler)
            res = dev.deploy_module("192.168.1.25:5555", zp, reboot=True, runner=runner)
            self.assertTrue(res["installed"])
            self.assertTrue(res["verified"])
            self.assertTrue(res["temp_cleaned"])
            self.assertTrue(res["rebooted"])

            flat = [" ".join(cmd) for cmd in runner.commands]
            self.assertTrue(any("magisk --install-module /data/local/tmp/andariumx-pixel-edition.zip" in c for c in flat))
            self.assertTrue(any("/data/adb/modules/andariumx_pixel_edition/module.prop" in c for c in flat))
            self.assertTrue(any("rm -f /data/local/tmp/andariumx-pixel-edition.zip" in c for c in flat))
            self.assertTrue(any("svc power reboot" in c for c in flat))
            self.assertFalse(any("adb root" in c for c in flat))

    def test_rollback_disable_and_remove_commands(self) -> None:
        def ok_handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if argv[-1] == "id":
                return dev.CommandResult(0, "uid=0(root)\n", "")
            return dev.CommandResult(0, "", "")

        r_disable = FakeRunner(ok_handler)
        res_d = dev.rollback_module("10.0.0.5:5555", action="disable", reboot=False, runner=r_disable)
        self.assertTrue(res_d["success"])
        self.assertTrue(
            any("touch /data/adb/modules/andariumx_pixel_edition/disable" in " ".join(c) for c in r_disable.commands)
        )

        r_remove = FakeRunner(ok_handler)
        res_r = dev.rollback_module("10.0.0.5:5555", action="remove", reboot=True, runner=r_remove)
        self.assertTrue(res_r["success"])
        self.assertTrue(res_r["rebooted"])
        joined = " || ".join(" ".join(c) for c in r_remove.commands)
        self.assertIn("/data/adb/modules/andariumx_pixel_edition/remove", joined)
        self.assertIn("/data/adb/modules_update/andariumx_pixel_edition", joined)
        self.assertIn("svc power reboot", joined)


class DoctorAndLogcatTests(unittest.TestCase):
    def test_doctor_with_diag_json_and_anonymization(self) -> None:
        diag_payload = {
            "props": {
                "ro.hardware": "cutf_cvm",
                "ro.hardware.egl": "kernarium",
                "ro.hardware.vulkan": "virtio",
                "ro.product.manufacturer": "Google",
                "ro.product.model": "Pixel 10 Pro",
                "ro.product.device": "blazer",
                "ro.serialno": "SECRETDEV999",
            },
            "memory_total_mib": 4096,
            "cpu_count": 4,
            "selinux": "Enforcing",
            "magisk_version": "28.1:MAGISK",
            "module_state": "active",
            "note": r"connected from 192.168.1.25 mail=me@example.org C:\Users\alice\work Bearer abcdef12345",
        }

        def handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if dev.REMOTE_DIAG_BIN in " ".join(argv):
                return dev.CommandResult(0, json.dumps(diag_payload), "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            res = dev.run_doctor("192.168.1.25:5555", out_dir=Path(tmp), runner=FakeRunner(handler))
            self.assertEqual(res["overall"], "PASS")
            self.assertEqual(res["source"], "andariumx-diag")

            json_text = Path(res["json_path"]).read_text(encoding="utf-8")
            md_text = Path(res["md_path"]).read_text(encoding="utf-8")
            for leak in ("192.168.1.25", "SECRETDEV999", "me@example.org", "alice", "abcdef12345"):
                self.assertNotIn(leak, json_text)
                self.assertNotIn(leak, md_text)
            parsed = json.loads(json_text)
            self.assertTrue(parsed["checks"]["identity_applied"])
            self.assertTrue(parsed["checks"]["memory_ok"])
            self.assertTrue(parsed["checks"]["selinux_enforcing"])
            self.assertTrue(parsed["checks"]["hals_intact"])
            self.assertEqual(parsed["checks"]["module_state"], "active")

    def test_doctor_with_native_andariumx_diag_schema(self) -> None:
        diag_payload = {
            "ro_product": {
                "manufacturer": "Google",
                "brand": "google",
                "model": "Pixel 10 Pro",
                "marketname": "Pixel 10 Pro",
                "device": "vsoc_arm64",
            },
            "ro_andariumx": {
                "edition": "pixel",
                "version": "0.1.0",
                "reference_model": "Pixel 10 Pro",
                "reference_soc": "Tensor G5",
                "virtual": "1",
            },
            "memory_mb": {"total": 4096, "used": 1024, "free": 2048, "available": 3072},
            "cpu_count": 4,
            "selinux": "Enforcing",
            "magisk_version": "28.1:MAGISK",
            "module_state": {
                "id": "andariumx_pixel_edition",
                "enabled": True,
                "disabled_flag": False,
                "boot_attempts": 0,
                "last_healthy_boot": "ok",
                "recovery_log_tail": [],
            },
            "graphics_renderer": {
                "egl": "kernarium",
                "vulkan": "virtio",
            },
        }

        def handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if dev.REMOTE_DIAG_BIN in " ".join(argv):
                return dev.CommandResult(0, json.dumps(diag_payload), "")
            if argv[-2:] == ["getprop", "ro.hardware"]:
                return dev.CommandResult(0, "cutf_cvm\n", "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            res = dev.run_doctor("192.168.1.25:5555", out_dir=Path(tmp), runner=FakeRunner(handler))
            self.assertEqual(res["overall"], "PASS")
            self.assertEqual(res["checks"]["identity_applied"], True)
            self.assertEqual(res["checks"]["hals_intact"], True)
            self.assertEqual(res["checks"]["module_state"], "active")
            md_text = Path(res["md_path"]).read_text(encoding="utf-8")
            self.assertIn("**ro.product.model:** `Pixel 10 Pro`", md_text)
            self.assertIn("**ro.andariumx.edition:** `pixel`", md_text)
            self.assertIn("**ro.andariumx.version:** `0.1.0`", md_text)
            self.assertIn("**boot_attempts:** `0`", md_text)

    def test_doctor_fallback_when_diag_absent(self) -> None:
        getprop_out = (
            "[ro.hardware]: [cutf_cvm]\n"
            "[ro.hardware.egl]: [kernarium]\n"
            "[ro.hardware.vulkan]: [virtio]\n"
            "[ro.product.manufacturer]: [Google]\n"
            "[ro.product.model]: [Pixel 10 Pro]\n"
            "[ro.product.device]: [blazer]\n"
            "[ro.serialno]: [FALLBACKSERIAL1]\n"
        )

        def handler(argv):
            joined = " ".join(argv)
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if dev.REMOTE_DIAG_BIN in joined:
                return dev.CommandResult(127, "", "not found")
            if argv[-1] == "getprop":
                return dev.CommandResult(0, getprop_out, "")
            if "free -m" in joined:
                return dev.CommandResult(0, "              total        used\nMem:           4096        1024\n", "")
            if argv[-1] == "nproc":
                return dev.CommandResult(0, "6\n", "")
            if argv[-1] == "getenforce":
                return dev.CommandResult(0, "Enforcing\n", "")
            if "magisk -v" in joined:
                return dev.CommandResult(0, "28.1\n", "")
            if "pending_install" in joined:
                return dev.CommandResult(0, "active\n", "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            res = dev.run_doctor("172.16.0.2:5555", out_dir=Path(tmp), runner=FakeRunner(handler))
            self.assertEqual(res["overall"], "PASS")
            self.assertEqual(res["source"], "shell-fallback")
            json_text = Path(res["json_path"]).read_text(encoding="utf-8")
            self.assertNotIn("FALLBACKSERIAL1", json_text)
            self.assertNotIn("172.16.0.2", json_text)

    def test_logcat_filters_and_anonymizes(self) -> None:
        raw_logcat = "\n".join(
            [
                "12-23 10:00:00.001  100  100 D NoiseTag: ignore me completely",
                "12-23 10:00:00.002  100  100 E AndroidRuntime: FATAL EXCEPTION from 192.168.1.25",
                "12-23 10:00:00.003  100  100 W avc: denied path=/home/carol/file",
                "12-23 10:00:00.004  100  100 I Magisk: started module ro.serialno=LOGSER1",
                "12-23 10:00:00.005  100  100 I AndariumX: boot completed user=bob@example.com",
            ]
        )

        def handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if "logcat" in argv:
                return dev.CommandResult(0, raw_logcat, "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            res = dev.collect_logcat("192.168.1.25:5555", lines=100, out_dir=Path(tmp), runner=FakeRunner(handler))
            self.assertEqual(res["total_lines"], 5)
            self.assertEqual(res["matched_lines"], 4)
            out_path = Path(res["out_path"])
            self.assertTrue(out_path.name.endswith(".logcat.txt"))
            text = out_path.read_text(encoding="utf-8")
            self.assertNotIn("NoiseTag", text)
            for leak in ("192.168.1.25", "carol", "LOGSER1", "bob@example.com"):
                self.assertNotIn(leak, text)


class InspectGappsTests(unittest.TestCase):
    def _build_zip(self, path: Path, entries: list[tuple[str, bytes]]) -> Path:
        with zipfile.ZipFile(path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name, data in entries:
                zf.writestr(name, data)
        return path

    def test_compatible_gapps_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            nested_apk = _make_nested_apk_bytes(
                [("lib/arm64-v8a/libgms.so", _make_elf64_bytes(183, 16384), zipfile.ZIP_STORED)]
            )
            zp = self._build_zip(
                Path(tmp) / "gapps-arm64-api37.zip",
                [
                    ("g.prop", b"ro.build.version.sdk=37\nro.build.version.release=17\n"),
                    ("system/product/priv-app/Phonesky/Phonesky.apk", nested_apk),
                    ("system/product/etc/permissions/privapp-permissions-google.xml", b"<permissions/>"),
                    ("system/product/etc/sysconfig/google.xml", b"<config/>"),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "COMPATIBLE")
            self.assertEqual(report["architectures"], ["arm64-v8a"])
            self.assertEqual(report["alignment"]["aligned_4k_so_count"], 1)
            self.assertEqual(report["blockers"], [])
            self.assertEqual(report["warnings"], [])

    def test_warning_with_setupwizard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-setupwizard.zip",
                [
                    ("g.prop", b"sdk=37\n"),
                    ("system/product/lib64/libfoo.so", _make_elf64_bytes(183, 4096)),
                    ("system/product/priv-app/SetupWizard/SetupWizard.apk", b"PK\x05\x06" + b"\x00" * 18),
                    ("system/product/etc/permissions/privapp-permissions-sw.xml", b"<permissions/>"),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "WARNING")
            self.assertTrue(any("SetupWizard" in item for item in report["risky_replacements"]))

    def test_blocker_x86_64_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-x86_64.zip",
                [
                    ("g.prop", b"sdk=37\n"),
                    ("system/lib64/libemu.so", _make_elf64_bytes(62, 4096)),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "BLOCKER")
            self.assertTrue(any("arm64-v8a" in b for b in report["blockers"]))

    def test_blocker_missing_privapp_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-noperm.zip",
                [
                    ("g.prop", b"sdk=37\n"),
                    ("system/lib64/libok.so", _make_elf64_bytes(183, 4096)),
                    ("system/product/priv-app/GmsCore/GmsCore.apk", b"PK\x05\x06" + b"\x00" * 18),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "BLOCKER")
            self.assertTrue(any("privapp-permissions" in b for b in report["blockers"]))

    def test_blocker_vendor_hal_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-vendor-hal.zip",
                [
                    ("g.prop", b"sdk=37\n"),
                    ("vendor/lib64/vulkan.custom.so", _make_elf64_bytes(183, 4096)),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "BLOCKER")
            self.assertTrue(report["critical_replacements"])

    def test_blocker_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-evil.zip",
                [
                    ("g.prop", b"sdk=37\n"),
                    ("../evil/payload.so", _make_elf64_bytes(183, 4096)),
                ],
            )
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "BLOCKER")
            self.assertTrue(report["path_traversal_entries"])

    def test_blocker_corrupt_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / "corrupt.zip"
            zp.write_bytes(b"this is definitely not a zip archive")
            report = dev.inspect_gapps(zp)
            self.assertEqual(report["verdict"], "BLOCKER")
            self.assertTrue(any("Corrupt" in b for b in report["blockers"]))

    def test_blocker_forbidden_systemui_and_launcher3(self) -> None:
        for app_path in (
            "system/system_ext/priv-app/SystemUI/SystemUI.apk",
            "system/system_ext/priv-app/Launcher3QuickStep/Launcher3QuickStep.apk",
        ):
            with self.subTest(app_path=app_path), tempfile.TemporaryDirectory() as tmp:
                zp = self._build_zip(
                    Path(tmp) / "gapps-forbidden.zip",
                    [
                        ("build.prop", b"arch=arm64\nversion=37\nversion_nice=17.0.0\n"),
                        ("system/product/lib64/libfoo.so", _make_elf64_bytes(183, 4096)),
                        (app_path, b"PK\x05\x06" + b"\x00" * 18),
                        ("system/system_ext/etc/permissions/privapp-permissions-x.xml", b"<permissions/>"),
                    ],
                )
                report = dev.inspect_gapps(zp)
                self.assertEqual(report["verdict"], "BLOCKER")
                self.assertTrue(report["forbidden_replacements"])

    def test_strict_inspect_blocks_setupwizard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zp = self._build_zip(
                Path(tmp) / "gapps-sw.zip",
                [
                    ("build.prop", b"arch=arm64\nversion=37\nversion_nice=17.0.0\n"),
                    ("system/product/lib64/libfoo.so", _make_elf64_bytes(183, 4096)),
                    ("system/system_ext/priv-app/SetupWizard/SetupWizard.apk", b"PK\x05\x06" + b"\x00" * 18),
                    ("system/system_ext/etc/permissions/privapp-permissions-sw.xml", b"<permissions/>"),
                ],
            )
            self.assertEqual(dev.inspect_gapps(zp, strict=False)["verdict"], "WARNING")
            self.assertEqual(dev.inspect_gapps(zp, strict=True)["verdict"], "BLOCKER")


class OfflineRecoveryAndGappsModuleTests(unittest.TestCase):
    @staticmethod
    def _make_fake_apk(package_name: str) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("AndroidManifest.xml", f'<manifest package="{package_name}"/>'.encode("utf-8"))
        return buf.getvalue()

    @staticmethod
    def _make_fake_apex() -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("apex_payload.img", b"SYNTHETIC_APEX_PAYLOAD")
        return buf.getvalue()

    @classmethod
    def _make_privapp_xml(cls, packages: Sequence[str]) -> bytes:
        blocks = [
            f'<privapp-permissions package="{pkg}"><permission name="android.permission.DUMP"/></privapp-permissions>'
            for pkg in packages
        ]
        return f"<permissions>{''.join(blocks)}</permissions>".encode("utf-8")

    def test_adb_offline_auto_reconnects_and_recovers(self) -> None:
        calls: list[list[str]] = []
        state_reads = {"count": 0}
        sleeps: list[float] = []

        def handler(argv):
            calls.append(list(argv))
            if "get-state" in argv:
                state_reads["count"] += 1
                if state_reads["count"] == 1:
                    return dev.CommandResult(1, "", "error: device offline")
                return dev.CommandResult(0, "device\n", "")
            return dev.CommandResult(0, "connected\n", "")

        dev._adb_connect_and_check(
            "192.168.1.10:5555",
            "adb",
            FakeRunner(handler),
            require_root=False,
            offline_retries=2,
            retry_delay=0.1,
            sleep_fn=sleeps.append,
        )
        self.assertTrue(any("disconnect" in c for c in calls))
        self.assertEqual(len(sleeps), 1)

    def test_adb_offline_exhausted_does_not_blame_rsa(self) -> None:
        def handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(1, "", "error: device offline")
            return dev.CommandResult(0, "", "")

        with self.assertRaises(dev.DevCliError) as ctx:
            dev._adb_connect_and_check(
                "192.168.1.10:5555",
                "adb",
                FakeRunner(handler),
                require_root=False,
                offline_retries=2,
                retry_delay=0.0,
                sleep_fn=lambda _s: None,
            )
        self.assertIn("offline", str(ctx.exception).lower())
        self.assertIn("not an rsa", str(ctx.exception).lower())

    def test_adb_unauthorized_fails_immediately_without_disconnect(self) -> None:
        calls: list[list[str]] = []

        def handler(argv):
            calls.append(list(argv))
            if "get-state" in argv:
                return dev.CommandResult(0, "unauthorized\n", "")
            return dev.CommandResult(0, "", "")

        with self.assertRaises(dev.DevCliError) as ctx:
            dev._adb_connect_and_check(
                "192.168.1.10:5555",
                "adb",
                FakeRunner(handler),
                require_root=False,
                sleep_fn=lambda _s: None,
            )
        self.assertIn("unauthorized", str(ctx.exception).lower())
        self.assertFalse(any("disconnect" in c for c in calls))

    def test_deploy_and_rollback_gapps_module_independently(self) -> None:
        commands: list[list[str]] = []

        def handler(argv):
            commands.append(list(argv))
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if "id" in " ".join(argv):
                return dev.CommandResult(0, "uid=0(root)\n", "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / dev.GAPPS_MODULE_ZIP_NAME
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("module.prop", f"id={dev.GAPPS_MODULE_ID}\n")
            res = dev.deploy_module("192.168.1.10:5555", zip_path=zp, module="gapps", runner=FakeRunner(handler))
            self.assertEqual(res["module_id"], dev.GAPPS_MODULE_ID)
            self.assertTrue(any(dev.REMOTE_GAPPS_MODULE_DIR in " ".join(c) for c in commands))
            self.assertFalse(any(dev.REMOTE_MODULE_DIR in " ".join(c) for c in commands))

            commands.clear()
            rb = dev.rollback_module("192.168.1.10:5555", "disable", module="gapps", runner=FakeRunner(handler))
            self.assertEqual(rb["module_id"], dev.GAPPS_MODULE_ID)
            self.assertTrue(any(f"{dev.REMOTE_GAPPS_MODULE_DIR}/disable" in " ".join(c) for c in commands))

    def test_build_gapps_module_synthetic_nikgapps_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "NikGapps-core-arm64-17-20261201.zip"
            with zipfile.ZipFile(src, "w") as zf:
                zf.writestr("build.prop", b"arch=arm64\nversion=37\nversion_nice=17.0.0\n")
                zf.writestr("system/product/lib64/libok.so", _make_elf64_bytes(183, 4096))
                zf.writestr("system/system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk", self._make_fake_apk("com.google.android.gsf"))
                zf.writestr("system/product/priv-app/PrebuiltGmsCore/PrebuiltGmsCore.apk", self._make_fake_apk("com.google.android.gms"))
                zf.writestr("system/product/priv-app/Phonesky/Phonesky.apk", self._make_fake_apk("com.android.vending"))
                zf.writestr("system/system_ext/priv-app/SetupWizard/SetupWizard.apk", self._make_fake_apk("com.google.android.setupwizard"))
                zf.writestr("system/system_ext/etc/permissions/privapp-permissions-google-system_ext.xml", self._make_privapp_xml(["com.google.android.gsf"]))
                zf.writestr("system/product/etc/permissions/privapp-permissions-google-product.xml", self._make_privapp_xml(["com.google.android.gms", "com.android.vending"]))
                zf.writestr("system/product/etc/sysconfig/google.xml", b"<config/>")
                zf.writestr("system/product/etc/default-permissions/default-permissions-google.xml", b"<exceptions/>")
            out1 = Path(tmp) / "out1"
            out2 = Path(tmp) / "out2"
            r1 = dev.build_gapps_module(src, out_dir=out1)
            r2 = dev.build_gapps_module(src, out_dir=out2)
            self.assertEqual(r1["sha256"], r2["sha256"])
            self.assertEqual(r1["packages"], ["com.android.vending", "com.google.android.gms", "com.google.android.gsf"])
            with zipfile.ZipFile(r1["zip_path"], "r") as zf:
                names = set(zf.namelist())
                self.assertIn("post-fs-data.sh", names)
                self.assertIn("service.sh", names)
                self.assertIn("uninstall.sh", names)
                self.assertIn("customize.sh", names)
                self.assertFalse(any("SetupWizard" in n for n in names))
                self.assertIn("system/product/priv-app/PrebuiltGmsCore/PrebuiltGmsCore.apk", names)
                self.assertIn("system/product/priv-app/Phonesky/Phonesky.apk", names)
                self.assertIn("system/system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk", names)

    def test_build_gapps_module_synthetic_mindthegaps_apex_and_bootloop_guard(self) -> None:
        def fake_extract(_img: Path, out_dir: Path) -> None:
            gms_dir = out_dir / "priv-app" / "PrebuiltGmsCoreVic@1"
            perm_dir = out_dir / "etc" / "permissions"
            sys_dir = out_dir / "etc" / "sysconfig"
            gms_dir.mkdir(parents=True, exist_ok=True)
            perm_dir.mkdir(parents=True, exist_ok=True)
            sys_dir.mkdir(parents=True, exist_ok=True)
            (gms_dir / "PrebuiltGmsCoreVic.apk").write_bytes(self._make_fake_apk("com.google.android.gms"))
            (perm_dir / "privapp_allowlist_com.google.android.gmssystem.xml").write_bytes(self._make_privapp_xml(["com.google.android.gms"]))
            (sys_dir / "preinstalled_packages_com.google.android.gmssystem.xml").write_bytes(b"<config/>")

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "MindTheGapps-17.0.0-arm64-synthetic.zip"
            with zipfile.ZipFile(src, "w") as zf:
                zf.writestr("build.prop", b"arch=arm64\nversion=37\nversion_nice=17.0.0\n")
                zf.writestr("system/product/lib64/libok.so", _make_elf64_bytes(183, 4096))
                zf.writestr("system/product/apex/com.google.android.gmssystem.prodvic.apex", self._make_fake_apex())
                zf.writestr("system/product/priv-app/Phonesky/Phonesky.apk", self._make_fake_apk("com.android.vending"))
                zf.writestr("system/product/priv-app/Velvet/Velvet.apk", self._make_fake_apk("com.google.android.googlequicksearchbox"))
                zf.writestr("system/system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk", self._make_fake_apk("com.google.android.gsf"))
                zf.writestr("system/system_ext/priv-app/SetupWizard/SetupWizard.apk", self._make_fake_apk("com.google.android.setupwizard"))
                zf.writestr("system/product/etc/permissions/privapp-permissions-google-product.xml", self._make_privapp_xml(["com.android.vending"]))
                zf.writestr("system/system_ext/etc/permissions/privapp-permissions-google-system_ext.xml", self._make_privapp_xml(["com.google.android.gsf"]))
                zf.writestr("system/product/etc/init/gapps.rc", b"on init\n    setprop ro.com.google.gmsversion 17_202606\n")
            out_dir = Path(tmp) / "dist"
            res = dev.build_gapps_module(src, out_dir=out_dir, erofs_extractor=fake_extract)
            with zipfile.ZipFile(res["zip_path"], "r") as zf:
                names = set(zf.namelist())
                self.assertIn("system.prop", names)
                self.assertEqual(zf.read("system.prop").decode("utf-8"), "ro.com.google.gmsversion=17_202606\n")
                self.assertFalse(any("Velvet" in n or "SetupWizard" in n for n in names))
                # Live POSIX sh test for independent GApps anti-bootloop guard (when sh is available).
                import shutil as _shutil
                sh_bin = _shutil.which("sh")
                if sh_bin:
                    mod_dir = Path(tmp) / "mod"
                    state_dir = Path(tmp) / "state"
                    mod_dir.mkdir()
                    state_dir.mkdir()
                    post_sh = mod_dir / "post-fs-data.sh"
                    svc_sh = mod_dir / "service.sh"
                    post_sh.write_bytes(zf.read("post-fs-data.sh"))
                    svc_sh.write_bytes(zf.read("service.sh"))
                    fake_getprop = mod_dir / "getprop"
                    fake_getprop.write_text("#!/bin/sh\necho 1\n", encoding="utf-8", newline="\n")
                    fake_getprop.chmod(0o755)
                    env = {
                        **os.environ,
                        "ANDARIUMX_GAPPS_MODDIR": str(mod_dir),
                        "ANDARIUMX_STATE_DIR": str(state_dir),
                        "ANDARIUMX_GETPROP_BIN": str(fake_getprop),
                        "ANDARIUMX_WAIT_MAX": "2",
                        "ANDARIUMX_SLEEP_SEC": "0",
                    }
                    import subprocess as _sub
                    for _ in range(3):
                        _sub.run([sh_bin, str(post_sh)], env=env, check=True)
                    self.assertTrue((mod_dir / "disable").is_file())
                    self.assertIn("anti-bootloop", (state_dir / "recovery.log").read_text(encoding="utf-8"))
                    _sub.run([sh_bin, str(svc_sh)], env=env, check=True)
                    self.assertEqual((state_dir / "gapps_boot_attempts").read_text(encoding="utf-8").strip(), "0")

    def test_build_gapps_module_rejects_missing_privapp_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "NikGapps-missing-perm-arm64-17.zip"
            with zipfile.ZipFile(src, "w") as zf:
                zf.writestr("build.prop", b"arch=arm64\nversion=37\nversion_nice=17.0.0\n")
                zf.writestr("system/product/lib64/libok.so", _make_elf64_bytes(183, 4096))
                zf.writestr("system/system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk", self._make_fake_apk("com.google.android.gsf"))
                zf.writestr("system/product/priv-app/PrebuiltGmsCore/PrebuiltGmsCore.apk", self._make_fake_apk("com.google.android.gms"))
                zf.writestr("system/product/priv-app/Phonesky/Phonesky.apk", self._make_fake_apk("com.android.vending"))
                # Deliberately omit com.android.vending from allowlist!
                zf.writestr("system/product/etc/permissions/privapp-permissions-google-product.xml", self._make_privapp_xml(["com.google.android.gms"]))
                zf.writestr("system/system_ext/etc/permissions/privapp-permissions-google-system_ext.xml", self._make_privapp_xml(["com.google.android.gsf"]))
            with self.assertRaises(dev.DevCliError) as ctx:
                dev.build_gapps_module(src, out_dir=Path(tmp) / "out")
            self.assertIn("com.android.vending", str(ctx.exception))

    def test_doctor_renders_gapps_status_and_anonymizes_avc(self) -> None:
        diag_payload = {
            "ro_product": {"manufacturer": "Google", "brand": "google", "model": "Pixel 10 Pro", "device": "vsoc_arm64"},
            "ro_andariumx": {"edition": "pixel", "version": "0.1.0", "reference_model": "Pixel 10 Pro", "reference_soc": "Tensor G5", "virtual": "1"},
            "memory_mb": {"total": 3998},
            "cpu_count": 4,
            "selinux": "Enforcing",
            "magisk_version": "31.1:MAGISK:R",
            "module_state": {"id": "andariumx_pixel_edition", "enabled": True, "disabled_flag": False, "boot_attempts": 1},
            "graphics_renderer": {"egl": "kernarium", "vulkan": "virtio"},
            "gapps_status": {
                "module_id": "andariumx_pixel_gapps",
                "module_enabled": True,
                "gapps_boot_attempts": 0,
                "packages": {
                    "com.google.android.gsf": {"installed": True, "enabled": True, "version_name": "17", "privileged_permissions_granted": 12},
                    "com.google.android.gms": {"installed": True, "enabled": True, "version_name": "26.18.00", "privileged_permissions_granted": 40},
                    "com.android.vending": {"installed": True, "enabled": True, "version_name": "44.0", "privileged_permissions_granted": 18},
                },
                "selinux_avc_denials": ["avc: denied { read } for scontext=u:r:gmscore_app:s0 ip=192.168.1.99"],
            },
        }

        def handler(argv):
            if "get-state" in argv:
                return dev.CommandResult(0, "device\n", "")
            if dev.REMOTE_DIAG_BIN in " ".join(argv):
                return dev.CommandResult(0, json.dumps(diag_payload), "")
            if argv[-2:] == ["getprop", "ro.hardware"]:
                return dev.CommandResult(0, "cutf_cvm\n", "")
            return dev.CommandResult(0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            res = dev.run_doctor("192.168.1.25:5555", out_dir=Path(tmp), runner=FakeRunner(handler))
            md = Path(res["md_path"]).read_text(encoding="utf-8")
            self.assertIn("## GApps Status (Stage 1)", md)
            self.assertIn("`com.google.android.gms`", md)
            self.assertIn("`gapps_boot_attempts:`", md.replace("**gapps_boot_attempts:**", "`gapps_boot_attempts:`"))
            self.assertIn("[REDACTED_IP]", md)
            self.assertNotIn("192.168.1.99", md)


if __name__ == "__main__":
    unittest.main()
