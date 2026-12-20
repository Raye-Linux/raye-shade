#!/bin/bash
# Refresh built packages inside $WS/work/chroot from $WS/local-repo and rebuild
# the initramfs. Leaves the chroot ready for finish-iso.sh.
# Requires root privileges (mounts /proc, /sys, /dev, /run inside the chroot).
set -euo pipefail
WS=${WS:-/root/raye-shade-build2}
R=$WS/work/chroot
LOCAL=$WS/local-repo
LOG=${LOG:-$WS/ux-chroot-update.log}
exec > >(tee "$LOG") 2>&1

mounted=()
cleanup() { for ((i=${#mounted[@]}-1;i>=0;i--)); do umount -l "${mounted[$i]}" 2>/dev/null || true; done; }
trap cleanup EXIT
for m in proc sys dev dev/pts run; do mkdir -p "$R/$m"; done
mount -t proc proc "$R/proc"; mounted+=("$R/proc")
mount -t sysfs sys "$R/sys"; mounted+=("$R/sys")
mount --bind /dev "$R/dev"; mounted+=("$R/dev")
mount --bind /dev/pts "$R/dev/pts"; mounted+=("$R/dev/pts")
mount -t tmpfs tmpfs "$R/run"; mounted+=("$R/run")
mkdir -p "$R/run/systemd/resolve"
cp -L /etc/resolv.conf "$R/run/systemd/resolve/stub-resolv.conf"

rm -rf "$R/var/cache/raye-shade-local"
mkdir -p "$R/var/cache/raye-shade-local"
cp "$LOCAL/Packages" "$R/var/cache/raye-shade-local/"
cp "$LOCAL"/*.deb "$R/var/cache/raye-shade-local/"
echo "deb [trusted=yes] file:/var/cache/raye-shade-local ./" > "$R/etc/apt/sources.list.d/raye-shade-local.list"
pkgs=$(awk '/^Package:/{print $2}' "$LOCAL/Packages" | sort -u | tr '\n' ' ')
cat > "$R/etc/apt/preferences.d/00-raye-shade-local.pref" <<PREF
Package: $pkgs
Pin: origin ""
Pin-Priority: 1002
PREF

run_root() {
    chroot "$R" /usr/bin/env -i HOME=/root TERM=dumb LANG=C.UTF-8 DEBIAN_FRONTEND=noninteractive \
        PATH=/usr/sbin:/usr/bin:/sbin:/bin "$@"
}

run_root apt-get update -q
wanted=""
for p in rift-theme rift-style rift-icon-theme rift-cursor-theme rift-sound-theme rift-shell \
         plymouth-theme-rift grub-theme-rift sddm-theme-rift rift-polkit-agent rift-settings \
         calamares-settings-rift qml6-module-org-rift-setup rift-first-run; do
    if run_root dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'install ok installed'; then
        wanted="$wanted $p"
    fi
done
if [ -z "$wanted" ]; then
    echo "update-chroot: none of the expected RiftOS packages are installed in $R" >&2
    exit 1
fi
echo "upgrading:$wanted"
# --reinstall is required when a package was rebuilt at the same version.
# shellcheck disable=SC2086
run_root apt-get install -y -q --reinstall \
    -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold $wanted

echo '=== initramfs rebuild'
run_root update-initramfs -u -k all

echo '=== installed versions after update'
# shellcheck disable=SC2086
run_root dpkg-query -W -f='${Package}\t${Version}\t${Status}\n' $wanted
echo '=== install log'
echo "log: $LOG"
