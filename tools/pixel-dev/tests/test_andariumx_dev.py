#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests for tools/pixel-dev/andariumx_dev.py using purely synthetic fixtures."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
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


if __name__ == "__main__":
    unittest.main()
