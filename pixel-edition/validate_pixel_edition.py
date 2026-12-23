#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and deterministically package AndariumX Pixel Edition v0.1."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path
from typing import Any

REQUIRED_PROFILE_SECTIONS: dict[str, type[Any]] = {
    "referenceHardware": dict,
    "effectiveHardware": dict,
    "virtualHardware": dict,
    "unsupportedHardware": list,
    "safeSystemProperties": dict,
    "protectedPropertyPrefixes": list,
    "protectedPropertyKeys": list,
    "forbiddenValuePatterns": list,
}

REQUIRED_MODULE_FILES: tuple[str, ...] = (
    "module.prop",
    "config.env",
    "system.prop",
    "post-fs-data.sh",
    "service.sh",
    "uninstall.sh",
    "bin/andariumx-diag",
    "system/product/etc/sysconfig/.gitkeep",
    "system/product/etc/permissions/.gitkeep",
)

SHELL_SCRIPTS: tuple[str, ...] = (
    "post-fs-data.sh",
    "service.sh",
    "uninstall.sh",
    "bin/andariumx-diag",
)

REQUIRED_MODULE_PROP_KEYS: tuple[str, ...] = (
    "id",
    "name",
    "version",
    "versionCode",
    "author",
    "description",
)

SPDX_HEADER = "# SPDX-License-Identifier: GPL-2.0-or-later"
FIXED_ZIP_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
MANIFEST_NAME = "MANIFEST.sha256"

DANGEROUS_SHELL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "disables SELinux (setenforce 0)",
        re.compile(r"\bsetenforce\s+(?:0|permissive)\b", re.IGNORECASE),
    ),
    (
        "recursive delete of root (rm -rf /)",
        re.compile(
            r"\brm\s+(?:-[A-Za-z]*r[A-Za-z]*f[A-Za-z]*|-[A-Za-z]*f[A-Za-z]*r[A-Za-z]*|"
            r"-r\s+-f|-f\s+-r)\s+/['\"]?(?:\*|\s|$|;|&|\|)",
            re.IGNORECASE,
        ),
    ),
)

UNBOUNDED_WHILE_PATTERN = re.compile(r"\bwhile\s+(?:true|:)\b")
BOUNDED_WHILE_PATTERN = re.compile(r"\bwhile\s+\[[^\n]*-(?:lt|le|gt|ge)\b[^\n]*\]")


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _read_text_lf(path: Path, label: str) -> tuple[str | None, list[str]]:
    errors: list[str] = []
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, [f"{label}: failed to read file: {exc}"]
    if b"\r" in raw:
        errors.append(f"{label}: must use LF line endings (CR byte detected)")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"{label}: invalid UTF-8: {exc}")
        return None, errors
    return text, errors


def parse_kv_text(text: str, label: str) -> tuple[dict[str, str], list[str]]:
    entries: dict[str, str] = {}
    errors: list[str] = []
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in raw_line:
            errors.append(f"{label}:{lineno}: expected KEY=VALUE line")
            continue
        key, value = raw_line.split("=", 1)
        key = key.strip()
        if not key:
            errors.append(f"{label}:{lineno}: empty property key")
            continue
        if key in entries:
            errors.append(f"{label}:{lineno}: duplicate key '{key}'")
            continue
        entries[key] = value
    return entries, errors


def _iter_strings(obj: Any, path: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, str):
        found.append((path, obj))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_iter_strings(item, f"{path}[{idx}]"))
    elif isinstance(obj, dict):
        for key, value in obj.items():
            found.extend(_iter_strings(key, f"{path}.<key:{key}>"))
            found.extend(_iter_strings(value, f"{path}.{key}"))
    return found


def _validate_string_list(value: Any, name: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    if not isinstance(value, list) or not value:
        return [], [f"profile: '{name}' must be a non-empty list of strings"]
    result: list[str] = []
    for idx, item in enumerate(value):
        if not isinstance(item, str) or not item:
            errors.append(f"profile: '{name}[{idx}]' must be a non-empty string")
            continue
        result.append(item)
    return result, errors


def validate_property_pair(
    key: str,
    value: str,
    prefixes: list[str],
    protected_keys: set[str],
    compiled_patterns: list[tuple[str, re.Pattern[str]]],
    source: str,
) -> list[str]:
    errors: list[str] = []
    for prefix in prefixes:
        if key.startswith(prefix):
            errors.append(
                f"{source}: property '{key}' uses protected prefix '{prefix}'"
            )
    if key in protected_keys:
        errors.append(f"{source}: property '{key}' is in protectedPropertyKeys")
    combined = f"{key}={value}"
    for raw_pattern, regex in compiled_patterns:
        if regex.search(combined):
            errors.append(
                f"{source}: property '{key}' matches forbidden pattern '{raw_pattern}'"
            )
    return errors


def validate_profile(profile_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    text, errors = _read_text_lf(profile_path, str(profile_path))
    if text is None:
        return None, errors
    try:
        profile = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, errors + [f"{profile_path}: invalid JSON: {exc}"]

    if not isinstance(profile, dict):
        return None, errors + [f"{profile_path}: root JSON value must be an object"]

    schema_version = profile.get("schemaVersion")
    if isinstance(schema_version, bool) or schema_version != 1:
        errors.append("profile: 'schemaVersion' must be integer 1")

    profile_version = profile.get("profileVersion")
    if not isinstance(profile_version, str) or not re.fullmatch(
        r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", profile_version
    ):
        errors.append("profile: 'profileVersion' must be a semantic version string")

    for section, expected_type in REQUIRED_PROFILE_SECTIONS.items():
        if section not in profile:
            errors.append(f"profile: missing required section '{section}'")
        elif not isinstance(profile[section], expected_type):
            errors.append(
                f"profile: section '{section}' must be {expected_type.__name__}"
            )

    if errors:
        return None, errors

    prefixes, list_errors = _validate_string_list(
        profile["protectedPropertyPrefixes"], "protectedPropertyPrefixes"
    )
    errors.extend(list_errors)

    protected_key_list, list_errors = _validate_string_list(
        profile["protectedPropertyKeys"], "protectedPropertyKeys"
    )
    errors.extend(list_errors)
    protected_keys = set(protected_key_list)

    pattern_list, list_errors = _validate_string_list(
        profile["forbiddenValuePatterns"], "forbiddenValuePatterns"
    )
    errors.extend(list_errors)

    compiled_patterns: list[tuple[str, re.Pattern[str]]] = []
    for raw_pattern in pattern_list:
        try:
            compiled_patterns.append(
                (raw_pattern, re.compile(raw_pattern, re.IGNORECASE))
            )
        except re.error as exc:
            errors.append(
                f"profile: invalid regex in forbiddenValuePatterns '{raw_pattern}': {exc}"
            )

    _, unsupported_errors = _validate_string_list(
        profile["unsupportedHardware"], "unsupportedHardware"
    )
    errors.extend(unsupported_errors)

    safe_props = profile["safeSystemProperties"]
    if not safe_props:
        errors.append("profile: 'safeSystemProperties' must not be empty")
    for key, value in safe_props.items():
        if not isinstance(key, str) or not key:
            errors.append("profile: 'safeSystemProperties' keys must be non-empty strings")
            continue
        if not isinstance(value, str):
            errors.append(
                f"profile: safeSystemProperties['{key}'] value must be a string"
            )
            continue
        errors.extend(
            validate_property_pair(
                key,
                value,
                prefixes,
                protected_keys,
                compiled_patterns,
                "profile.safeSystemProperties",
            )
        )

    for section in ("referenceHardware", "effectiveHardware", "virtualHardware", "unsupportedHardware"):
        for item_path, text_val in _iter_strings(profile[section], f"profile.{section}"):
            for raw_pattern, regex in compiled_patterns:
                if regex.search(text_val):
                    errors.append(
                        f"{item_path}: matches forbidden pattern '{raw_pattern}'"
                    )

    return profile, errors


def _validate_shell_script(
    script_path: Path,
    rel_path: str,
    compiled_patterns: list[tuple[str, re.Pattern[str]]],
) -> list[str]:
    text, errors = _read_text_lf(script_path, rel_path)
    if text is None:
        return errors

    lines = text.splitlines()
    if not lines or lines[0] != "#!/system/bin/sh":
        errors.append(f"{rel_path}: first line must be '#!/system/bin/sh'")
    if len(lines) < 2 or lines[1] != SPDX_HEADER:
        errors.append(f"{rel_path}: second line must be '{SPDX_HEADER}'")

    for lineno, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        for raw_pattern, regex in compiled_patterns:
            if regex.search(line):
                errors.append(
                    f"{rel_path}:{lineno}: matches forbidden pattern '{raw_pattern}'"
                )
        if stripped.startswith("#"):
            continue
        for reason, regex in DANGEROUS_SHELL_PATTERNS:
            if regex.search(line):
                errors.append(f"{rel_path}:{lineno}: forbidden command: {reason}")

    if rel_path == "service.sh":
        code_lines = [ln for ln in lines if not ln.lstrip().startswith("#")]
        code_text = "\n".join(code_lines)
        if UNBOUNDED_WHILE_PATTERN.search(code_text):
            errors.append(f"{rel_path}: unbounded while loop is not allowed")
        if not BOUNDED_WHILE_PATTERN.search(code_text):
            errors.append(f"{rel_path}: expected a bounded while wait loop")

    return errors


def validate_module(module_dir: Path, profile: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not module_dir.is_dir():
        return [f"module directory does not exist: {module_dir}"]

    for rel_path in REQUIRED_MODULE_FILES:
        if not (module_dir / rel_path).is_file():
            errors.append(f"module: missing required file '{rel_path}'")

    prefixes: list[str] = profile["protectedPropertyPrefixes"]
    protected_keys = set(profile["protectedPropertyKeys"])
    compiled_patterns = [
        (raw, re.compile(raw, re.IGNORECASE))
        for raw in profile["forbiddenValuePatterns"]
    ]

    module_prop_path = module_dir / "module.prop"
    if module_prop_path.is_file():
        text, file_errors = _read_text_lf(module_prop_path, "module.prop")
        errors.extend(file_errors)
        if text is not None:
            entries, kv_errors = parse_kv_text(text, "module.prop")
            errors.extend(kv_errors)
            for req_key in REQUIRED_MODULE_PROP_KEYS:
                if not entries.get(req_key):
                    errors.append(f"module.prop: missing or empty required key '{req_key}'")
            mod_id = entries.get("id", "")
            if mod_id and not re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]*", mod_id):
                errors.append(f"module.prop: invalid module id '{mod_id}'")
            version_code = entries.get("versionCode", "")
            if version_code and not version_code.isdigit():
                errors.append(f"module.prop: versionCode must be numeric, got '{version_code}'")
            for raw_pattern, regex in compiled_patterns:
                if regex.search(text):
                    errors.append(
                        f"module.prop: matches forbidden pattern '{raw_pattern}'"
                    )

    config_env_path = module_dir / "config.env"
    if config_env_path.is_file():
        text, file_errors = _read_text_lf(config_env_path, "config.env")
        errors.extend(file_errors)
        if text is not None:
            lines = text.splitlines()
            if not lines or lines[0] != SPDX_HEADER:
                errors.append(f"config.env: first line must be '{SPDX_HEADER}'")
            for raw_pattern, regex in compiled_patterns:
                if regex.search(text):
                    errors.append(
                        f"config.env: matches forbidden pattern '{raw_pattern}'"
                    )

    system_prop_path = module_dir / "system.prop"
    if system_prop_path.is_file():
        text, file_errors = _read_text_lf(system_prop_path, "system.prop")
        errors.extend(file_errors)
        if text is not None:
            for raw_pattern, regex in compiled_patterns:
                if regex.search(text):
                    errors.append(
                        f"system.prop: matches forbidden pattern '{raw_pattern}'"
                    )
            sys_props, kv_errors = parse_kv_text(text, "system.prop")
            errors.extend(kv_errors)
            for key, value in sys_props.items():
                errors.extend(
                    validate_property_pair(
                        key,
                        value,
                        prefixes,
                        protected_keys,
                        compiled_patterns,
                        "system.prop",
                    )
                )
            expected_props: dict[str, str] = profile["safeSystemProperties"]
            missing_keys = sorted(set(expected_props) - set(sys_props))
            extra_keys = sorted(set(sys_props) - set(expected_props))
            for key in missing_keys:
                errors.append(
                    f"system.prop: missing key '{key}' from profile.safeSystemProperties"
                )
            for key in extra_keys:
                errors.append(
                    f"system.prop: unexpected key '{key}' not in profile.safeSystemProperties"
                )
            for key in sorted(set(expected_props) & set(sys_props)):
                if sys_props[key] != expected_props[key]:
                    errors.append(
                        f"system.prop: value mismatch for '{key}': "
                        f"got '{sys_props[key]}', expected '{expected_props[key]}'"
                    )

    for rel_path in SHELL_SCRIPTS:
        script_path = module_dir / rel_path
        if script_path.is_file():
            errors.extend(
                _validate_shell_script(script_path, rel_path, compiled_patterns)
            )

    return errors


def validate_all(profile_path: Path, module_dir: Path) -> list[str]:
    profile, errors = validate_profile(profile_path)
    if profile is None or errors:
        return errors
    return validate_module(module_dir, profile)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _zip_mode_for_path(rel_posix: str) -> int:
    if rel_posix.endswith(".sh") or rel_posix.startswith("bin/"):
        return 0o755
    return 0o644


def build_deterministic_zip(module_dir: Path, output_zip: Path) -> tuple[str, int]:
    """Package module_dir into a byte-for-byte deterministic zip with MANIFEST.sha256."""
    if not module_dir.is_dir():
        raise FileNotFoundError(f"Module directory not found: {module_dir}")

    files: dict[str, bytes] = {}
    for candidate in sorted(module_dir.rglob("*")):
        if not candidate.is_file():
            continue
        rel_posix = candidate.relative_to(module_dir).as_posix()
        if rel_posix == MANIFEST_NAME or candidate.name == ".DS_Store":
            continue
        files[rel_posix] = candidate.read_bytes()

    manifest_lines = [
        f"{_sha256_bytes(files[rel_posix])}  {rel_posix}"
        for rel_posix in sorted(files)
    ]
    files[MANIFEST_NAME] = ("\n".join(manifest_lines) + "\n").encode("utf-8")

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        output_zip, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zf:
        for rel_posix in sorted(files):
            info = zipfile.ZipInfo(filename=rel_posix, date_time=FIXED_ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            mode = _zip_mode_for_path(rel_posix)
            info.external_attr = (stat.S_IFREG | mode) << 16
            zf.writestr(info, files[rel_posix], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    zip_bytes = output_zip.read_bytes()
    zip_sha256 = _sha256_bytes(zip_bytes)
    zip_size = len(zip_bytes)
    sidecar = output_zip.with_name(f"{output_zip.name}.sha256")
    sidecar.write_text(f"{zip_sha256}  {output_zip.name}\n", encoding="utf-8", newline="\n")
    return zip_sha256, zip_size


def main(argv: list[str] | None = None) -> int:
    repo_root = _default_repo_root()
    parser = argparse.ArgumentParser(
        description="Validate AndariumX Pixel Edition v0.1 profile and Magisk module."
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=repo_root / "profiles" / "pixel-10-pro.json",
        help="Path to the Pixel Edition JSON profile.",
    )
    parser.add_argument(
        "--module-dir",
        type=Path,
        default=repo_root / "pixel-edition" / "magisk-module",
        help="Path to the Pixel Edition Magisk module directory.",
    )
    parser.add_argument(
        "--build-zip",
        type=Path,
        default=None,
        help="Optional output path for a deterministic Magisk module zip.",
    )
    args = parser.parse_args(argv)

    errors = validate_all(args.profile, args.module_dir)
    if errors:
        print("Pixel Edition validation FAILED:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print(
        f"Pixel Edition validation PASSED "
        f"(profile={args.profile}, module={args.module_dir})"
    )

    if args.build_zip is not None:
        digest, size = build_deterministic_zip(args.module_dir, args.build_zip)
        print(f"Built deterministic zip: {args.build_zip} ({size} bytes, sha256={digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
