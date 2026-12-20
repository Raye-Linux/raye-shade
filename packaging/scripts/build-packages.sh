#!/bin/bash
# Build selected Debian source components from this repository.
#
# Usage: WS=/path/to/workspace packaging/scripts/build-packages.sh [COMPONENT ...]
# Components: theme settings installer store apps update account files wine rift-base
# Default when no component is given: update installer store apps settings theme
# (the component set rebuilt from source for the verified 2026-12-20 ISO).
#
# Environment:
#   WS                build workspace (default /root/raye-shade-build2)
#   SRC               repository root (default: two levels above this script)
#   OUT               output root for built .deb files (default: $WS/local-debs)
#   REPOS             space-separated component list when no positional args are given
#   DEB_BUILD_OPTIONS default "nocheck parallel=8"
#   SKIP_BUILD_DEPS   set to 1 to pass -d to dpkg-buildpackage (used for rift-base
#                     in the verified workspace because its build-deps were not installed)
#
# Notes:
#   - account/ needs vendored Rust crates. account/vendor/ is excluded from git;
#     this script runs `cargo vendor --locked --versioned-dirs vendor` in the build
#     copy when vendor/ is missing (needs cargo and access to crates.io or a cache).
#   - files/ and wine/ are full source packages, but the verified 3.0 ISO used
#     repacked prebuilt RiftOS debs for them (see repack-prebuilt-files-wine.py).
#   - This script builds binary packages only. It does not build the official
#     Raye Linux packages, the upstream prebuilt deps, or the ISO.
set -u
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SRC=${SRC:-"$(CDPATH= cd -- "$here/../.." && pwd)"}
WS=${WS:-/root/raye-shade-build2}
OUT=${OUT:-"$WS/local-debs"}
DEB_BUILD_OPTIONS=${DEB_BUILD_OPTIONS:-"nocheck parallel=8"}
export DEB_BUILD_OPTIONS
mkdir -p "$OUT" "$WS/build"

repos="${*:-${REPOS:-update installer store apps settings theme}}"

source_dir() {
    case "$1" in
        rift-base) printf '%s\n' "$SRC/iso/packages/rift-base" ;;
        theme|settings|installer|store|apps|update|account|files|wine) printf '%s\n' "$SRC/$1" ;;
        *) return 1 ;;
    esac
}

for repo in $repos; do
    srcdir=$(source_dir "$repo") || {
        echo "build-packages: unknown component: $repo" >&2
        exit 2
    }
    if [ ! -f "$srcdir/debian/control" ]; then
        echo "build-packages: $repo: missing $srcdir/debian/control" >&2
        exit 2
    fi
    echo "=== build $repo start $(date -Is)"
    rm -rf "$WS/build/$repo"
    mkdir -p "$WS/build/$repo" "$OUT/$repo"
    cp -a "$srcdir/." "$WS/build/$repo/"
    rm -rf "$WS/build/$repo/.git" "$WS/build/$repo/.pytest_cache"
    if [ "$repo" = account ] && [ ! -d "$WS/build/account/vendor" ]; then
        echo "=== vendoring Rust crates for account"
        ( cd "$WS/build/account" && cargo vendor --locked --versioned-dirs vendor > "$WS/build/account-vendor.log" 2>&1 ) || {
            echo "build-packages: cargo vendor failed (see $WS/build/account-vendor.log)" >&2
            tail -40 "$WS/build/account-vendor.log" >&2 || true
            exit 1
        }
    fi
    # Move any stale .deb left in the shared parent directory aside so only
    # outputs of this build are collected.
    mkdir -p "$WS/build/.stale-debs"
    find "$WS/build" -maxdepth 1 -type f -name '*.deb' -exec mv -f -t "$WS/build/.stale-debs" {} +
    cd "$WS/build/$repo" || exit 1
    opts=(-b -us -uc)
    if [ "${SKIP_BUILD_DEPS:-0}" = 1 ]; then
        opts+=(-d)
    fi
    if dpkg-buildpackage "${opts[@]}" > "$WS/build/$repo.log" 2>&1; then
        echo "=== build $repo OK $(date -Is)"
    else
        rc=$?
        echo "=== build $repo FAILED rc=$rc $(date -Is)"
        tail -80 "$WS/build/$repo.log"
        exit "$rc"
    fi
    shopt -s nullglob
    built=("$WS/build"/*.deb)
    shopt -u nullglob
    if [ "${#built[@]}" -eq 0 ]; then
        echo "build-packages: $repo produced no .deb file" >&2
        exit 1
    fi
    mv -f "${built[@]}" "$OUT/$repo/"
    ls -1 "$OUT/$repo" | sed 's/^/  /'
done
echo "=== ALL DONE $(date -Is)"
