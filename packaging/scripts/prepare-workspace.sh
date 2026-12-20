#!/bin/bash
# Prepare the expected build-workspace directories and stage a copy of the
# patched Raye ISO builder at $WS/iso. Does not download upstream packages,
# prebuilt RiftOS packages or build anything.
#
# Usage: WS=/path/to/workspace packaging/scripts/prepare-workspace.sh
set -euo pipefail
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/../.." && pwd)
WS=${WS:-/root/raye-shade-build2}
mkdir -p "$WS/local-debs" "$WS/local-repo" "$WS/overlay" "$WS/out" "$WS/work" "$WS/build"
if [ -e "$WS/iso" ]; then
    echo "prepare-workspace: $WS/iso already exists; leaving it unchanged"
else
    cp -a "$repo/packaging/raye-iso" "$WS/iso"
    echo "prepare-workspace: copied packaging/raye-iso -> $WS/iso"
fi
cat <<MSG
Workspace directories are ready under $WS.
Still required before an ISO build (not included in the repository):
  - official Raye Linux 3.0 packages / apt access to the Raye archive
  - prebuilt RiftOS packages for packages not rebuilt here (see packaging/README.md)
  - optional offline kernel debs at \$WS/kernel-debs (KERNEL_DEBS)
  - an OVERLAY_DIR built with packaging/overlay/build.sh
  - a LOCAL_DEBS apt repository built with packaging/scripts/build-packages.sh
    + packaging/scripts/assemble-local-repo.py
MSG
