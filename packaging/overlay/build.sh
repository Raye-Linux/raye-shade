#!/bin/bash
# Build the five Raye Shade overlay packages and stage them as OVERLAY_DIR.
#
# Usage: packaging/overlay/build.sh [--out DIR]
# Default output: packaging/overlay/out
set -euo pipefail

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/../.." && pwd)
out="$here/out"
force=""
while [ $# -gt 0 ]; do
    case "$1" in
        --out) [ $# -ge 2 ] || { echo "build.sh: --out needs a directory" >&2; exit 2; }; out=$2; shift 2 ;;
        --force) force="--force"; shift ;;
        -h|--help) sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "build.sh: unknown argument: $1" >&2; exit 2 ;;
    esac
done
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
mkdir -p "$out/overlay/debs" "$out/overlay/preseed"

echo "== building raye-security, raye-security-audit, raye-security-tools, raye-security-defaults"
# shellcheck disable=SC2086
"$repo/image/build-packages.sh" --out "$out/base" $force \
    raye-security raye-security-audit raye-security-tools raye-security-defaults

echo "== building raye-security-branding 1.1"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/raye-security-branding" "$tmp/base/debs"
cp -a "$here/raye-security-branding/." "$tmp/raye-security-branding/"
( cd "$tmp/raye-security-branding" && dpkg-buildpackage -b -us -uc >"$tmp/build.log" 2>&1 ) || {
    tail -80 "$tmp/build.log"
    exit 1
}
cp "$out/base/debs"/raye-security_*.deb "$out/base/debs"/raye-security-audit_*.deb \
   "$out/base/debs"/raye-security-tools_*.deb \
   "$out/base/debs"/raye-security-defaults_*.deb "$out/overlay/debs/"
cp "$tmp"/raye-security-branding_1.1_*.deb "$out/overlay/debs/"
cp "$here/preseed/raye-security.preseed" "$out/overlay/preseed/"
( cd "$out/overlay/debs" && sha256sum *.deb > ../SHA256SUMS )
echo "== overlay ready: $out/overlay"
ls -l "$out/overlay/debs" "$out/overlay/SHA256SUMS"
