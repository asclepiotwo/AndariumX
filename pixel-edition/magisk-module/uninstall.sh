#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
set -u

STATE_DIR="${ANDARIUMX_STATE_DIR:-/data/adb/andariumx}"

rm -f "$STATE_DIR/bin/andariumx-diag" \
	"$STATE_DIR/bin/andariumx-diag.tmp" \
	"$STATE_DIR/boot_attempts" \
	"$STATE_DIR/boot_attempts.tmp" 2>/dev/null || true
rmdir "$STATE_DIR/bin" 2>/dev/null || true

exit 0
