#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
set -u

if [ -n "${ANDARIUMX_MODDIR:-}" ]; then
	MODDIR="$ANDARIUMX_MODDIR"
else
	case "$0" in
		*/*)
			MODDIR="${0%/*}"
			;;
		*)
			MODDIR="."
			;;
	esac
fi

STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"

ENABLE_IDENTITY_PROPS=1
ENABLE_BOOTLOOP_GUARD=1
BOOTLOOP_MAX_ATTEMPTS=3
ENABLE_DIAG_TOOL=1

if [ -f "$MODDIR/config.env" ]; then
	# shellcheck source=/dev/null
	. "$MODDIR/config.env"
fi

# Sanitize numeric threshold; fall back to 3 on invalid or non-positive values.
case "$BOOTLOOP_MAX_ATTEMPTS" in
	''|*[!0-9]*)
		BOOTLOOP_MAX_ATTEMPTS=3
		;;
esac
if [ "$BOOTLOOP_MAX_ATTEMPTS" -lt 1 ]; then
	BOOTLOOP_MAX_ATTEMPTS=3
fi

mkdir -p "$STATE_DIR" 2>/dev/null || exit 0

if [ "$ENABLE_DIAG_TOOL" = "1" ] && [ -f "$MODDIR/bin/andariumx-diag" ]; then
	if mkdir -p "$STATE_DIR/bin" 2>/dev/null; then
		cp -f "$MODDIR/bin/andariumx-diag" "$STATE_DIR/bin/andariumx-diag.tmp" 2>/dev/null &&
			chmod 0755 "$STATE_DIR/bin/andariumx-diag.tmp" 2>/dev/null &&
			mv -f "$STATE_DIR/bin/andariumx-diag.tmp" "$STATE_DIR/bin/andariumx-diag" 2>/dev/null ||
			rm -f "$STATE_DIR/bin/andariumx-diag.tmp" 2>/dev/null
	fi
fi

# Magisk automatically applies $MODDIR/system.prop when the module is enabled.
# This script does not apply any runtime resetprop calls. When
# ENABLE_IDENTITY_PROPS=0, runtime identity override logic is skipped; to prevent
# Magisk from loading system.prop on future boots, remove/rename system.prop or
# disable the module with $MODDIR/disable.
if [ "$ENABLE_IDENTITY_PROPS" = "0" ]; then
	:
fi

if [ "$ENABLE_BOOTLOOP_GUARD" = "1" ]; then
	ATTEMPTS_FILE="$STATE_DIR/boot_attempts"
	ATTEMPTS_TMP="$STATE_DIR/boot_attempts.tmp"
	ATTEMPTS=0
	if [ -f "$ATTEMPTS_FILE" ]; then
		RAW_ATTEMPTS="$(cat "$ATTEMPTS_FILE" 2>/dev/null || printf '0')"
		case "$RAW_ATTEMPTS" in
			''|*[!0-9]*)
				ATTEMPTS=0
				;;
			*)
				ATTEMPTS="$(printf '%s' "$RAW_ATTEMPTS" | sed 's/^0*\([0-9]\)/\1/')"
				;;
		esac
	fi

	NEXT_ATTEMPTS=$((ATTEMPTS + 1))
	if printf '%s\n' "$NEXT_ATTEMPTS" >"$ATTEMPTS_TMP" 2>/dev/null; then
		mv -f "$ATTEMPTS_TMP" "$ATTEMPTS_FILE" 2>/dev/null ||
			rm -f "$ATTEMPTS_TMP" 2>/dev/null
	fi

	if [ "$NEXT_ATTEMPTS" -ge "$BOOTLOOP_MAX_ATTEMPTS" ]; then
		TIMESTAMP="$(date -u '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || printf 'unknown-time')"
		: >"$MODDIR/disable" 2>/dev/null || true
		printf '%s boot_attempts=%s threshold=%s action=disabled reason=bootloop_guard_triggered\n' \
			"$TIMESTAMP" "$NEXT_ATTEMPTS" "$BOOTLOOP_MAX_ATTEMPTS" \
			>>"$STATE_DIR/recovery.log" 2>/dev/null || true
	fi
fi

exit 0
