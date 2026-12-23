#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""AndariumX Windows/WSL2 development CLI for Pixel Edition and GApps pre-flight."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import datetime as dt
import hashlib
import importlib.util
import inspect
import io
import ipaddress
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Mapping, Sequence
import xml.etree.ElementTree as ET
import zipfile

MODULE_ID = "andariumx_pixel_edition"
MODULE_VERSION = "0.1.0"
MODULE_ZIP_NAME = f"andariumx-pixel-edition-v{MODULE_VERSION}.zip"
GAPPS_MODULE_ID = "andariumx_pixel_gapps"
GAPPS_MODULE_VERSION = "0.1.0"
GAPPS_MODULE_ZIP_NAME = f"andariumx-pixel-gapps-v{GAPPS_MODULE_VERSION}.zip"
DEFAULT_OUT_DIR = Path("dist")
DEFAULT_REPORTS_DIR = Path("tools") / "pixel-dev" / "reports"
DEFAULT_ADB_BIN = "adb"
DEFAULT_LOGCAT_LINES = 500
MAX_LOGCAT_LINES = 100_000
DEFAULT_OFFLINE_RETRIES = 3
DEFAULT_OFFLINE_RETRY_DELAY = 1.5

REMOTE_TMP_ZIP = "/data/local/tmp/andariumx-pixel-edition.zip"
REMOTE_GAPPS_TMP_ZIP = "/data/local/tmp/andariumx-pixel-gapps.zip"
REMOTE_MODULE_DIR = f"/data/adb/modules/{MODULE_ID}"
REMOTE_MODULE_UPDATE_DIR = f"/data/adb/modules_update/{MODULE_ID}"
REMOTE_GAPPS_MODULE_DIR = f"/data/adb/modules/{GAPPS_MODULE_ID}"
REMOTE_GAPPS_MODULE_UPDATE_DIR = f"/data/adb/modules_update/{GAPPS_MODULE_ID}"
REMOTE_DIAG_BIN = "/data/adb/andariumx/bin/andariumx-diag"

STAGE1_GAPPS_PACKAGES: tuple[str, ...] = (
    "com.google.android.gsf",
    "com.google.android.gms",
    "com.android.vending",
)
_MODULE_SPECS: dict[str, dict[str, str]] = {
    "pixel": {
        "id": MODULE_ID,
        "zip_name": MODULE_ZIP_NAME,
        "remote_tmp": REMOTE_TMP_ZIP,
        "remote_dir": REMOTE_MODULE_DIR,
        "remote_update_dir": REMOTE_MODULE_UPDATE_DIR,
    },
    "gapps": {
        "id": GAPPS_MODULE_ID,
        "zip_name": GAPPS_MODULE_ZIP_NAME,
        "remote_tmp": REMOTE_GAPPS_TMP_ZIP,
        "remote_dir": REMOTE_GAPPS_MODULE_DIR,
        "remote_update_dir": REMOTE_GAPPS_MODULE_UPDATE_DIR,
    },
}

MIN_MEMORY_MIB = 3500
REQUIRED_HALS: dict[str, str] = {
    "ro.hardware": "cutf_cvm",
    "ro.hardware.egl": "kernarium",
    "ro.hardware.vulkan": "virtio",
}
REQUIRED_MODULE_PROP_KEYS = (
    "id",
    "name",
    "version",
    "versionCode",
    "author",
    "description",
)
TARGET_ANDROID_RELEASE = 17
TARGET_ANDROID_API = 37
MIN_PAGE_ALIGN = 4096

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PIXEL_EDITION_DIR = REPO_ROOT / "pixel-edition"
DEFAULT_VALIDATOR_PATH = DEFAULT_PIXEL_EDITION_DIR / "validate_pixel_edition.py"
DEFAULT_PROFILE_PATH = REPO_ROOT / "profiles" / "pixel-10-pro.json"
DETERMINISTIC_ZIP_DATE = (2026, 1, 1, 0, 0, 0)
EXCLUDED_BUILD_NAMES = frozenset({"__pycache__", ".DS_Store", "Thumbs.db"})
EXCLUDED_BUILD_SUFFIXES = frozenset({".pyc", ".pyo"})
TEXT_LF_SUFFIXES = frozenset({".sh", ".prop", ".rc", ".conf"})
TEXT_LF_NAMES = frozenset(
    {"module.prop", "system.prop", "service.sh", "post-fs-data.sh", "customize.sh", "uninstall.sh"}
)

MAX_NESTED_APK_BYTES = 256 * 1024 * 1024
MAX_ELF_HEADER_REGION = 2 * 1024 * 1024
MAX_METADATA_ENTRY_BYTES = 64 * 1024
SPOOL_APK_THRESHOLD = 16 * 1024 * 1024

ELF_MAGIC = b"\x7fELF"
ELF_CLASS_32 = 1
ELF_CLASS_64 = 2
ELF_DATA_LE = 1
ELF_DATA_BE = 2
PT_LOAD = 1
ELF_MACHINE_TO_ARCH: dict[int, str] = {
    183: "arm64-v8a",
    40: "armeabi-v7a",
    62: "x86_64",
    3: "x86",
}

_ALLOWED_IPV4_NETWORKS = (
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    ipaddress.IPv4Network("127.0.0.0/8"),
    ipaddress.IPv4Network("169.254.0.0/16"),
)

_FORBIDDEN_TARGET_CHARS = frozenset(";&|`$(){}<>\\\"'\n\r\t\0 ")
_TARGET_IPV4_RE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})$")

_BEARER_TOKEN_RE = re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{6,}")
_AUTH_SCHEME_RE = re.compile(r"(?i)\b(Authorization\s*:\s*)(?:Basic|Digest|Token)\s+[^\s,;]+")
_KV_SECRET_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])"
    r"(access_token|auth_token|refresh_token|id_token|session_token|adb_token|"
    r"api[_-]?key|client_secret|password|passwd|secret|token)"
    r"(\s*[:=]\s*)"
    r"(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)
_RO_SERIAL_RE = re.compile(
    r"(?i)(\[?ro\.(?:boot\.)?serialno\]?\s*[:=]\s*\[?)([A-Za-z0-9._:-]+)(\]?)"
)
_KV_SERIAL_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])(serial(?:_no|no|number)?)"
    r"(\s*[:=]\s*)"
    r"(?:\"[^\"]+\"|'[^']+'|[A-Za-z0-9._-]{4,})"
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_WIN_USER_PATH_RE = re.compile(r"(?i)([A-Z]:[\\/]Users[\\/])(?!<user>(?:[\\/]|$|\s))[^\\/\s'\"<>|,:;]+")
_POSIX_USER_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_])(/(?:Users|home)/)(?!<user>(?:/|$|\s))[^/\s'\"<>|,:;]+"
)
_IPV6_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9_:])"
    r"(?:[A-Fa-f0-9]{0,4}:){2,7}(?:[A-Fa-f0-9]{0,4}|(?:\d{1,3}\.){3}\d{1,3})"
    r"(?:%[A-Za-z0-9_.-]+)?"
    r"(?![A-Za-z0-9_:])"
)
_IPV4_CANDIDATE_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")

_SERIAL_KEYS = frozenset(
    {"serial", "serialno", "serial_no", "serialnumber", "ro.serialno", "ro.boot.serialno", "android_id", "imei"}
)
_TOKEN_KEYS = frozenset(
    {
        "token",
        "auth_token",
        "access_token",
        "refresh_token",
        "id_token",
        "session_token",
        "authorization",
        "api_key",
        "apikey",
        "password",
        "passwd",
        "secret",
        "client_secret",
    }
)
_EMAIL_KEYS = frozenset({"email", "user_email", "account_email"})
_TARGET_KEYS = frozenset({"target", "adb_target", "device_target"})

_GETPROP_LINE_RE = re.compile(r"^\[([^\]]+)\]: \[(.*)\]$")
_LOGCAT_FILTER_RE = re.compile(
    r"AndroidRuntime|SELinux|(?i:\bavc\b)|SurfaceFlinger|PackageManager|"
    r"Magisk|AndariumX|(?i:boot)|FATAL|E/|\sE\s+[^\s:]+\s*:"
)

_PATH_ARCH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("arm64-v8a", re.compile(r"(?:^|/)(?:arm64-v8a|arm64)(?:/|$)", re.IGNORECASE)),
    ("armeabi-v7a", re.compile(r"(?:^|/)(?:armeabi-v7a|armeabi)(?:/|$)", re.IGNORECASE)),
    ("x86_64", re.compile(r"(?:^|/)x86_64(?:/|$)", re.IGNORECASE)),
    ("x86", re.compile(r"(?:^|/)x86(?:/|$)", re.IGNORECASE)),
)
_EXPLICIT_API_RE = re.compile(
    r"(?im)^[ \t]*(?:ro\.build\.version\.sdk|sdk|api|api_level|android_api|target_sdk|version)[ \t]*=[ \t]*(\d{2})[ \t]*$"
)
_EXPLICIT_RELEASE_RE = re.compile(
    r"(?im)^[ \t]*(?:ro\.build\.version\.release|android_version|release|version_nice)[ \t]*=[ \t]*(\d{2})(?:\.\d+)*[ \t]*$"
)
_INLINE_API_RE = re.compile(r"(?i)\b(?:api|sdk)[ _=-]?(\d{2})\b")
_INLINE_ANDROID_REL_RE = re.compile(r"(?i)\bandroid[ _-]?(\d{2})\b")
_BUILD_TAG_RE = re.compile(r"\b(CP2A(?:\.[A-Za-z0-9._-]+)?)\b")

_CRITICAL_REPLACEMENT_MARKERS = (
    "vendor/lib/",
    "vendor/lib64/",
    "vendor/etc/init/",
    "libhwui",
    "vulkan.",
    "libegl",
    "gralloc",
)
_FORBIDDEN_SYSTEM_APK_RE = re.compile(
    r"^(?:SystemUI|Launcher3(?:QuickStep)?|framework-res)\.apk$",
    re.IGNORECASE,
)
_SETUPWIZARD_APK_RE = re.compile(r"^SetupWizard.*\.apk$", re.IGNORECASE)
_RISKY_APP_RE = re.compile(
    r"(?:SystemUI|SetupWizard|framework-res|Launcher|Settings)",
    re.IGNORECASE,
)
_STAGE1_FORBIDDEN_STAGED_RE = re.compile(
    r"(?:^|/)(?:SystemUI|SetupWizard|Launcher3|framework-res|vendor/|odm/|lineage-component-overrides\.xml)",
    re.IGNORECASE,
)
_STAGE1_CORE_APK_NAMES: dict[str, tuple[str, str]] = {
    "googleservicesframework": ("system_ext", "GoogleServicesFramework"),
    "prebuiltgmscore": ("product", "PrebuiltGmsCore"),
    "prebuiltgmscorevic": ("product", "PrebuiltGmsCore"),
    "gmscore": ("product", "PrebuiltGmsCore"),
    "gmscoreprebuilt": ("product", "PrebuiltGmsCore"),
    "phonesky": ("product", "Phonesky"),
}
_STAGE1_APK_PACKAGE_FALLBACK: dict[str, str] = {
    "googleservicesframework.apk": "com.google.android.gsf",
    "prebuiltgmscore.apk": "com.google.android.gms",
    "prebuiltgmscorevic.apk": "com.google.android.gms",
    "gmscore.apk": "com.google.android.gms",
    "gmscoreprebuilt.apk": "com.google.android.gms",
    "phonesky.apk": "com.android.vending",
}
_STAGE1_EXCLUDED_SYSCONFIG = frozenset(
    {
        "lineage-component-overrides.xml",
        "wellbeing.xml",
        "d2d_cable_migration_feature.xml",
    }
)


class DevCliError(RuntimeError):
    """Structured operational error raised by CLI commands."""


@dataclass(frozen=True)
class CommandResult:
    """Result of invoking an external command such as adb."""

    returncode: int
    stdout: str
    stderr: str


CommandRunner = Callable[[Sequence[str]], CommandResult]


def _default_runner(cmd: Sequence[str], timeout: int = 120) -> CommandResult:
    try:
        completed = subprocess.run(
            list(cmd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise DevCliError(f"Executable not found: {cmd[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DevCliError(f"Command timed out after {timeout}s: {cmd[0]}") from exc
    return CommandResult(completed.returncode, completed.stdout, completed.stderr)


def _utc_stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _replace_ipv6(match: re.Match[str]) -> str:
    candidate = match.group(0)
    try:
        ipaddress.IPv6Address(candidate)
    except ValueError:
        return candidate
    return "[REDACTED_IP]"


def _replace_ipv4(match: re.Match[str]) -> str:
    candidate = match.group(0)
    try:
        ipaddress.IPv4Address(candidate)
    except ValueError:
        return candidate
    return "[REDACTED_IP]"


def anonymize_text(text: str) -> str:
    """Redact IPs, emails, user paths, device serials, and auth tokens from text."""
    if not text:
        return text
    out = _BEARER_TOKEN_RE.sub(r"\1[REDACTED_TOKEN]", text)
    out = _AUTH_SCHEME_RE.sub(r"\1[REDACTED_TOKEN]", out)
    out = _KV_SECRET_RE.sub(r"\1\2[REDACTED_TOKEN]", out)
    out = _RO_SERIAL_RE.sub(r"\1[REDACTED_SERIAL]\3", out)
    out = _KV_SERIAL_RE.sub(r"\1\2[REDACTED_SERIAL]", out)
    out = _EMAIL_RE.sub("[REDACTED_EMAIL]", out)
    out = _WIN_USER_PATH_RE.sub(r"\1<user>", out)
    out = _POSIX_USER_PATH_RE.sub(r"\1<user>", out)
    out = _IPV6_CANDIDATE_RE.sub(_replace_ipv6, out)
    out = _IPV4_CANDIDATE_RE.sub(_replace_ipv4, out)
    return out


def anonymize_data(obj: Any) -> Any:
    """Recursively anonymize JSON-compatible data structures."""
    if isinstance(obj, str):
        return anonymize_text(obj)
    if isinstance(obj, list):
        return [anonymize_data(item) for item in obj]
    if isinstance(obj, tuple):
        return [anonymize_data(item) for item in obj]
    if isinstance(obj, dict):
        result: dict[str, Any] = {}
        for key, value in obj.items():
            raw_key = str(key)
            clean_key = anonymize_text(raw_key)
            key_norm = raw_key.strip().lower()
            if isinstance(value, str) and value:
                if key_norm in _SERIAL_KEYS:
                    result[clean_key] = "[REDACTED_SERIAL]"
                elif key_norm in _TOKEN_KEYS:
                    result[clean_key] = "[REDACTED_TOKEN]"
                elif key_norm in _EMAIL_KEYS:
                    result[clean_key] = "[REDACTED_EMAIL]"
                elif key_norm in _TARGET_KEYS:
                    result[clean_key] = "[REDACTED_TARGET]"
                else:
                    result[clean_key] = anonymize_text(value)
            else:
                result[clean_key] = anonymize_data(value)
        return result
    return obj


def is_local_network_target(target: str) -> tuple[bool, str]:
    """Validate that an ADB target is strictly a local/loopback/link-local IPv4:PORT."""
    if not isinstance(target, str) or not target:
        return False, "ADB target must be a non-empty IPv4:PORT string."
    if any(ch in _FORBIDDEN_TARGET_CHARS or ord(ch) < 32 for ch in target):
        return False, "ADB target contains disallowed whitespace, control, or shell characters."
    match = _TARGET_IPV4_RE.fullmatch(target)
    if not match:
        return False, "ADB target must match strict IPv4:PORT format (hostnames and missing ports are rejected)."
    host_str, port_str = match.groups()
    try:
        ip_obj = ipaddress.IPv4Address(host_str)
    except ValueError:
        return False, f"Invalid IPv4 address in ADB target: {host_str}"
    if port_str.startswith("0"):
        return False, "ADB target port must be an integer between 1 and 65535 without leading zeros."
    port = int(port_str)
    if not (1 <= port <= 65535):
        return False, f"ADB target port out of range (1-65535): {port}"
    if not any(ip_obj in network for network in _ALLOWED_IPV4_NETWORKS):
        return (
            False,
            f"Refusing non-local IPv4 target {host_str}: only RFC1918 private, loopback, or link-local addresses are allowed.",
        )
    return True, "OK"


def _require_local_target(target: str) -> None:
    ok, reason = is_local_network_target(target)
    if not ok:
        raise DevCliError(reason)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _parse_module_prop(path: Path) -> dict[str, str]:
    props: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="strict").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        props[key.strip()] = val.strip()
    return props


def _resolve_module_dir(module_dir: Path | None) -> Path:
    if module_dir is not None:
        return module_dir.resolve()
    candidates = (
        DEFAULT_PIXEL_EDITION_DIR / "magisk-module",
        DEFAULT_PIXEL_EDITION_DIR / "module",
        DEFAULT_PIXEL_EDITION_DIR,
    )
    for candidate in candidates:
        if (candidate / "module.prop").is_file():
            return candidate.resolve()
    return (DEFAULT_PIXEL_EDITION_DIR / "magisk-module").resolve()


def _check_validator_result(fn_name: str, result: Any) -> None:
    if result in (None, True, 0):
        return
    if result is False:
        raise DevCliError(f"Validation failed via {fn_name}.")
    if isinstance(result, int):
        raise DevCliError(f"Validation failed via {fn_name} (code {result}).")
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], bool):
        if not result[0]:
            raise DevCliError(f"Validation failed: {result[1]}")
        return
    if isinstance(result, (list, tuple)) and result:
        raise DevCliError(f"Validation errors: {'; '.join(str(x) for x in result)}")


def _invoke_validator(validator_path: Path, module_dir: Path, profile_path: Path) -> Any:
    if not validator_path.is_file():
        raise DevCliError(f"Pixel Edition validator not found: {validator_path}")
    spec = importlib.util.spec_from_file_location("andariumx_validate_pixel_edition", validator_path)
    if spec is None or spec.loader is None:
        raise DevCliError(f"Unable to load validator module: {validator_path}")
    module = importlib.util.module_from_spec(spec)
    added_path = str(validator_path.parent)
    sys_path_added = added_path not in sys.path
    if sys_path_added:
        sys.path.insert(0, added_path)
    try:
        spec.loader.exec_module(module)
        validate_all = getattr(module, "validate_all", None)
        if callable(validate_all):
            if not profile_path.is_file():
                raise DevCliError(f"Pixel Edition profile not found: {profile_path}")
            _check_validator_result("validate_all", validate_all(profile_path, module_dir))
            return module

        for fn_name in ("validate_module", "validate_pixel_edition", "validate"):
            func = getattr(module, fn_name, None)
            if not callable(func):
                continue
            params = list(inspect.signature(func).parameters.values())
            required = [
                p
                for p in params
                if p.default is inspect.Parameter.empty
                and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
            if len(required) == 0 and len(params) == 0:
                call_args: tuple[Any, ...] = ()
            elif len(required) <= 1:
                call_args = (module_dir,)
            else:
                continue
            try:
                result = func(*call_args)
            except SystemExit as exc:
                if exc.code not in (None, 0):
                    raise DevCliError(f"Validation failed via {fn_name} (exit {exc.code}).") from exc
                return module
            _check_validator_result(fn_name, result)
            return module
    finally:
        if sys_path_added and added_path in sys.path:
            sys.path.remove(added_path)

    completed = subprocess.run(
        [sys.executable, "-B", str(validator_path)],
        cwd=str(validator_path.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise DevCliError(f"Validator exited with {completed.returncode}: {detail}")
    return None


def _should_normalize_lf(rel_path: PurePosixPath) -> bool:
    return rel_path.name in TEXT_LF_NAMES or rel_path.suffix.lower() in TEXT_LF_SUFFIXES


def _is_executable_entry(rel_path: PurePosixPath, data: bytes) -> bool:
    if rel_path.suffix.lower() == ".sh":
        return True
    if data.startswith(b"#!"):
        return True
    parts_lower = [part.lower() for part in rel_path.parts[:-1]]
    if "bin" in parts_lower and rel_path.suffix.lower() not in {".prop", ".json", ".txt", ".md", ".xml"}:
        return True
    return False


def build_module(
    out_dir: Path = DEFAULT_OUT_DIR,
    module_dir: Path | None = None,
    validator_path: Path | None = None,
    profile_path: Path | None = None,
) -> dict[str, Any]:
    """Validate and package the Magisk module into a deterministic zip + .sha256."""
    resolved_module_dir = _resolve_module_dir(module_dir)
    resolved_validator = (validator_path or DEFAULT_VALIDATOR_PATH).resolve()
    resolved_profile = (profile_path or DEFAULT_PROFILE_PATH).resolve()

    if not resolved_module_dir.is_dir():
        raise DevCliError(f"Module directory not found: {resolved_module_dir}")
    module_prop_path = resolved_module_dir / "module.prop"
    if not module_prop_path.is_file():
        raise DevCliError(f"Missing module.prop in module directory: {resolved_module_dir}")

    validator_mod = _invoke_validator(resolved_validator, resolved_module_dir, resolved_profile)

    props = _parse_module_prop(module_prop_path)
    missing_keys = [key for key in REQUIRED_MODULE_PROP_KEYS if not props.get(key)]
    if missing_keys:
        raise DevCliError(f"module.prop missing required keys: {', '.join(missing_keys)}")
    if props.get("id") != MODULE_ID:
        raise DevCliError(f"module.prop id must be '{MODULE_ID}', got '{props.get('id')}'")

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / MODULE_ZIP_NAME
    sha_path = out_dir / f"{MODULE_ZIP_NAME}.sha256"

    external_builder = getattr(validator_mod, "build_deterministic_zip", None) if validator_mod is not None else None
    if callable(external_builder):
        digest, size_bytes = external_builder(resolved_module_dir, zip_path)
        with zipfile.ZipFile(zip_path, mode="r") as zf:
            file_count = len(zf.infolist())
        return {
            "zip_path": str(zip_path),
            "sha256_path": str(sha_path),
            "size_bytes": size_bytes,
            "sha256": digest,
            "file_count": file_count,
        }

    files: list[tuple[PurePosixPath, Path]] = []
    for item in resolved_module_dir.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(resolved_module_dir)
        if any(part in EXCLUDED_BUILD_NAMES for part in rel.parts):
            continue
        if item.suffix.lower() in EXCLUDED_BUILD_SUFFIXES:
            continue
        files.append((PurePosixPath(rel.as_posix()), item))
    files.sort(key=lambda pair: pair[0].as_posix())
    if not files:
        raise DevCliError(f"No module files found under {resolved_module_dir}")

    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel_posix, src_path in files:
            raw_bytes = src_path.read_bytes()
            if _should_normalize_lf(rel_posix):
                raw_bytes = raw_bytes.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            info = zipfile.ZipInfo(filename=rel_posix.as_posix(), date_time=DETERMINISTIC_ZIP_DATE)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o100755 if _is_executable_entry(rel_posix, raw_bytes) else 0o100644
            info.external_attr = mode << 16
            zf.writestr(info, raw_bytes)

    digest = _sha256_file(zip_path)
    sha_path.write_text(f"{digest}  {MODULE_ZIP_NAME}\n", encoding="utf-8", newline="\n")
    size_bytes = zip_path.stat().st_size
    return {
        "zip_path": str(zip_path),
        "sha256_path": str(sha_path),
        "size_bytes": size_bytes,
        "sha256": digest,
        "file_count": len(files),
    }


def _resolve_module_spec(module: str | None, zip_path: Path | None = None) -> dict[str, str]:
    key = module
    if key is None and zip_path is not None:
        if "gapps" in zip_path.name.lower():
            key = "gapps"
        elif zip_path.is_file() and zipfile.is_zipfile(zip_path):
            try:
                with zipfile.ZipFile(zip_path, "r") as zf:
                    if "module.prop" in zf.namelist():
                        prop_text = zf.read("module.prop").decode("utf-8", errors="replace")
                        for line in prop_text.splitlines():
                            if line.strip() == f"id={GAPPS_MODULE_ID}":
                                key = "gapps"
                                break
            except (zipfile.BadZipFile, OSError):
                pass
    resolved = key or "pixel"
    if resolved not in _MODULE_SPECS:
        raise DevCliError(f"Unsupported module '{resolved}' (expected one of: {', '.join(sorted(_MODULE_SPECS))}).")
    return _MODULE_SPECS[resolved]


def _adb_connect_and_check(
    target: str,
    adb_bin: str,
    runner: CommandRunner,
    require_root: bool,
    offline_retries: int = DEFAULT_OFFLINE_RETRIES,
    retry_delay: float = DEFAULT_OFFLINE_RETRY_DELAY,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> None:
    _require_local_target(target)
    connect_res = runner([adb_bin, "connect", target])
    if connect_res.returncode != 0:
        detail = anonymize_text((connect_res.stderr or connect_res.stdout).strip())
        raise DevCliError(f"adb connect failed (exit {connect_res.returncode}): {detail}")

    def _get_state() -> tuple[int, str, str]:
        res = runner([adb_bin, "-s", target, "get-state"])
        out_state = (res.stdout or "").strip().lower()
        err_text = (res.stderr or "").strip().lower()
        return res.returncode, out_state, err_text

    rc, state, err_text = _get_state()
    combined = f"{state} {err_text}".strip()

    if rc != 0 or state != "device":
        if "unauthorized" in combined:
            raise DevCliError(
                "ADB device state is 'unauthorized'. Approve the RSA debugging prompt on Android; auth is never bypassed."
            )
        if "offline" in combined:
            recovered = False
            for _ in range(max(0, offline_retries)):
                runner([adb_bin, "disconnect", target])
                sleep_fn(retry_delay)
                retry_conn = runner([adb_bin, "connect", target])
                if retry_conn.returncode == 0:
                    rc, state, err_text = _get_state()
                    combined = f"{state} {err_text}".strip()
                    if rc == 0 and state == "device":
                        recovered = True
                        break
                    if "unauthorized" in combined:
                        raise DevCliError(
                            "ADB device state is 'unauthorized'. Approve the RSA debugging prompt on Android; auth is never bypassed."
                        )
            if not recovered:
                raise DevCliError(
                    "ADB device state remained 'offline' after disconnect/reconnect retries. "
                    "Wait for Android to finish rebooting or restart ADB over network in AndariumX Settings "
                    "(this is a transport/session state, not an RSA authorization refusal)."
                )
        else:
            shown = anonymize_text(state or err_text or "unknown")
            raise DevCliError(
                f"ADB device state is '{shown}' (expected 'device')."
            )

    if require_root:
        id_res = runner([adb_bin, "-s", target, "shell", "su", "-c", "id"])
        id_out = f"{id_res.stdout}\n{id_res.stderr}"
        if id_res.returncode != 0 or "uid=0" not in id_out:
            raise DevCliError(
                "Root check failed: 'su -c id' did not report uid=0. Grant root access in Magisk and retry."
            )


def deploy_module(
    target: str,
    zip_path: Path | None = None,
    reboot: bool = False,
    adb_bin: str = DEFAULT_ADB_BIN,
    runner: CommandRunner | None = None,
    module: str | None = None,
) -> dict[str, Any]:
    """Push, install, verify, and clean up a Magisk module on an authorized local device."""
    active_runner = runner or _default_runner
    spec = _resolve_module_spec(module, zip_path)
    resolved_zip = zip_path if zip_path is not None else DEFAULT_OUT_DIR / spec["zip_name"]
    if not resolved_zip.is_file():
        raise DevCliError(f"Module zip not found: {resolved_zip}")
    if not zipfile.is_zipfile(resolved_zip):
        raise DevCliError(f"File is not a valid zip archive: {resolved_zip}")

    _adb_connect_and_check(target, adb_bin, active_runner, require_root=True)

    remote_tmp = spec["remote_tmp"]
    remote_dir = spec["remote_dir"]
    remote_update_dir = spec["remote_update_dir"]

    push_res = active_runner([adb_bin, "-s", target, "push", str(resolved_zip), remote_tmp])
    if push_res.returncode != 0:
        detail = anonymize_text((push_res.stderr or push_res.stdout).strip())
        raise DevCliError(f"adb push failed: {detail}")

    try:
        install_res = active_runner(
            [adb_bin, "-s", target, "shell", f'su -c "magisk --install-module {remote_tmp}"']
        )
        if install_res.returncode != 0:
            detail = anonymize_text((install_res.stderr or install_res.stdout).strip())
            raise DevCliError(f"Magisk install failed: {detail}")

        verify_cmd = (
            f'su -c "test -f {remote_dir}/module.prop || test -f {remote_update_dir}/module.prop"'
        )
        verify_res = active_runner([adb_bin, "-s", target, "shell", verify_cmd])
        if verify_res.returncode != 0:
            raise DevCliError(
                f"Post-install verification failed: module.prop not found in {remote_dir} or {remote_update_dir}."
            )
    finally:
        cleanup_res = active_runner([adb_bin, "-s", target, "shell", f"rm -f {remote_tmp}"])

    rebooted = False
    if reboot:
        reboot_res = active_runner([adb_bin, "-s", target, "shell", 'su -c "svc power reboot"'])
        if reboot_res.returncode != 0:
            detail = anonymize_text((reboot_res.stderr or reboot_res.stdout).strip())
            raise DevCliError(f"Module installed, but reboot command failed: {detail}")
        rebooted = True

    return {
        "module_id": spec["id"],
        "installed": True,
        "verified": True,
        "temp_cleaned": cleanup_res.returncode == 0,
        "rebooted": rebooted,
        "zip_name": resolved_zip.name,
    }


def _parse_getprop(text: str) -> dict[str, str]:
    props: dict[str, str] = {}
    for line in text.splitlines():
        match = _GETPROP_LINE_RE.match(line.strip())
        if match:
            props[match.group(1)] = match.group(2)
    return props


def _parse_memory_mib(free_output: str, meminfo_output: str = "") -> int | None:
    for line in free_output.splitlines():
        parts = line.split()
        if parts and parts[0].lower().startswith("mem:") and len(parts) >= 2:
            try:
                return int(parts[1])
            except ValueError:
                pass
    for line in meminfo_output.splitlines():
        if line.lower().startswith("memtotal:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    return int(parts[1]) // 1024
                except ValueError:
                    pass
    return None


def _normalize_module_state(raw: str) -> str:
    value = raw.strip().lower()
    allowed = {"active", "disabled", "pending_install", "pending_remove", "absent", "installed", "enabled"}
    if value in {"installed", "enabled"}:
        return "active"
    if value in allowed:
        return value
    return "unknown"


def _evaluate_doctor_checks(telemetry: Mapping[str, Any]) -> dict[str, Any]:
    raw_props = telemetry.get("props")
    props: dict[str, str] = (
        {str(k): str(v) for k, v in raw_props.items()} if isinstance(raw_props, Mapping) else {}
    )
    for hal_key in REQUIRED_HALS:
        if hal_key not in props and hal_key in telemetry:
            props[hal_key] = str(telemetry[hal_key])

    model = props.get("ro.product.model", str(telemetry.get("model", "")))
    manufacturer = props.get("ro.product.manufacturer", str(telemetry.get("manufacturer", "")))
    device = props.get("ro.product.device", str(telemetry.get("device", "")))
    edition = props.get("ro.andariumx.edition", "")
    if isinstance(telemetry.get("identity_applied"), bool):
        identity_applied = telemetry["identity_applied"]
    else:
        identity_applied = edition.lower() == "pixel" or (
            manufacturer.lower() == "google" and "pixel" in model.lower()
        )

    mem_total_raw = telemetry.get("memory_total_mib")
    mem_total_mib: int | None
    if isinstance(mem_total_raw, (int, float)):
        mem_total_mib = int(mem_total_raw)
    elif isinstance(mem_total_raw, str) and mem_total_raw.isdigit():
        mem_total_mib = int(mem_total_raw)
    else:
        mem_total_mib = None
    memory_ok = mem_total_mib is not None and mem_total_mib >= MIN_MEMORY_MIB

    selinux_mode = str(telemetry.get("selinux", "unknown")).strip()
    selinux_enforcing = selinux_mode.lower() == "enforcing"

    hal_details: dict[str, dict[str, Any]] = {}
    hals_intact = True
    for key, expected in REQUIRED_HALS.items():
        actual = props.get(key, "")
        matched = actual == expected
        if not matched:
            hals_intact = False
        hal_details[key] = {"expected": expected, "actual": actual, "ok": matched}

    module_state = _normalize_module_state(str(telemetry.get("module_state", "unknown")))
    boot_attempts_raw = telemetry.get("boot_attempts")
    boot_attempts: int | None
    if isinstance(boot_attempts_raw, (int, float)) and not isinstance(boot_attempts_raw, bool):
        boot_attempts = int(boot_attempts_raw)
    elif isinstance(boot_attempts_raw, str) and boot_attempts_raw.isdigit():
        boot_attempts = int(boot_attempts_raw)
    else:
        boot_attempts = None

    gapps_status_raw = telemetry.get("gapps_status")
    gapps_status: dict[str, Any] = dict(gapps_status_raw) if isinstance(gapps_status_raw, Mapping) else {}

    checks = {
        "identity_applied": identity_applied,
        "memory_ok": memory_ok,
        "selinux_enforcing": selinux_enforcing,
        "hals_intact": hals_intact,
        "module_state": module_state,
    }
    if not (hals_intact and selinux_enforcing and memory_ok):
        overall = "FAIL"
    elif identity_applied and module_state == "active":
        overall = "PASS"
    else:
        overall = "WARN"

    return {
        "overall": overall,
        "checks": checks,
        "hals": hal_details,
        "memory_total_mib": mem_total_mib,
        "memory_threshold_mib": MIN_MEMORY_MIB,
        "selinux_mode": selinux_mode,
        "cpu_count": telemetry.get("cpu_count"),
        "magisk_version": telemetry.get("magisk_version", "unknown"),
        "boot_attempts": boot_attempts,
        "andariumx": {
            "edition": props.get("ro.andariumx.edition", ""),
            "version": props.get("ro.andariumx.version", ""),
        },
        "gapps_status": gapps_status,
        "product": {
            "manufacturer": manufacturer,
            "model": model,
            "device": device,
        },
        "source": telemetry.get("source", "fallback"),
    }


def _extract_diag_json(payload: Mapping[str, Any]) -> dict[str, Any]:
    props_raw = payload.get("props")
    props: dict[str, str] = {}
    if isinstance(props_raw, Mapping):
        props = {str(k): str(v) for k, v in props_raw.items()}
    elif isinstance(payload.get("properties"), Mapping):
        props = {str(k): str(v) for k, v in payload["properties"].items()}

    # Map native andariumx-diag sections into canonical property names.
    ro_product = payload.get("ro_product")
    if isinstance(ro_product, Mapping):
        for field in ("manufacturer", "brand", "model", "marketname", "device", "name", "board"):
            val = ro_product.get(field)
            if val is not None and f"ro.product.{field}" not in props:
                props[f"ro.product.{field}"] = str(val)

    ro_andariumx = payload.get("ro_andariumx")
    if isinstance(ro_andariumx, Mapping):
        for field in ("edition", "version", "reference_model", "reference_soc", "virtual"):
            val = ro_andariumx.get(field)
            if val is not None and f"ro.andariumx.{field}" not in props:
                props[f"ro.andariumx.{field}"] = str(val)

    gfx = payload.get("graphics_renderer")
    if isinstance(gfx, Mapping):
        if gfx.get("egl") is not None and "ro.hardware.egl" not in props:
            props["ro.hardware.egl"] = str(gfx["egl"])
        if gfx.get("vulkan") is not None and "ro.hardware.vulkan" not in props:
            props["ro.hardware.vulkan"] = str(gfx["vulkan"])

    for key in (
        *REQUIRED_HALS.keys(),
        "ro.product.model",
        "ro.product.manufacturer",
        "ro.product.device",
        "ro.product.brand",
        "ro.andariumx.edition",
    ):
        if key not in props and key in payload:
            props[key] = str(payload[key])

    mem_total: int | None = None
    for section_key in ("memory", "memory_mb"):
        mem_obj = payload.get(section_key)
        if isinstance(mem_obj, Mapping):
            for k in ("total_mib", "total_mb", "mem_total_mib", "total"):
                val = mem_obj.get(k)
                if isinstance(val, (int, float)):
                    mem_total = int(val)
                    break
        if mem_total is not None:
            break
    if mem_total is None:
        for k in ("memory_total_mib", "mem_total_mb", "memory_mib"):
            val = payload.get(k)
            if isinstance(val, (int, float)):
                mem_total = int(val)
                break

    selinux_obj = payload.get("selinux")
    if isinstance(selinux_obj, Mapping):
        selinux = str(selinux_obj.get("mode", selinux_obj.get("state", "unknown")))
    else:
        selinux = str(payload.get("selinux", payload.get("getenforce", "unknown")))

    module_obj = payload.get("module_state")
    boot_attempts: int | None = None
    if isinstance(module_obj, Mapping):
        raw_ba = module_obj.get("boot_attempts")
        if isinstance(raw_ba, (int, float)) and not isinstance(raw_ba, bool):
            boot_attempts = int(raw_ba)
        elif isinstance(raw_ba, str) and raw_ba.isdigit():
            boot_attempts = int(raw_ba)
        if module_obj.get("disabled_flag") is True:
            module_state = "disabled"
        elif module_obj.get("enabled") is True:
            module_state = "active"
        elif "state" in module_obj:
            module_state = str(module_obj.get("state", "unknown"))
        else:
            module_state = "absent"
    elif isinstance(payload.get("module"), Mapping):
        module_state = str(payload["module"].get("state", "unknown"))
    else:
        module_state = str(payload.get("module_state", "unknown"))

    gapps_status_raw = payload.get("gapps_status")
    gapps_status = dict(gapps_status_raw) if isinstance(gapps_status_raw, Mapping) else {}

    return {
        "source": "andariumx-diag",
        "props": props,
        "memory_total_mib": mem_total,
        "cpu_count": payload.get("cpu_count", payload.get("nproc")),
        "selinux": selinux,
        "magisk_version": str(payload.get("magisk_version", payload.get("magisk", "unknown"))),
        "module_state": module_state,
        "boot_attempts": boot_attempts,
        "gapps_status": gapps_status,
        "identity_applied": payload.get("identity_applied") if isinstance(payload.get("identity_applied"), bool) else None,
        "raw_diag": dict(payload),
    }


def _collect_doctor_fallback(target: str, adb_bin: str, runner: CommandRunner) -> dict[str, Any]:
    getprop_res = runner([adb_bin, "-s", target, "shell", "getprop"])
    props = _parse_getprop(getprop_res.stdout) if getprop_res.returncode == 0 else {}

    free_res = runner([adb_bin, "-s", target, "shell", "free", "-m"])
    meminfo_out = ""
    mem_total = _parse_memory_mib(free_res.stdout) if free_res.returncode == 0 else None
    if mem_total is None:
        meminfo_res = runner([adb_bin, "-s", target, "shell", "cat", "/proc/meminfo"])
        meminfo_out = meminfo_res.stdout if meminfo_res.returncode == 0 else ""
        mem_total = _parse_memory_mib("", meminfo_out)

    nproc_res = runner([adb_bin, "-s", target, "shell", "nproc"])
    cpu_count: int | None = None
    if nproc_res.returncode == 0 and nproc_res.stdout.strip().isdigit():
        cpu_count = int(nproc_res.stdout.strip())

    selinux_res = runner([adb_bin, "-s", target, "shell", "getenforce"])
    selinux = selinux_res.stdout.strip() if selinux_res.returncode == 0 and selinux_res.stdout.strip() else "unknown"

    magisk_res = runner([adb_bin, "-s", target, "shell", 'su -c "magisk -v"'])
    magisk_version = (
        magisk_res.stdout.strip() if magisk_res.returncode == 0 and magisk_res.stdout.strip() else "unknown"
    )

    state_cmd = (
        f'su -c "if [ -d {REMOTE_MODULE_DIR} ]; then '
        f"if [ -f {REMOTE_MODULE_DIR}/disable ]; then echo disabled; "
        f"elif [ -f {REMOTE_MODULE_DIR}/remove ]; then echo pending_remove; "
        f"else echo active; fi; "
        f'elif [ -d {REMOTE_MODULE_UPDATE_DIR} ]; then echo pending_install; '
        f'else echo absent; fi"'
    )
    mod_res = runner([adb_bin, "-s", target, "shell", state_cmd])
    module_state = mod_res.stdout.strip() if mod_res.returncode == 0 else "unknown"

    ba_res = runner([adb_bin, "-s", target, "shell", 'su -c "cat /data/adb/andariumx/boot_attempts 2>/dev/null || echo 0"'])
    boot_attempts = int(ba_res.stdout.strip()) if ba_res.returncode == 0 and ba_res.stdout.strip().isdigit() else None

    gba_res = runner([adb_bin, "-s", target, "shell", 'su -c "cat /data/adb/andariumx/gapps_boot_attempts 2>/dev/null || echo 0"'])
    gapps_boot_attempts = int(gba_res.stdout.strip()) if gba_res.returncode == 0 and gba_res.stdout.strip().isdigit() else 0

    g_pkgs: dict[str, dict[str, Any]] = {}
    for pkg in STAGE1_GAPPS_PACKAGES:
        p_res = runner([adb_bin, "-s", target, "shell", "pm", "path", pkg])
        installed = p_res.returncode == 0 and bool(p_res.stdout.strip())
        g_pkgs[pkg] = {
            "installed": installed,
            "enabled": installed,
            "version_name": "",
            "privileged_permissions_granted": None,
        }

    return {
        "source": "shell-fallback",
        "props": props,
        "memory_total_mib": mem_total,
        "cpu_count": cpu_count,
        "selinux": selinux,
        "magisk_version": magisk_version,
        "module_state": module_state,
        "boot_attempts": boot_attempts,
        "gapps_status": {
            "module_id": GAPPS_MODULE_ID,
            "gapps_boot_attempts": gapps_boot_attempts,
            "packages": g_pkgs,
            "selinux_avc_denials": [],
        },
    }


def _render_doctor_markdown(report: Mapping[str, Any]) -> str:
    checks = report["checks"]
    hals = report["hals"]
    product = report.get("product", {}) if isinstance(report.get("product"), Mapping) else {}
    andx = report.get("andariumx", {}) if isinstance(report.get("andariumx"), Mapping) else {}
    gapps = report.get("gapps_status", {}) if isinstance(report.get("gapps_status"), Mapping) else {}
    lines = [
        "# AndariumX Doctor Report",
        "",
        f"- **Timestamp (UTC):** `{report['timestamp_utc']}`",
        f"- **Overall:** `{report['overall']}`",
        f"- **Source:** `{report['source']}`",
        f"- **Target:** `{report['target']}`",
        f"- **ro.product.model:** `{product.get('model', '')}`",
        f"- **ro.andariumx.edition:** `{andx.get('edition', '')}`",
        f"- **ro.andariumx.version:** `{andx.get('version', '')}`",
        f"- **boot_attempts:** `{report.get('boot_attempts')}`",
        f"- **Memory (MiB):** `{report['memory_total_mib']}` (threshold `>= {report['memory_threshold_mib']}`)",
        f"- **CPUs:** `{report['cpu_count']}`",
        f"- **SELinux:** `{report['selinux_mode']}`",
        f"- **Magisk:** `{report['magisk_version']}`",
        "",
        "## Health Checks",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| `identity_applied` | `{checks['identity_applied']}` |",
        f"| `memory_ok` | `{checks['memory_ok']}` |",
        f"| `selinux_enforcing` | `{checks['selinux_enforcing']}` |",
        f"| `hals_intact` | `{checks['hals_intact']}` |",
        f"| `module_state` | `{checks['module_state']}` |",
        "",
        "## Required HAL Properties",
        "",
        "| Property | Expected | Actual | OK |",
        "| --- | --- | --- | --- |",
    ]
    for key, info in hals.items():
        lines.append(f"| `{key}` | `{info['expected']}` | `{info['actual']}` | `{info['ok']}` |")

    if gapps:
        pkgs = gapps.get("packages", {}) if isinstance(gapps.get("packages"), Mapping) else {}
        avc_lines = gapps.get("selinux_avc_denials", [])
        lines.extend(
            [
                "",
                "## GApps Status (Stage 1)",
                "",
                f"- **module_id:** `{gapps.get('module_id', GAPPS_MODULE_ID)}`",
                f"- **module_enabled:** `{gapps.get('module_enabled', 'unknown')}`",
                f"- **gapps_boot_attempts:** `{gapps.get('gapps_boot_attempts', 0)}`",
                f"- **selinux_avc_denials:** `{len(avc_lines) if isinstance(avc_lines, list) else 0}`",
                "",
                "| Package | Installed | Enabled | Version | Granted perms |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for pkg in STAGE1_GAPPS_PACKAGES:
            info = pkgs.get(pkg, {}) if isinstance(pkgs.get(pkg), Mapping) else {}
            lines.append(
                f"| `{pkg}` | `{info.get('installed', False)}` | `{info.get('enabled', False)}` "
                f"| `{info.get('version_name', '')}` | `{info.get('privileged_permissions_granted')}` |"
            )
        if isinstance(avc_lines, list) and avc_lines:
            lines.append("")
            lines.append("### Recent GApps/priv_app SELinux AVC Denials")
            lines.append("")
            for line in avc_lines[:15]:
                lines.append(f"- `{line}`")
    lines.append("")
    return "\n".join(lines)


def run_doctor(
    target: str,
    out_dir: Path = DEFAULT_REPORTS_DIR,
    adb_bin: str = DEFAULT_ADB_BIN,
    runner: CommandRunner | None = None,
) -> dict[str, Any]:
    """Run device health diagnostics and write anonymized JSON and Markdown reports."""
    active_runner = runner or _default_runner
    _adb_connect_and_check(target, adb_bin, active_runner, require_root=False)

    diag_res = active_runner([adb_bin, "-s", target, "shell", f'su -c "{REMOTE_DIAG_BIN}"'])
    telemetry: dict[str, Any] | None = None
    if diag_res.returncode == 0 and diag_res.stdout.strip():
        try:
            parsed = json.loads(diag_res.stdout)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, Mapping):
            telemetry = _extract_diag_json(parsed)
            # Native andariumx-diag reports EGL/Vulkan separately; fetch any missing required HAL prop.
            for hal_key in REQUIRED_HALS:
                if not telemetry["props"].get(hal_key):
                    prop_res = active_runner([adb_bin, "-s", target, "shell", "getprop", hal_key])
                    if prop_res.returncode == 0 and prop_res.stdout.strip():
                        telemetry["props"][hal_key] = prop_res.stdout.strip()

    if telemetry is None:
        telemetry = _collect_doctor_fallback(target, adb_bin, active_runner)

    evaluated = _evaluate_doctor_checks(telemetry)
    timestamp = _utc_stamp()
    raw_report: dict[str, Any] = {
        "timestamp_utc": timestamp,
        "target": target,
        **evaluated,
    }
    clean_report: dict[str, Any] = anonymize_data(raw_report)
    clean_md = anonymize_text(_render_doctor_markdown(clean_report))

    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"doctor-{timestamp}.json"
    md_path = out_dir / f"doctor-{timestamp}.md"
    json_path.write_text(json.dumps(clean_report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(clean_md, encoding="utf-8", newline="\n")

    return {
        "overall": clean_report["overall"],
        "checks": clean_report["checks"],
        "json_path": str(json_path),
        "md_path": str(md_path),
        "source": clean_report["source"],
    }


def rollback_module(
    target: str,
    action: str,
    reboot: bool = False,
    adb_bin: str = DEFAULT_ADB_BIN,
    runner: CommandRunner | None = None,
    module: str = "pixel",
) -> dict[str, Any]:
    """Disable or schedule removal of a Magisk module on a local authorized device."""
    if action not in {"disable", "remove"}:
        raise DevCliError(f"Unsupported rollback action: {action}")
    spec = _resolve_module_spec(module)
    remote_dir = spec["remote_dir"]
    remote_update_dir = spec["remote_update_dir"]
    active_runner = runner or _default_runner
    _adb_connect_and_check(target, adb_bin, active_runner, require_root=True)

    if action == "disable":
        cmd = f'su -c "touch {remote_dir}/disable"'
    else:
        cmd = (
            f'su -c "if [ -d {remote_dir} ]; then touch {remote_dir}/remove; fi; '
            f'rm -rf {remote_update_dir}"'
        )
    res = active_runner([adb_bin, "-s", target, "shell", cmd])
    if res.returncode != 0:
        detail = anonymize_text((res.stderr or res.stdout).strip())
        raise DevCliError(f"Rollback '{action}' failed: {detail}")

    rebooted = False
    if reboot:
        reboot_res = active_runner([adb_bin, "-s", target, "shell", 'su -c "svc power reboot"'])
        if reboot_res.returncode != 0:
            detail = anonymize_text((reboot_res.stderr or reboot_res.stdout).strip())
            raise DevCliError(f"Rollback succeeded, but reboot command failed: {detail}")
        rebooted = True

    return {"module_id": spec["id"], "action": action, "success": True, "rebooted": rebooted}


def collect_logcat(
    target: str,
    lines: int = DEFAULT_LOGCAT_LINES,
    out_dir: Path = DEFAULT_REPORTS_DIR,
    adb_bin: str = DEFAULT_ADB_BIN,
    runner: CommandRunner | None = None,
) -> dict[str, Any]:
    """Capture, filter, anonymize, and save relevant logcat lines."""
    if not (1 <= lines <= MAX_LOGCAT_LINES):
        raise DevCliError(f"--lines must be between 1 and {MAX_LOGCAT_LINES}.")
    active_runner = runner or _default_runner
    _adb_connect_and_check(target, adb_bin, active_runner, require_root=False)

    res = active_runner([adb_bin, "-s", target, "logcat", "-d", "-t", str(lines)])
    if res.returncode != 0:
        detail = anonymize_text((res.stderr or res.stdout).strip())
        raise DevCliError(f"adb logcat failed: {detail}")

    all_lines = res.stdout.splitlines()
    matched = [line for line in all_lines if _LOGCAT_FILTER_RE.search(line)]
    anonymized_content = anonymize_text("\n".join(matched))
    if anonymized_content:
        anonymized_content += "\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = _utc_stamp()
    out_path = out_dir / f"andariumx-{timestamp}.logcat.txt"
    out_path.write_text(anonymized_content, encoding="utf-8", newline="\n")

    return {
        "out_path": str(out_path),
        "total_lines": len(all_lines),
        "matched_lines": len(matched),
    }


def _is_unsafe_zip_path(name: str) -> bool:
    if "\0" in name or "\\" in name:
        return True
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return True
    posix = PurePosixPath(name)
    return ".." in posix.parts


def _detect_arches_from_path(path_str: str, arches: set[str]) -> None:
    normalized = path_str.replace("\\", "/")
    for arch, pattern in _PATH_ARCH_PATTERNS:
        if pattern.search(normalized):
            arches.add(arch)


def _inspect_elf_stream(stream: io.BufferedIOBase | Any, check_alignment: bool) -> dict[str, Any]:
    """Parse ELF header and (for ELF64) PT_LOAD alignment without reading the entire binary."""
    header = stream.read(64)
    if len(header) < 20 or header[:4] != ELF_MAGIC:
        return {"is_elf": False}
    ei_class = header[4]
    ei_data = header[5]
    if ei_data == ELF_DATA_LE:
        endian = "<"
    elif ei_data == ELF_DATA_BE:
        endian = ">"
    else:
        return {"is_elf": True, "arch": None, "class": ei_class, "aligned_4k": None, "error": "invalid EI_DATA"}

    (e_machine,) = struct.unpack_from(f"{endian}H", header, 18)
    arch = ELF_MACHINE_TO_ARCH.get(e_machine)
    result: dict[str, Any] = {
        "is_elf": True,
        "arch": arch,
        "class": ei_class,
        "aligned_4k": None,
        "pt_load_checked": 0,
        "bad_align": [],
    }
    if not check_alignment or ei_class != ELF_CLASS_64:
        return result
    if len(header) < 64:
        result["error"] = "truncated ELF64 header"
        return result

    (e_phoff,) = struct.unpack_from(f"{endian}Q", header, 32)
    e_phentsize, e_phnum = struct.unpack_from(f"{endian}HH", header, 54)
    if e_phnum == 0 or e_phentsize < 56:
        result["aligned_4k"] = True
        return result

    end_offset = e_phoff + (e_phnum * e_phentsize)
    if end_offset > MAX_ELF_HEADER_REGION:
        result["error"] = "program header table exceeds safe inspection limit"
        return result

    buf = bytearray(header)
    if len(buf) < end_offset:
        extra = stream.read(end_offset - len(buf))
        buf.extend(extra)
    if len(buf) < end_offset:
        result["error"] = "truncated ELF64 program header table"
        return result

    bad_align: list[int] = []
    checked = 0
    for idx in range(e_phnum):
        off = e_phoff + (idx * e_phentsize)
        (p_type,) = struct.unpack_from(f"{endian}I", buf, off)
        if p_type != PT_LOAD:
            continue
        checked += 1
        (p_align,) = struct.unpack_from(f"{endian}Q", buf, off + 48)
        if p_align != 0 and (p_align < MIN_PAGE_ALIGN or p_align % MIN_PAGE_ALIGN != 0):
            bad_align.append(p_align)
    result["pt_load_checked"] = checked
    result["bad_align"] = bad_align
    result["aligned_4k"] = len(bad_align) == 0
    return result


def _scan_version_indicators(
    text: str,
    explicit_apis: set[int],
    explicit_releases: set[int],
    inferred_apis: set[int],
    inferred_releases: set[int],
    build_tags: set[str],
) -> None:
    for match in _EXPLICIT_API_RE.finditer(text):
        api = int(match.group(1))
        if 19 <= api <= 45:
            explicit_apis.add(api)
    for match in _EXPLICIT_RELEASE_RE.finditer(text):
        rel = int(match.group(1))
        if 9 <= rel <= 25:
            explicit_releases.add(rel)
    for match in _INLINE_API_RE.finditer(text):
        api = int(match.group(1))
        if 19 <= api <= 45:
            inferred_apis.add(api)
    for match in _INLINE_ANDROID_REL_RE.finditer(text):
        rel = int(match.group(1))
        if 9 <= rel <= 25:
            inferred_releases.add(rel)
    for match in _BUILD_TAG_RE.finditer(text):
        build_tags.add(match.group(1))


def inspect_gapps(zip_path: Path, strict: bool = False) -> dict[str, Any]:
    """Perform an offline pre-flight compatibility inspection of a Phase 4 GApps zip."""
    blockers: list[str] = []
    warnings: list[str] = []
    arches: set[str] = set()
    explicit_apis: set[int] = set()
    explicit_releases: set[int] = set()
    inferred_apis: set[int] = set()
    inferred_releases: set[int] = set()
    build_tags: set[str] = set()
    priv_app_apks: list[str] = []
    privapp_permissions_xml: list[str] = []
    sysconfig_xml: list[str] = []
    apex_packages: list[str] = []
    forbidden_replacements: list[str] = []
    critical_replacements: list[str] = []
    risky_replacements: list[str] = []
    aligned_so_count = 0
    misaligned_so: list[dict[str, Any]] = []
    compressed_so_entries: list[str] = []
    uninspectable_so_entries: list[str] = []
    traversal_entries: list[str] = []

    def _finalize(corrupt_reason: str | None = None) -> dict[str, Any]:
        if corrupt_reason:
            blockers.append(corrupt_reason)
        if blockers:
            verdict = "BLOCKER"
        elif warnings:
            verdict = "WARNING"
        else:
            verdict = "COMPATIBLE"
        return {
            "path": anonymize_text(str(zip_path)),
            "file_name": zip_path.name,
            "verdict": verdict,
            "blockers": blockers,
            "warnings": warnings,
            "architectures": sorted(arches),
            "android_api_indicators": {
                "explicit_api_levels": sorted(explicit_apis),
                "explicit_releases": sorted(explicit_releases),
                "inferred_api_levels": sorted(inferred_apis),
                "inferred_releases": sorted(inferred_releases),
                "build_tags": sorted(build_tags),
            },
            "alignment": {
                "aligned_4k_so_count": aligned_so_count,
                "misaligned_so": misaligned_so,
                "compressed_nested_so": compressed_so_entries,
                "uninspectable_so": uninspectable_so_entries,
            },
            "priv_app_apks": sorted(priv_app_apks),
            "privapp_permissions_xml": sorted(privapp_permissions_xml),
            "sysconfig_xml": sorted(sysconfig_xml),
            "apex_packages": sorted(apex_packages),
            "critical_replacements": sorted(set(critical_replacements)),
            "forbidden_replacements": sorted(set(forbidden_replacements)),
            "risky_replacements": sorted(set(risky_replacements)),
            "path_traversal_entries": sorted(traversal_entries),
        }

    if not zip_path.is_file():
        return _finalize(f"Archive does not exist or is not a file: {zip_path.name}")

    _scan_version_indicators(
        zip_path.name, explicit_apis, explicit_releases, inferred_apis, inferred_releases, build_tags
    )

    try:
        zf = zipfile.ZipFile(zip_path, mode="r")
    except (zipfile.BadZipFile, OSError) as exc:
        return _finalize(f"Corrupt or unreadable zip archive: {exc}")

    with zf:
        try:
            bad_member = zf.testzip()
        except (zipfile.BadZipFile, RuntimeError, OSError, ValueError) as exc:
            return _finalize(f"Zip integrity check failed: {exc}")
        if bad_member is not None:
            return _finalize(f"Corrupt CRC detected in archive entry: {bad_member}")

        for info in zf.infolist():
            name = info.filename
            if _is_unsafe_zip_path(name):
                traversal_entries.append(name)
                continue
            if info.is_dir():
                continue

            lower_name = name.lower()
            posix = PurePosixPath(name)
            parts_lower = [part.lower() for part in posix.parts]
            base_lower = posix.name.lower()

            _detect_arches_from_path(name, arches)

            if "priv-app" in parts_lower and base_lower.endswith(".apk"):
                priv_app_apks.append(name)
            if base_lower.startswith(("privapp-permissions", "privapp_allowlist")) and base_lower.endswith(".xml"):
                privapp_permissions_xml.append(name)
            if "sysconfig" in parts_lower and base_lower.endswith(".xml"):
                sysconfig_xml.append(name)
            if base_lower.endswith(".apex"):
                apex_packages.append(name)

            if any(marker in lower_name for marker in _CRITICAL_REPLACEMENT_MARKERS):
                critical_replacements.append(name)
            elif ("app" in parts_lower or "priv-app" in parts_lower or "framework" in parts_lower) and _FORBIDDEN_SYSTEM_APK_RE.match(posix.name):
                forbidden_replacements.append(name)
            elif ("app" in parts_lower or "priv-app" in parts_lower) and _SETUPWIZARD_APK_RE.match(posix.name):
                if strict:
                    forbidden_replacements.append(name)
                else:
                    risky_replacements.append(name)
            elif (base_lower.endswith((".apk", ".jar")) or "app" in parts_lower or "priv-app" in parts_lower or "framework" in parts_lower) and _RISKY_APP_RE.search(posix.name):
                risky_replacements.append(name)

            is_metadata = (
                "meta-inf" in parts_lower
                or base_lower in {"g.prop", "module.prop", "build.prop"}
                or posix.suffix.lower() in {".prop", ".txt", ".md", ".sh"}
            )
            if is_metadata and info.file_size <= MAX_METADATA_ENTRY_BYTES:
                try:
                    raw_meta = zf.read(info)
                except (zipfile.BadZipFile, RuntimeError, OSError):
                    raw_meta = b""
                if raw_meta:
                    _scan_version_indicators(
                        raw_meta.decode("utf-8", errors="ignore"),
                        explicit_apis,
                        explicit_releases,
                        inferred_apis,
                        inferred_releases,
                        build_tags,
                    )

            if base_lower.endswith(".so"):
                try:
                    with zf.open(info, "r") as so_stream:
                        elf_info = _inspect_elf_stream(so_stream, check_alignment=True)
                except (zipfile.BadZipFile, RuntimeError, OSError):
                    uninspectable_so_entries.append(name)
                    continue
                if elf_info.get("arch"):
                    arches.add(str(elf_info["arch"]))
                if elf_info.get("error"):
                    uninspectable_so_entries.append(f"{name} ({elf_info['error']})")
                elif elf_info.get("aligned_4k") is True:
                    aligned_so_count += 1
                elif elf_info.get("aligned_4k") is False:
                    misaligned_so.append({"entry": name, "bad_p_align": elf_info["bad_align"]})

            elif base_lower.endswith(".apk"):
                if info.file_size > MAX_NESTED_APK_BYTES:
                    uninspectable_so_entries.append(f"{name} (APK exceeds nested inspection limit)")
                    continue
                try:
                    with tempfile.SpooledTemporaryFile(max_size=SPOOL_APK_THRESHOLD) as tmp_apk:
                        with zf.open(info, "r") as apk_stream:
                            while True:
                                chunk = apk_stream.read(65536)
                                if not chunk:
                                    break
                                tmp_apk.write(chunk)
                        tmp_apk.seek(0)
                        with zipfile.ZipFile(tmp_apk, mode="r") as apk_zf:
                            for apk_info in apk_zf.infolist():
                                nested_name = apk_info.filename
                                if _is_unsafe_zip_path(nested_name):
                                    traversal_entries.append(f"{name}!/{nested_name}")
                                    continue
                                if apk_info.is_dir() or not nested_name.lower().endswith(".so"):
                                    continue
                                _detect_arches_from_path(nested_name, arches)
                                display_name = f"{name}!/{nested_name}"
                                is_stored = apk_info.compress_type == zipfile.ZIP_STORED
                                try:
                                    with apk_zf.open(apk_info, "r") as nested_so:
                                        elf_info = _inspect_elf_stream(
                                            nested_so, check_alignment=is_stored
                                        )
                                except (zipfile.BadZipFile, RuntimeError, OSError):
                                    uninspectable_so_entries.append(display_name)
                                    continue
                                if elf_info.get("arch"):
                                    arches.add(str(elf_info["arch"]))
                                if not is_stored:
                                    compressed_so_entries.append(display_name)
                                elif elf_info.get("error"):
                                    uninspectable_so_entries.append(f"{display_name} ({elf_info['error']})")
                                elif elf_info.get("aligned_4k") is True:
                                    aligned_so_count += 1
                                elif elf_info.get("aligned_4k") is False:
                                    misaligned_so.append(
                                        {"entry": display_name, "bad_p_align": elf_info["bad_align"]}
                                    )
                except (zipfile.BadZipFile, RuntimeError, OSError):
                    warnings.append(f"Could not inspect nested APK archive: {name}")

    if traversal_entries:
        blockers.append(
            f"Unsafe path traversal entries detected ({len(traversal_entries)}): {', '.join(sorted(traversal_entries)[:5])}"
        )

    if arches and "arm64-v8a" not in arches:
        blockers.append(f"Incompatible architectures only (missing arm64-v8a): {', '.join(sorted(arches))}")
    elif not arches:
        warnings.append("No native architecture (.so or ABI path) could be confirmed.")

    if explicit_apis and TARGET_ANDROID_API not in explicit_apis:
        blockers.append(
            f"Declared Android API incompatible with target API {TARGET_ANDROID_API}: {', '.join(str(a) for a in sorted(explicit_apis))}"
        )
    elif not explicit_apis and explicit_releases and TARGET_ANDROID_RELEASE not in explicit_releases:
        blockers.append(
            f"Declared Android release incompatible with target Android {TARGET_ANDROID_RELEASE}: {', '.join(str(r) for r in sorted(explicit_releases))}"
        )
    elif (
        TARGET_ANDROID_API not in explicit_apis
        and TARGET_ANDROID_API not in inferred_apis
        and TARGET_ANDROID_RELEASE not in explicit_releases
        and TARGET_ANDROID_RELEASE not in inferred_releases
    ):
        warnings.append(
            f"Android version / API {TARGET_ANDROID_API} (Android {TARGET_ANDROID_RELEASE}) could not be confirmed from archive metadata."
        )

    if critical_replacements:
        blockers.append(
            f"Critical vendor/HAL/graphics replacements detected ({len(critical_replacements)}): {', '.join(sorted(set(critical_replacements))[:5])}"
        )

    if forbidden_replacements:
        blockers.append(
            f"Forbidden system app replacements detected ({len(forbidden_replacements)}): {', '.join(sorted(set(forbidden_replacements))[:5])}"
        )

    if priv_app_apks and not privapp_permissions_xml:
        blockers.append(
            f"Found {len(priv_app_apks)} priv-app APK(s) with zero privapp-permissions*.xml allowlists."
        )

    if risky_replacements:
        warnings.append(
            f"Risky system app/framework replacements detected ({len(risky_replacements)}): {', '.join(sorted(set(risky_replacements))[:5])}"
        )

    if misaligned_so:
        warnings.append(
            f"ELF64 PT_LOAD segments not 4 KiB-aligned in {len(misaligned_so)} .so file(s)."
        )

    if compressed_so_entries:
        warnings.append(
            f"Found {len(compressed_so_entries)} compressed .so entry(ies) inside nested APK(s); uncompressed 4 KiB alignment could not be verified directly."
        )

    if uninspectable_so_entries:
        warnings.append(
            f"Could not fully inspect {len(uninspectable_so_entries)} .so/APK entry(ies)."
        )

    return _finalize()


def _format_gapps_report(report: Mapping[str, Any]) -> str:
    api_info = report["android_api_indicators"]
    align_info = report["alignment"]
    lines = [
        f"Verdict: {report['verdict']}",
        f"Archive: {report['file_name']}",
        f"Architectures: {', '.join(report['architectures']) or 'none detected'}",
        (
            "Android indicators: "
            f"explicit_api={api_info['explicit_api_levels']}, "
            f"explicit_release={api_info['explicit_releases']}, "
            f"inferred_api={api_info['inferred_api_levels']}, "
            f"inferred_release={api_info['inferred_releases']}, "
            f"build_tags={api_info['build_tags']}"
        ),
        (
            "4 KiB ELF64 alignment: "
            f"aligned={align_info['aligned_4k_so_count']}, "
            f"misaligned={len(align_info['misaligned_so'])}, "
            f"compressed_nested={len(align_info['compressed_nested_so'])}, "
            f"uninspectable={len(align_info['uninspectable_so'])}"
        ),
        f"priv-app APKs: {len(report['priv_app_apks'])}",
        f"privapp-permissions*.xml: {len(report['privapp_permissions_xml'])}",
        f"sysconfig/*.xml: {len(report['sysconfig_xml'])}",
        f"APEX packages: {len(report.get('apex_packages', []))}",
    ]
    if report["blockers"]:
        lines.append("Blockers:")
        lines.extend(f"  - {item}" for item in report["blockers"])
    if report["warnings"]:
        lines.append("Warnings:")
        lines.extend(f"  - {item}" for item in report["warnings"])
    return "\n".join(lines)


def _decode_axml_string_pool(buf: bytes, offset: int) -> list[str]:
    """Decode Android binary XML (AXML) ResStringPool_header chunk."""
    if offset + 28 > len(buf):
        return []
    chunk_type, header_size, _chunk_size, string_count, _style_count, flags, strings_start, _styles_start = (
        struct.unpack_from("<HHIIIIII", buf, offset)
    )
    if chunk_type != 0x0001 or string_count == 0:
        return []
    is_utf8 = bool(flags & (1 << 8))
    offsets_base = offset + header_size
    pool_base = offset + strings_start
    strings: list[str] = []
    for idx in range(string_count):
        off_pos = offsets_base + idx * 4
        if off_pos + 4 > len(buf):
            strings.append("")
            continue
        (str_rel,) = struct.unpack_from("<I", buf, off_pos)
        pos = pool_base + str_rel
        if pos >= len(buf):
            strings.append("")
            continue
        if is_utf8:
            # Skip UTF-16 length (1-2 bytes)
            b0 = buf[pos]
            pos += 2 if (b0 & 0x80) else 1
            if pos >= len(buf):
                strings.append("")
                continue
            b1 = buf[pos]
            if b1 & 0x80:
                if pos + 2 > len(buf):
                    strings.append("")
                    continue
                byte_len = ((b1 & 0x7F) << 8) | buf[pos + 1]
                pos += 2
            else:
                byte_len = b1
                pos += 1
            strings.append(buf[pos : pos + byte_len].decode("utf-8", errors="replace"))
        else:
            if pos + 2 > len(buf):
                strings.append("")
                continue
            (u16_len,) = struct.unpack_from("<H", buf, pos)
            if u16_len & 0x8000:
                if pos + 4 > len(buf):
                    strings.append("")
                    continue
                (low,) = struct.unpack_from("<H", buf, pos + 2)
                u16_len = ((u16_len & 0x7FFF) << 16) | low
                pos += 4
            else:
                pos += 2
            strings.append(buf[pos : pos + u16_len * 2].decode("utf-16le", errors="replace"))
    return strings


def _extract_package_from_axml(data: bytes) -> str | None:
    """Extract <manifest package='...'> from binary AXML or plain text XML bytes."""
    if not data:
        return None
    stripped = data.lstrip()
    if stripped.startswith(b"<"):
        try:
            root = ET.fromstring(data.decode("utf-8", errors="replace"))
        except ET.ParseError:
            return None
        if root.tag.endswith("manifest"):
            pkg = root.attrib.get("package")
            return pkg.strip() if pkg and pkg.strip() else None
        return None
    if len(data) < 8:
        return None
    root_type, header_size, file_size = struct.unpack_from("<HHI", data, 0)
    if root_type != 0x0003:
        return None
    pos = header_size
    limit = min(len(data), file_size)
    strings: list[str] = []
    while pos + 8 <= limit:
        chunk_type, chunk_hdr_size, chunk_size = struct.unpack_from("<HHI", data, pos)
        if chunk_size < 8 or pos + chunk_size > len(data):
            break
        if chunk_type == 0x0001:
            strings = _decode_axml_string_pool(data, pos)
        elif chunk_type == 0x0102:
            # RES_XML_START_ELEMENT_TYPE
            if pos + 36 <= len(data):
                _ns_idx, name_idx, attr_start, attr_size, attr_count = struct.unpack_from(
                    "<IIHHH", data, pos + 16
                )
                elem_name = strings[name_idx] if name_idx < len(strings) else ""
                if elem_name == "manifest" and attr_size >= 20:
                    attrs_base = pos + 16 + attr_start
                    for idx in range(attr_count):
                        aoff = attrs_base + idx * attr_size
                        if aoff + 20 > len(data):
                            break
                        _a_ns, a_name_idx, a_raw_idx, _v_size, _v_res, _v_type, v_data = (
                            struct.unpack_from("<IIIHBBI", data, aoff)
                        )
                        attr_name = strings[a_name_idx] if a_name_idx < len(strings) else ""
                        if attr_name == "package":
                            if a_raw_idx != 0xFFFFFFFF and a_raw_idx < len(strings):
                                return strings[a_raw_idx]
                            if v_data < len(strings):
                                return strings[v_data]
        pos += chunk_size
    return None


def _read_apk_package_name(apk_path: Path) -> str | None:
    """Resolve an APK's package name from AndroidManifest.xml with safe Stage 1 fallback."""
    try:
        with zipfile.ZipFile(apk_path, "r") as zf:
            if "AndroidManifest.xml" in zf.namelist():
                pkg = _extract_package_from_axml(zf.read("AndroidManifest.xml"))
                if pkg:
                    return pkg
    except (zipfile.BadZipFile, OSError, KeyError):
        pass
    return _STAGE1_APK_PACKAGE_FALLBACK.get(apk_path.name.lower())


def _parse_privapp_permissions_map(files: Mapping[str, bytes]) -> dict[str, set[str]]:
    """Map package -> declared privileged permission names across XML files."""
    grants: dict[str, set[str]] = {}
    for rel_path, raw_bytes in files.items():
        base_lower = PurePosixPath(rel_path).name.lower()
        if not (base_lower.endswith(".xml") and ("privapp-permissions" in base_lower or "privapp_allowlist" in base_lower)):
            continue
        try:
            root = ET.fromstring(raw_bytes.decode("utf-8", errors="replace"))
        except ET.ParseError as exc:
            raise DevCliError(f"Invalid privapp-permissions XML '{rel_path}': {exc}") from exc
        for block in root.findall(".//privapp-permissions"):
            pkg = block.attrib.get("package", "").strip()
            if not pkg:
                continue
            perms = grants.setdefault(pkg, set())
            for perm_el in block.findall("permission"):
                perm_name = perm_el.attrib.get("name", "").strip()
                if perm_name:
                    perms.add(perm_name)
    return grants


def _windows_to_wsl_path(path: Path) -> str:
    resolved = path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    if drive and len(drive) == 1:
        rest = resolved.as_posix().split(":", 1)[1]
        return f"/mnt/{drive}{rest}"
    return resolved.as_posix()


ErofsExtractor = Callable[[Path, Path], None]


def _default_extract_erofs(img_path: Path, out_dir: Path) -> None:
    """Extract an EROFS image using local fsck.erofs or WSL2 Ubuntu on Windows."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if shutil.which("fsck.erofs"):
        cmd = ["fsck.erofs", f"--extract={out_dir}", str(img_path)]
    elif sys.platform == "win32" and shutil.which("wsl"):
        wsl_img = _windows_to_wsl_path(img_path)
        wsl_out = _windows_to_wsl_path(out_dir)
        cmd = ["wsl", "-d", "Ubuntu", "--", "fsck.erofs", f"--extract={wsl_out}", wsl_img]
    else:
        raise DevCliError(
            "Cannot extract GMS APEX EROFS payload: 'fsck.erofs' not found (install erofs-utils or enable WSL2 Ubuntu)."
        )
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )
    if completed.returncode != 0:
        detail = anonymize_text((completed.stderr or completed.stdout).strip())
        raise DevCliError(f"fsck.erofs extraction failed (exit {completed.returncode}): {detail}")


def _extract_gms_from_apex(
    apex_bytes: bytes,
    work_dir: Path,
    erofs_extractor: ErofsExtractor,
) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """Unpack GMSCore APK and XML manifests from a MindTheGapps 17 .apex archive."""
    apks: dict[str, bytes] = {}
    xmls: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(apex_bytes), "r") as az:
        if "apex_payload.img" not in az.namelist():
            raise DevCliError("GMS APEX archive is missing apex_payload.img.")
        payload_img = work_dir / "apex_payload.img"
        payload_img.write_bytes(az.read("apex_payload.img"))

    extract_dir = work_dir / "apex_extracted"
    erofs_extractor(payload_img, extract_dir)

    for item in sorted(extract_dir.rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(extract_dir).as_posix()
        rel_lower = rel.lower()
        name_lower = item.name.lower()
        if "priv-app" in rel_lower and name_lower.endswith(".apk") and ("gmscore" in name_lower):
            apks["system/product/priv-app/PrebuiltGmsCore/PrebuiltGmsCore.apk"] = item.read_bytes()
        elif "etc/permissions/" in rel_lower and name_lower.endswith(".xml"):
            xmls[f"system/product/etc/permissions/{item.name}"] = item.read_bytes()
        elif "etc/sysconfig/" in rel_lower and name_lower.endswith(".xml"):
            xmls[f"system/product/etc/sysconfig/{item.name}"] = item.read_bytes()
    return apks, xmls


def _render_gapps_module_scripts() -> dict[str, str]:
    module_prop = (
        f"id={GAPPS_MODULE_ID}\n"
        "name=AndariumX Pixel Edition GApps (Stage 1)\n"
        f"version=v{GAPPS_MODULE_VERSION}\n"
        "versionCode=1\n"
        "author=AndariumX\n"
        "description=Minimal Stage 1 GApps (GSF, GMS, Play Store) for AndariumX Pixel Edition with independent anti-bootloop guard.\n"
    )
    customize_sh = (
        "#!/system/bin/sh\n"
        "# SPDX-License-Identifier: GPL-2.0-or-later\n"
        "set -u\n"
        'if [ -d "$MODPATH/system" ]; then\n'
        '  find "$MODPATH/system" -type d -exec chmod 0755 {} +\n'
        '  find "$MODPATH/system" -type f -exec chmod 0644 {} +\n'
        '  if command -v chcon >/dev/null 2>&1; then\n'
        '    chcon -R u:object_r:system_file:s0 "$MODPATH/system" 2>/dev/null || true\n'
        "  fi\n"
        "fi\n"
    )
    post_fs_data_sh = (
        "#!/system/bin/sh\n"
        "# SPDX-License-Identifier: GPL-2.0-or-later\n"
        "set -u\n"
        'MODDIR="${ANDARIUMX_GAPPS_MODDIR:-${0%/*}}"\n'
        'STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"\n'
        'MAX_ATTEMPTS="${ANDARIUMX_GAPPS_MAX_ATTEMPTS:-3}"\n'
        'ATTEMPTS_FILE="$STATE_DIR/gapps_boot_attempts"\n'
        'RECOVERY_LOG="$STATE_DIR/recovery.log"\n'
        'mkdir -p "$STATE_DIR" 2>/dev/null || true\n'
        'if [ -d "$MODDIR/system" ]; then\n'
        '  find "$MODDIR/system" -type d -exec chmod 0755 {} + 2>/dev/null || true\n'
        '  find "$MODDIR/system" -type f -exec chmod 0644 {} + 2>/dev/null || true\n'
        '  if command -v chcon >/dev/null 2>&1; then\n'
        '    chcon -R u:object_r:system_file:s0 "$MODDIR/system" 2>/dev/null || true\n'
        "  fi\n"
        "fi\n"
        'attempts="0"\n'
        'if [ -f "$ATTEMPTS_FILE" ]; then\n'
        '  raw="$(cat "$ATTEMPTS_FILE" 2>/dev/null || printf "0")"\n'
        '  case "$raw" in\n'
        '    ""|*[!0-9]*) attempts="0" ;;\n'
        '    *) attempts="$raw" ;;\n'
        "  esac\n"
        "fi\n"
        'attempts="$((attempts + 1))"\n'
        'printf "%s\\n" "$attempts" > "$ATTEMPTS_FILE"\n'
        'if [ "$attempts" -ge "$MAX_ATTEMPTS" ]; then\n'
        '  : > "$MODDIR/disable"\n'
        '  ts="$(date -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || printf "unknown-time")"\n'
        '  printf "%s andariumx_pixel_gapps disabled by anti-bootloop guard after %s incomplete boots\\n" "$ts" "$attempts" >> "$RECOVERY_LOG"\n'
        "fi\n"
        "exit 0\n"
    )
    service_sh = (
        "#!/system/bin/sh\n"
        "# SPDX-License-Identifier: GPL-2.0-or-later\n"
        "# Compatibility note: kernarium_reclaim_boot_apps.sh (settle=120s) uses a fixed\n"
        "# 12-package allowlist that excludes GSF, GMS, and Vending, so SELinux enforcing\n"
        "# and Andarium Original remain completely untouched.\n"
        "set -u\n"
        'STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"\n'
        'GETPROP_BIN="${ANDARIUMX_GETPROP_BIN:-getprop}"\n'
        'WAIT_MAX="${ANDARIUMX_WAIT_MAX:-180}"\n'
        'SLEEP_SEC="${ANDARIUMX_SLEEP_SEC:-1}"\n'
        'ATTEMPTS_FILE="$STATE_DIR/gapps_boot_attempts"\n'
        'HEALTHY_FILE="$STATE_DIR/gapps_last_healthy_boot"\n'
        'mkdir -p "$STATE_DIR" 2>/dev/null || true\n'
        "waited=0\n"
        'while [ "$waited" -lt "$WAIT_MAX" ]; do\n'
        '  booted="$("$GETPROP_BIN" sys.boot_completed 2>/dev/null || printf "")"\n'
        '  if [ "$booted" = "1" ]; then\n'
        '    printf "0\\n" > "$ATTEMPTS_FILE"\n'
        '    date -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null > "$HEALTHY_FILE" || printf "ok\\n" > "$HEALTHY_FILE"\n'
        "    exit 0\n"
        "  fi\n"
        '  sleep "$SLEEP_SEC"\n'
        "  waited=$((waited + 1))\n"
        "done\n"
        "exit 0\n"
    )
    uninstall_sh = (
        "#!/system/bin/sh\n"
        "# SPDX-License-Identifier: GPL-2.0-or-later\n"
        "set -u\n"
        'STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"\n'
        'rm -f "$STATE_DIR/gapps_boot_attempts" "$STATE_DIR/gapps_last_healthy_boot" 2>/dev/null || true\n'
        "rm -rf /data/dalvik-cache/arm64/*GoogleServicesFramework* /data/dalvik-cache/arm64/*PrebuiltGmsCore* /data/dalvik-cache/arm64/*Phonesky* 2>/dev/null || true\n"
        "rm -rf /data/system/package_cache/* 2>/dev/null || true\n"
        "exit 0\n"
    )
    return {
        "module.prop": module_prop,
        "customize.sh": customize_sh,
        "post-fs-data.sh": post_fs_data_sh,
        "service.sh": service_sh,
        "uninstall.sh": uninstall_sh,
    }


def _extract_safe_gms_props(gapps_rc_text: str, profile_path: Path) -> str:
    """Emit safe ro.com.google.gmsversion prop if allowed by the Pixel Edition denylist."""
    match = re.search(r"(?m)^\s*setprop\s+(ro\.com\.google\.gmsversion)\s+(\S+)\s*$", gapps_rc_text)
    if not match:
        return ""
    key, value = match.group(1), match.group(2)
    if profile_path.is_file():
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        for prefix in profile.get("protectedPropertyPrefixes", []):
            if key.startswith(prefix):
                return ""
        if key in set(profile.get("protectedPropertyKeys", [])):
            return ""
    return f"{key}={value}\n"


def _validate_staged_gapps_tree(staged: Mapping[str, bytes], work_dir: Path) -> list[str]:
    """Validate Stage 1 invariants: no forbidden paths, core 3 apps present, strict privapp-permissions."""
    for rel_path in sorted(staged):
        if _STAGE1_FORBIDDEN_STAGED_RE.search(rel_path):
            raise DevCliError(f"Forbidden replacement reached Stage 1 staging: {rel_path}")
        if any(marker in rel_path.lower() for marker in _CRITICAL_REPLACEMENT_MARKERS):
            raise DevCliError(f"Critical vendor/HAL/graphics path reached Stage 1 staging: {rel_path}")

    perm_map = _parse_privapp_permissions_map(staged)
    found_packages: set[str] = set()
    priv_apks = [rel for rel in sorted(staged) if "priv-app/" in rel.lower() and rel.lower().endswith(".apk")]
    for rel in priv_apks:
        tmp_apk = work_dir / f"check_{PurePosixPath(rel).name}"
        tmp_apk.write_bytes(staged[rel])
        pkg = _read_apk_package_name(tmp_apk)
        if not pkg:
            raise DevCliError(f"Could not determine package name for priv-app APK: {rel}")
        found_packages.add(pkg)
        declared = perm_map.get(pkg, set())
        if not declared:
            raise DevCliError(
                f"Missing privapp-permissions allowlist for priv-app '{pkg}' ({rel}); "
                "refusing to package because ro.control_privapp_permissions=enforce would bootloop system_server."
            )

    missing_core = [pkg for pkg in STAGE1_GAPPS_PACKAGES if pkg not in found_packages]
    if missing_core:
        raise DevCliError(
            f"Stage 1 GApps package is missing required core app(s): {', '.join(missing_core)}"
        )
    return sorted(found_packages)


def build_gapps_module(
    source_zip: Path,
    profile: str = "basic",
    out_dir: Path = DEFAULT_OUT_DIR,
    strict_source: bool = False,
    profile_path: Path | None = None,
    erofs_extractor: ErofsExtractor | None = None,
) -> dict[str, Any]:
    """Inspect a real GApps zip and package Stage 1 components into a deterministic Magisk module."""
    if profile != "basic":
        raise DevCliError(f"Unsupported GApps profile '{profile}' (only 'basic' is supported in Phase 4).")

    inspection = inspect_gapps(source_zip, strict=strict_source)
    if inspection["verdict"] == "BLOCKER":
        reasons = "; ".join(inspection["blockers"])
        raise DevCliError(f"GApps pre-flight inspection returned BLOCKER: {reasons}")

    extractor = erofs_extractor or _default_extract_erofs
    resolved_profile_path = (profile_path or DEFAULT_PROFILE_PATH).resolve()
    staged: dict[str, bytes] = {}
    gapps_rc_text = ""

    with tempfile.TemporaryDirectory(prefix="andariumx_gapps_") as tmp_name:
        work_dir = Path(tmp_name)
        with zipfile.ZipFile(source_zip, "r") as zf:
            for info in zf.infolist():
                if info.is_dir() or _is_unsafe_zip_path(info.filename):
                    continue
                raw_name = info.filename
                normalized = raw_name[7:] if raw_name.startswith("system/") else raw_name
                posix = PurePosixPath(normalized)
                parts_lower = [p.lower() for p in posix.parts]
                base_lower = posix.name.lower()

                # Skip optional/excluded apps and installer tooling.
                if base_lower.endswith(".apk") and "priv-app" in parts_lower:
                    stem_lower = posix.stem.lower()
                    if stem_lower in _STAGE1_CORE_APK_NAMES:
                        default_part, dest_dir = _STAGE1_CORE_APK_NAMES[stem_lower]
                        part = "system_ext" if "system_ext" in parts_lower else default_part
                        staged[f"system/{part}/priv-app/{dest_dir}/{dest_dir}.apk"] = zf.read(info)
                    continue

                # Extract GMSCore from MindTheGapps 17 APEX.
                if base_lower.endswith(".apex") and "gmssystem" in base_lower:
                    apex_apks, apex_xmls = _extract_gms_from_apex(zf.read(info), work_dir, extractor)
                    staged.update(apex_apks)
                    staged.update(apex_xmls)
                    continue

                # Permissions XMLs (product / system_ext / system).
                if "etc" in parts_lower and "permissions" in parts_lower and base_lower.endswith(".xml"):
                    if base_lower.startswith(("privapp-permissions", "privapp_allowlist")):
                        part = (
                            "system_ext"
                            if "system_ext" in parts_lower
                            else ("product" if "product" in parts_lower else "product")
                        )
                        dest = f"system/{part}/etc/permissions/{posix.name}"
                        staged[dest] = zf.read(info)
                    continue

                # Sysconfig XMLs (excluding lineage-component-overrides, wellbeing, d2d).
                if "etc" in parts_lower and "sysconfig" in parts_lower and base_lower.endswith(".xml"):
                    if base_lower in _STAGE1_EXCLUDED_SYSCONFIG or base_lower.startswith("allowed_apex_"):
                        continue
                    if (
                        base_lower.startswith(("google", "nikgapps", "preinstalled_packages_com.google.android.gmssystem"))
                        or base_lower == "sysconfig-mtg.xml"
                    ):
                        part = "system_ext" if "system_ext" in parts_lower else "product"
                        staged[f"system/{part}/etc/sysconfig/{posix.name}"] = zf.read(info)
                    continue

                # Default permissions XMLs.
                if "etc" in parts_lower and "default-permissions" in parts_lower and base_lower.endswith(".xml"):
                    part = "system_ext" if "system_ext" in parts_lower else "product"
                    staged[f"system/{part}/etc/default-permissions/{posix.name}"] = zf.read(info)
                    continue

                if base_lower == "gapps.rc":
                    gapps_rc_text = zf.read(info).decode("utf-8", errors="ignore")

        found_packages = _validate_staged_gapps_tree(staged, work_dir)

    scripts = _render_gapps_module_scripts()
    system_prop = _extract_safe_gms_props(gapps_rc_text, resolved_profile_path)
    if system_prop:
        scripts["system.prop"] = system_prop

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / GAPPS_MODULE_ZIP_NAME
    sha_path = out_dir / f"{GAPPS_MODULE_ZIP_NAME}.sha256"

    entries: list[tuple[str, bytes, int, bool]] = []
    for name, text in scripts.items():
        data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
        is_exec = name.endswith(".sh")
        entries.append((name, data, zipfile.ZIP_DEFLATED, is_exec))
    for rel_path, data in staged.items():
        is_apk = rel_path.lower().endswith(".apk")
        entries.append((rel_path, data, zipfile.ZIP_STORED if is_apk else zipfile.ZIP_DEFLATED, False))
    entries.sort(key=lambda item: item[0])

    with zipfile.ZipFile(zip_path, mode="w", allowZip64=True) as zf:
        for rel_name, data, comp_type, is_exec in entries:
            info = zipfile.ZipInfo(filename=rel_name, date_time=DETERMINISTIC_ZIP_DATE)
            info.create_system = 3
            info.compress_type = comp_type
            info.external_attr = (0o100755 if is_exec else 0o100644) << 16
            zf.writestr(info, data, compress_type=comp_type)

    digest = _sha256_file(zip_path)
    sha_path.write_text(f"{digest}  {GAPPS_MODULE_ZIP_NAME}\n", encoding="utf-8", newline="\n")
    size_bytes = zip_path.stat().st_size
    return {
        "module_id": GAPPS_MODULE_ID,
        "zip_path": str(zip_path),
        "sha256_path": str(sha_path),
        "size_bytes": size_bytes,
        "sha256": digest,
        "file_count": len(entries),
        "packages": found_packages,
        "inspection_verdict": inspection["verdict"],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="andariumx_dev.py",
        description="AndariumX Pixel Edition development CLI (build, deploy, doctor, rollback, logcat, inspect-gapps).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build-module", help="Validate and build deterministic Magisk module zip.")
    p_build.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory (default: dist).")
    p_build.add_argument("--module-dir", type=Path, default=None, help="Optional override path to module directory.")
    p_build.add_argument("--validator", type=Path, default=None, help="Optional override path to validator script.")
    p_build.add_argument("--profile", type=Path, default=None, help="Optional override path to profile JSON.")

    p_deploy = sub.add_parser("deploy", help="Deploy a Magisk module to a local authorized ADB target.")
    p_deploy.add_argument("--target", required=True, help="Local IPv4:PORT ADB target.")
    p_deploy.add_argument(
        "--module",
        choices=("pixel", "gapps"),
        default=None,
        help="Target module type: pixel (default) or gapps.",
    )
    p_deploy.add_argument(
        "--zip",
        dest="zip_path",
        type=Path,
        default=None,
        help="Optional path override to module zip.",
    )
    reboot_group = p_deploy.add_mutually_exclusive_group()
    reboot_group.add_argument("--reboot", action="store_true", help="Reboot guest after install.")
    reboot_group.add_argument("--no-reboot", action="store_true", help="Do not reboot guest (default).")
    p_deploy.add_argument("--adb-bin", default=DEFAULT_ADB_BIN, help="Path or name of adb binary.")

    p_doctor = sub.add_parser("doctor", help="Run health diagnostics and emit anonymized JSON/MD reports.")
    p_doctor.add_argument("--target", required=True, help="Local IPv4:PORT ADB target.")
    p_doctor.add_argument("--out-dir", type=Path, default=DEFAULT_REPORTS_DIR, help="Report output directory.")
    p_doctor.add_argument("--adb-bin", default=DEFAULT_ADB_BIN, help="Path or name of adb binary.")

    p_rollback = sub.add_parser("rollback", help="Disable or remove a Magisk module on a local ADB target.")
    p_rollback.add_argument("--target", required=True, help="Local IPv4:PORT ADB target.")
    p_rollback.add_argument(
        "--module",
        choices=("pixel", "gapps"),
        default="pixel",
        help="Target module type: pixel (default) or gapps.",
    )
    action_group = p_rollback.add_mutually_exclusive_group(required=True)
    action_group.add_argument("--disable", action="store_true", help="Create disable flag file for the module.")
    action_group.add_argument("--remove", action="store_true", help="Mark module for removal and clean pending update.")
    p_rollback.add_argument("--reboot", action="store_true", help="Reboot guest after rollback action.")
    p_rollback.add_argument("--adb-bin", default=DEFAULT_ADB_BIN, help="Path or name of adb binary.")

    p_logcat = sub.add_parser("logcat", help="Capture, filter, and anonymize recent logcat output.")
    p_logcat.add_argument("--target", required=True, help="Local IPv4:PORT ADB target.")
    p_logcat.add_argument("--lines", type=int, default=DEFAULT_LOGCAT_LINES, help="Number of recent logcat lines.")
    p_logcat.add_argument("--out-dir", type=Path, default=DEFAULT_REPORTS_DIR, help="Logcat output directory.")
    p_logcat.add_argument("--adb-bin", default=DEFAULT_ADB_BIN, help="Path or name of adb binary.")

    p_gapps = sub.add_parser("inspect-gapps", help="Offline pre-flight compatibility inspector for GApps zip files.")
    p_gapps.add_argument("zip_path", type=Path, help="Path to GApps .zip archive.")
    p_gapps.add_argument("--strict", action="store_true", help="Escalate SetupWizard replacements to BLOCKER.")
    p_gapps.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_build_gapps = sub.add_parser(
        "build-gapps-module",
        help="Build deterministic Stage 1 GApps Magisk module zip from an owner-supplied archive.",
    )
    p_build_gapps.add_argument("zip_path", type=Path, help="Path to real GApps .zip archive.")
    p_build_gapps.add_argument(
        "--profile",
        choices=("basic",),
        default="basic",
        help="GApps integration profile (default: basic Stage 1).",
    )
    p_build_gapps.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory (default: dist).")
    p_build_gapps.add_argument("--strict-source", action="store_true", help="Run strict inspect-gapps gate.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "build-module":
            res = build_module(
                out_dir=args.out_dir,
                module_dir=args.module_dir,
                validator_path=args.validator,
                profile_path=args.profile,
            )
            print(f"Built: {res['zip_path']}")
            print(f"SHA-256 file: {res['sha256_path']}")
            print(f"Size: {res['size_bytes']} bytes ({res['file_count']} files)")
            print(f"SHA-256: {res['sha256']}")
            return 0

        if args.command == "deploy":
            res = deploy_module(
                target=args.target,
                zip_path=args.zip_path,
                reboot=bool(args.reboot),
                adb_bin=args.adb_bin,
                module=args.module,
            )
            print(
                f"Deployed {res['zip_name']} [{res['module_id']}] (verified={res['verified']}, "
                f"temp_cleaned={res['temp_cleaned']}, rebooted={res['rebooted']})"
            )
            return 0

        if args.command == "doctor":
            res = run_doctor(target=args.target, out_dir=args.out_dir, adb_bin=args.adb_bin)
            print(f"Doctor overall: {res['overall']} (source={res['source']})")
            print(f"JSON report: {res['json_path']}")
            print(f"Markdown report: {res['md_path']}")
            return 0 if res["overall"] != "FAIL" else 1

        if args.command == "rollback":
            action = "disable" if args.disable else "remove"
            res = rollback_module(
                target=args.target,
                action=action,
                reboot=bool(args.reboot),
                adb_bin=args.adb_bin,
                module=args.module,
            )
            print(f"Rollback [{res['module_id']}] '{res['action']}' succeeded (rebooted={res['rebooted']})")
            return 0

        if args.command == "logcat":
            res = collect_logcat(
                target=args.target,
                lines=args.lines,
                out_dir=args.out_dir,
                adb_bin=args.adb_bin,
            )
            print(f"Saved anonymized logcat ({res['matched_lines']}/{res['total_lines']} lines): {res['out_path']}")
            return 0

        if args.command == "inspect-gapps":
            report = inspect_gapps(args.zip_path, strict=bool(args.strict))
            if args.json:
                print(json.dumps(report, indent=2, sort_keys=True))
            else:
                print(_format_gapps_report(report))
            return 2 if report["verdict"] == "BLOCKER" else 0

        if args.command == "build-gapps-module":
            res = build_gapps_module(
                source_zip=args.zip_path,
                profile=args.profile,
                out_dir=args.out_dir,
                strict_source=bool(args.strict_source),
            )
            print(f"Built: {res['zip_path']}")
            print(f"SHA-256 file: {res['sha256_path']}")
            print(f"Size: {res['size_bytes']} bytes ({res['file_count']} files)")
            print(f"Packages: {', '.join(res['packages'])}")
            print(f"SHA-256: {res['sha256']}")
            return 0

    except DevCliError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
