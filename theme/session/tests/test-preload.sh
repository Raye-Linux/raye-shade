#!/bin/sh
# Checks session/rift-preload, the service that warms the shared visual
# components before the sign-in screen is shown:
#
#  - it exits 0 and prints nothing, also when nothing is installed;
#  - it reads every shared visual component we ship a path for: the SDDM
#    theme, the sign-in module and its pictures, the splash and logout
#    screens, the Rift shell/desktop QML, both static wallpapers, the
#    animated wallpaper plugin and the supplied MP4 animations and stills,
#    the eye, Kirigami and the Inter faces;
#  - it reads nothing under an account's home or the fixture's /etc, and
#    nothing outside the fixture root (no real host file);
#  - it writes nothing.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
script=$here/../rift-preload

work=$(mktemp -d "${TMPDIR:-/tmp}/rift-preload.XXXXXX")
trap 'rm -r -f -- "$work"' EXIT INT TERM

fails=0
checks=0
ok() {
    checks=$((checks + 1))
    if ! eval "$2"; then
        echo "FAIL: $1"
        fails=$((fails + 1))
    fi
}

root=$work/root
bin=$work/bin
log=$work/cat.log
mkdir -p "$root" "$bin"

make_file() {
    mkdir -p "$root/$(dirname "$1")"
    printf 'x\n' > "$root/$1"
}

# Everything the service is expected to read.
for f in \
    usr/share/sddm/themes/rift/Main.qml \
    usr/share/sddm/themes/rift/theme.conf \
    usr/lib/x86_64-linux-gnu/qt6/qml/org/rift/signin/Backdrop.qml \
    usr/lib/x86_64-linux-gnu/qt6/qml/org/rift/signin/qmldir \
    usr/lib/x86_64-linux-gnu/qt6/qml/org/rift/shell/qmldir \
    usr/share/plasma/plasmoids/org.rift.taskbar/contents/ui/main.qml \
    usr/share/plasma/plasmoids/org.rift.start/contents/ui/start/StartView.qml \
    usr/share/rift/shell/osd/Volume.qml \
    usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreen.qml \
    usr/share/plasma/desktoptheme/rift/widgets/background.svg \
    usr/share/plasma/look-and-feel/org.rift.night.desktop/contents/splash/Splash.qml \
    usr/share/plasma/look-and-feel/org.rift.night.desktop/contents/logout/Logout.qml \
    usr/share/plasma/look-and-feel/org.rift.night.desktop/contents/defaults \
    usr/share/plasma/look-and-feel/org.rift.night.desktop/metadata.json \
    usr/share/plasma/look-and-feel/org.rift.day.desktop/contents/splash/Splash.qml \
    usr/share/rift/signin/rift-night-blur-3840.jpg \
    usr/share/rift/signin/first-login-marker.png \
    usr/share/rift/signin/icons/power.svg \
    usr/share/wallpapers/Rift/contents/images/3840x2160.png \
    usr/share/wallpapers/Rift-Lumen/contents/images/3840x2160.png \
    usr/share/wallpapers/Rift/metadata.json \
    usr/share/plasma/wallpapers/org.rift.animated/contents/ui/main.qml \
    usr/share/plasma/wallpapers/org.rift.animated/metadata.json \
    usr/share/rift/wallpapers/motion/sombre_rapide_4K.mp4 \
    usr/share/rift/wallpapers/motion/clair_rapide_4K.mp4 \
    usr/share/rift/wallpapers/motion/sombre_rapide_4K.jpg \
    usr/share/rift/wallpapers/motion/clair_rapide_4K.jpg \
    usr/share/pixmaps/rift-eye.png \
    usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/kirigami/qmldir \
    usr/share/fonts/opentype/inter/Inter-Regular.otf \
    usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf
do
    make_file "$f"
done

# Things it must never read.
make_file home/alice/private.txt
make_file root/.bashrc
make_file etc/shadow
# Not a visual kind: the walk skips it even inside a warmed folder.
make_file usr/share/sddm/themes/rift/README.txt

cat > "$bin/cat" <<'EOF'
#!/bin/sh
for a in "$@"; do
    [ "$a" = "--" ] || printf '%s\n' "$a" >> "$RIFT_PRELOAD_LOG"
done
exit 0
EOF
chmod +x "$bin/cat"

find "$root" -type f | sort > "$work/before"

if out=$(PATH="$bin:$PATH" RIFT_PRELOAD_ROOT="$root" RIFT_PRELOAD_LOG="$log" \
        sh "$script" 2>&1); then rc=0; else rc=$?; fi
ok "exits 0" '[ "$rc" = 0 ]'
ok "prints nothing" '[ -z "$out" ]'
ok "reads something" '[ -s "$log" ]'

warmed() {
    grep -Fxq "$root/$1" "$log"
}
ok "warms the SDDM theme" 'warmed usr/share/sddm/themes/rift/Main.qml'
ok "warms the SDDM theme config" 'warmed usr/share/sddm/themes/rift/theme.conf'
ok "warms the sign-in module" 'warmed usr/lib/x86_64-linux-gnu/qt6/qml/org/rift/signin/Backdrop.qml'
ok "warms the sign-in pictures" 'warmed usr/share/rift/signin/rift-night-blur-3840.jpg'
ok "warms the sign-in icons" 'warmed usr/share/rift/signin/icons/power.svg'
ok "warms the splash" 'warmed usr/share/plasma/look-and-feel/org.rift.night.desktop/contents/splash/Splash.qml'
ok "warms the day splash too" 'warmed usr/share/plasma/look-and-feel/org.rift.day.desktop/contents/splash/Splash.qml'
ok "warms the logout screen" 'warmed usr/share/plasma/look-and-feel/org.rift.night.desktop/contents/logout/Logout.qml'
ok "warms the shell QML" 'warmed usr/lib/x86_64-linux-gnu/qt6/qml/org/rift/shell/qmldir'
ok "warms the desktop plasmoids" 'warmed usr/share/plasma/plasmoids/org.rift.start/contents/ui/start/StartView.qml'
ok "warms the OSD QML" 'warmed usr/share/rift/shell/osd/Volume.qml'
ok "warms the lock screen overlay" 'warmed usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreen.qml'
ok "warms the desktop theme" 'warmed usr/share/plasma/desktoptheme/rift/widgets/background.svg'
ok "warms the dark wallpaper" 'warmed usr/share/wallpapers/Rift/contents/images/3840x2160.png'
ok "warms the light wallpaper" 'warmed usr/share/wallpapers/Rift-Lumen/contents/images/3840x2160.png'
ok "warms the animated wallpaper plugin" 'warmed usr/share/plasma/wallpapers/org.rift.animated/contents/ui/main.qml'
ok "warms the dark animation" 'warmed usr/share/rift/wallpapers/motion/sombre_rapide_4K.mp4'
ok "warms the light animation" 'warmed usr/share/rift/wallpapers/motion/clair_rapide_4K.mp4'
ok "warms the dark still" 'warmed usr/share/rift/wallpapers/motion/sombre_rapide_4K.jpg'
ok "warms the light still" 'warmed usr/share/rift/wallpapers/motion/clair_rapide_4K.jpg'
ok "warms the first-sign-in eye" 'warmed usr/share/pixmaps/rift-eye.png'
ok "warms Kirigami Units" 'warmed usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/kirigami/qmldir'
ok "warms the Inter faces" 'warmed usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'

ok "does not read an account's home" '! grep -Fq "$root/home/" "$log"'
ok "does not read root's home" '! grep -Fq "$root/root/" "$log"'
ok "does not read /etc" '! grep -Fq "$root/etc/" "$log"'
ok "skips non-visual files" '! grep -Fq "README.txt" "$log"'

outside=0
while IFS= read -r p; do
    case "$p" in
        "$root"/*) ;;
        *) outside=1 ;;
    esac
done < "$log"
ok "reads nothing outside the fixture root" '[ "$outside" = 0 ]'

find "$root" -type f | sort > "$work/after"
ok "writes nothing" 'cmp -s "$work/before" "$work/after"'

# Missing installation: still quiet and successful.
if out=$(PATH="$bin:$PATH" RIFT_PRELOAD_ROOT="$work/nothing" RIFT_PRELOAD_LOG="$work/empty.log" \
        sh "$script" 2>&1); then rc=0; else rc=$?; fi
ok "a missing installation exits 0" '[ "$rc" = 0 ]'
ok "a missing installation prints nothing" '[ -z "$out" ]'

# A set -u caller must not trip over it.
if ( set -u; PATH="$bin:$PATH" RIFT_PRELOAD_ROOT="$root" RIFT_PRELOAD_LOG="$work/log2"
     export PATH RIFT_PRELOAD_ROOT RIFT_PRELOAD_LOG; . "$script" ) >/dev/null 2>&1; then
    rc=0
else
    rc=$?
fi
ok "set -u does not trip it" '[ "$rc" = 0 ]'

echo "$checks checks, $fails failed"
[ "$fails" = 0 ]
