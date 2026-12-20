#!/bin/bash
# Create the Raye Linux 3.0 build chroot and configure apt for the Raye Shade build.
# Requires the prepared workspace (see packaging/README.md) and root privileges.
set -euo pipefail
WS=${WS:-/root/raye-shade-build2}
export WORK=${WORK:-$WS/work} OUT=${OUT:-$WS/out}
export OVERLAY_DIR=${OVERLAY_DIR:-$WS/overlay}
export LOCAL_DEBS=${LOCAL_DEBS:-$WS/local-repo}
export KERNEL_DEBS=${KERNEL_DEBS:-$WS/kernel-debs}
cd "$WS/iso"
./build.sh bootstrap > "$WS/bootstrap.log" 2>&1 || { tail -20 "$WS/bootstrap.log"; exit 1; }
./build.sh apt > "$WS/apt.log" 2>&1 || { tail -40 "$WS/apt.log"; exit 1; }
echo "bootstrap + apt OK"
