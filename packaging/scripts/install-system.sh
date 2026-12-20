#!/bin/bash
# Install the live package set (including local RiftOS/Raye Shade packages) into the chroot.
# Requires a workspace bootstrapped with bootstrap-apt.sh.
set -euo pipefail
WS=${WS:-/root/raye-shade-build2}
export WORK=${WORK:-$WS/work} OUT=${OUT:-$WS/out}
export OVERLAY_DIR=${OVERLAY_DIR:-$WS/overlay}
export LOCAL_DEBS=${LOCAL_DEBS:-$WS/local-repo}
export KERNEL_DEBS=${KERNEL_DEBS:-$WS/kernel-debs}
cd "$WS/iso"
./build.sh install > "$WS/install.log" 2>&1 || { tail -100 "$WS/install.log"; exit 1; }
echo "install OK"
