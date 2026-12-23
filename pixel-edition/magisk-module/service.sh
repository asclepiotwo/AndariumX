#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
set -u

STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"
MAX_WAIT="${ANDARIUMX_BOOT_TIMEOUT_SECONDS:-180}"
GETPROP_BIN="${ANDARIUMX_GETPROP_BIN:-getprop}"

case "$MAX_WAIT" in
	''|*[!0-9]*)
		MAX_WAIT=180
		;;
esac
if [ "$MAX_WAIT" -lt 1 ]; then
	MAX_WAIT=1
fi

elapsed=0
boot_completed=0
while [ "$elapsed" -lt "$MAX_WAIT" ]; do
	val="$("$GETPROP_BIN" sys.boot_completed 2>/dev/null || printf '')"
	if [ "$val" = "1" ]; then
		boot_completed=1
		break
	fi
	elapsed=$((elapsed + 1))
	if [ "$elapsed" -lt "$MAX_WAIT" ]; then
		sleep 1
	fi
done

if [ "$boot_completed" = "1" ]; then
	mkdir -p "$STATE_DIR" 2>/dev/null || exit 0
	if printf '0\n' >"$STATE_DIR/boot_attempts.tmp" 2>/dev/null; then
		mv -f "$STATE_DIR/boot_attempts.tmp" "$STATE_DIR/boot_attempts" 2>/dev/null ||
			rm -f "$STATE_DIR/boot_attempts.tmp" 2>/dev/null
	fi
	TIMESTAMP="$(date -u '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || printf 'unknown-time')"
	if printf '%s\n' "$TIMESTAMP" >"$STATE_DIR/last_healthy_boot.tmp" 2>/dev/null; then
		mv -f "$STATE_DIR/last_healthy_boot.tmp" "$STATE_DIR/last_healthy_boot" 2>/dev/null ||
			rm -f "$STATE_DIR/last_healthy_boot.tmp" 2>/dev/null
	fi
fi

exit 0
