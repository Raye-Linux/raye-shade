#!/bin/bash
# Check the image, rebuild the optional desktop pool, clean the chroot, pack the
# squashfs and write the hybrid ISO. Requires a workspace prepared through
# install-system.sh (or update-chroot.sh) and root privileges.
#
# By default the cached optional desktop pool ($WS/work/desktops) is removed so
# it is gathered again with the current packages, matching the final 3.0 build.
# Set KEEP_DESKTOP_POOL=1 to keep an existing valid pool.
set -euo pipefail
WS=${WS:-/root/raye-shade-build2}
SUDO=${SUDO:-}
if [ -z "${KEEP_DESKTOP_POOL:-}" ]; then
    rm -rf "$WS/work/desktops"
fi
export WORK=${WORK:-$WS/work} OUT=${OUT:-$WS/out}
export OVERLAY_DIR=${OVERLAY_DIR:-$WS/overlay}
export LOCAL_DEBS=${LOCAL_DEBS:-$WS/local-repo}
export KERNEL_DEBS=${KERNEL_DEBS:-$WS/kernel-debs}
export SQUASHFS_PROCS=${SQUASHFS_PROCS:-8}
export SQUASHFS_COMP=${SQUASHFS_COMP:--comp zstd -Xcompression-level 9 -b 1M}
cd "$WS/iso"
echo "=== finish start $(date -Is)"
# shellcheck disable=SC2086
if $SUDO ./build.sh finish > "$WS/finish.log" 2>&1; then
    echo "=== finish OK $(date -Is)"
    ls -lh "$WS/out"
else
    rc=$?
    echo "=== finish rc=$rc $(date -Is)"
    grep -aE '^==>|^ok:|^!!|FAIL|error|Error|not found|Traceback|E: ' "$WS/finish.log" | tail -60 || true
    tail -40 "$WS/finish.log" || true
    exit "$rc"
fi
