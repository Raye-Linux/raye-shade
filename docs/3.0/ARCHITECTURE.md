# Raye Shade 3.0 Architecture

Raye Shade is built as **official Raye Linux 3.0 base + rebuilt RiftOS desktop
experience + Raye Shade identity/security overlay**.

## 1. Layers

```
┌─────────────────────────────────────────────────────────────┐
│ Raye Shade identity & security overlay                      │
│ raye-security-branding 1.1  (marker + exact supplied assets)│
│ raye-security 1.0           (metapackage tool set)         │
│ raye-security-audit 1.0     (read-only local report CLI)    │
│ raye-security-defaults 1.0  (reversible hardening)          │
├─────────────────────────────────────────────────────────────┤
│ RiftOS desktop experience packages (rebuilt / patched /     │
│ repacked, branded Raye Shade)                               │
│ rift-desktop meta, rift-system, theme 1.0.19+rift1,         │
│ rift-shell/style/icon/cursor/sound/polkit, Plymouth/GRUB/   │
│ SDDM themes, apps, settings 2.0.1+rift1, store, account,    │
│ update 1.0.8+rift4, installer/first-run 1.0.8+rift1, files, │
│ wine, patched Plasma +rift10                                │
├─────────────────────────────────────────────────────────────┤
│ Official Raye Linux 3.0 base (unchanged identity)           │
│ raye-release 1.0.47, raye-archive-keyring, raye-system,     │
│ raye-kernel, Ubuntu signed kernel/shim/GRUB, official       │
│ /usr/lib/os-release (ID=raye, PRETTY_NAME="Raye Linux 3.0") │
└─────────────────────────────────────────────────────────────┘
```

## 2. Build pipeline

The patched official ISO builder is published at
[`packaging/raye-iso/`](../../packaging/raye-iso) (base `Raye-Linux/iso`
commit `f1c8629`, four files modified) and is driven by the workspace helpers
in [`packaging/scripts/`](../../packaging/scripts).

```
Raye Linux 3.0 ISO build workspace ($WS)
  $WS/iso                  patched builder (packaging/raye-iso)
  $WS/rift-src             this repository's 3.0 source tree
  $WS/local-debs/<repo>    component packages built from source
  $WS/rift-old-debs/...    prebuilt RiftOS/Raye packages (not published)
  $WS/local-repo           merged local apt repo: highest version per
                           (Package, Architecture); skip rift-release,
                           rift-archive-keyring and debug packages
  $WS/overlay              overlay debs + preseed (four in verified ISO;
                           local tree adds raye-security-tools)
  $WS/kernel-debs          offline Raye kernel debs (KERNEL_DEBS)

bootstrap-apt.sh
  ├─ build.sh bootstrap    → mmdebstrap chroot (Ubuntu resolute)
  └─ build.sh apt          → replace apt sources with official ubuntu.sources
                             + Raye keyring/mirrors bootstrap; add local RiftOS
                             repo file:/var/cache/raye-shade-local with package
                             pin 1002; noninteractive conffile options
                             (confdef/confold/confmiss); preserve existing
                             official mozilla.sources on reruns

install-system.sh
  └─ build.sh install      → install raye-release first, pin installable kernel,
                             early overlay preseed, apt install live.list
                             (220 entries incl. rift-desktop) + full-upgrade,
                             optional REINSTALL_PKGS hook, install overlay debs
                             + debconf preseed, service helper symlinks
                             (/usr/bin/lib for WhatWeb, impacket symlinks),
                             store offline kernel/grub debs, casper.conf,
                             locale-gen, hostname raye, update-initramfs

update-chroot.sh (optional package refresh on an existing chroot)
  └─ copy local-repo into chroot, apt-get install --reinstall of installed
     RiftOS/Raye Shade packages, update-initramfs -u -k all

finish-iso.sh
  └─ build.sh finish       → mount chroot, check_image, gather_desktop_pool,
                             umount, clean_image, make_iso
       check_image: no snapd/apport/whoopsie/pro, official os-release,
         Firefox deb, rsync/netplan, RiftOS desktop layout, WhatWeb/impacket
         helper links, French session test
       gather_desktop_pool: offline desktop pool (rift-hyprland,
         rift-plasma-standard, rift-kde-dolphin + deps) into /raye/desktops
       clean_image: remove build apt files/cache/sources/preferences,
         restore official raye.sources, clear logs/machine-id, reset resolv.conf
       make_iso: mksquashfs (zstd level 9, 1M block), live boot files, desktop
         pool, branded grub.cfg, official live theme, .disk files, hybrid
         BIOS/UEFI ISO with xorriso
```

Project-local selections used for the 3.0 ISO (not part of upstream RiftOS or
official Raye builder):

- `build.sh` in `packaging/raye-iso` adds `OVERLAY_DIR`, `LOCAL_DEBS`,
  `REINSTALL_PKGS`, extra subcommands and the fixes listed in
  [`packaging/README.md`](../../packaging/README.md).
- `config/live.list` has 220 entries: official Raye base, Calamares, language
  packs, 26 cybersecurity packages, RiftOS desktop meta `rift-desktop` and its
  desktop/apps/store/settings/update/account/files/wine components, Plasma,
  standard KDE apps, Firefox deb, Flatpak, printing/audio/Bluetooth, etc.
- `local-repo` held 70 packages (~716 MB) for the final build; `rift-release`
  and `rift-archive-keyring` are skipped so official `raye-release` 1.0.47
  stays authoritative.
- `raye-security-branding` 1.1 installs only the identity marker
  `/usr/lib/raye-shade/raye-shade-release` and the exact supplied logo and
  wallpaper under `/usr/share/raye-shade/branding/`. Boot, sign-in, desktop,
  icon and wallpaper theming are owned by the theme packages.

## 3. Live boot and session flow

```
Firmware (UEFI/OVMF or BIOS/SeaBIOS)
  → GRUB live menu (plain text, grayscale highlight:
      "Try Raye Shade without installing" / "Install Raye Shade")
  → /casper/vmlinuz + /casper/initrd (boot=casper noprompt nopersistent rift.try)
  → Plymouth theme rift: black screen → monochrome Windows 11 mark →
      one-shot 4-piece SDF morph into centered grayscale Raye Shade mark
      (64 morph-* frames, no lettering, no loop, handoff forces final mark)
  → casper-bottom:
       15autologin writes /etc/sddm.conf User=raye
       16rift_setup selects Session=rift-try.desktop (rift.try) or
         rift-setup.desktop (Install Raye Shade)
  → SDDM (Wayland on KWin, Current=rift theme; sddm-rift.conf)
  → autologin raye → /usr/libexec/rift-try-session
       • Install Raye Shade desktop icon
       • pins Install Raye Shade first in riftshellrc Start pins
       • disables live screen lock
       • creates "You're trying Raye Shade" autostart notice
       • execs plasma.desktop's command (startplasma-wayland)
  → Plasma Wayland + KWin + RiftOS shell + Raye Shade theme
  → first-run welcome window (rift-first-run, autostart for first sign-in)
```

Installed system after Setup uses the same `sddm-rift.conf`,
`sddm-theme-rift.conf` and `sddm-wayland-rift.conf`, with normal login; the
first-desktop service creates localized folders/Recycle Bin and runs first-run.

## 4. Theme, shell, settings and application architecture

- **Theme package `rift-theme` and related theme packages**
  (`theme/`): design tokens (`theme/tokens/`), KDE color schemes, Konsole
  schemes, Plasma desktop theme/style (KStyle + KDecoration), look-and-feel,
  icon/cursor/sound themes, SDDM/GRUB/Plymouth themes, lock/sign-in QML.
  Key 3.0 fixes: stronger Night/Day control/separator/surface strokes; KStyle
  plugin accepts the advertised `"Raye Shade"` key (also keeps `"rift"` alias),
  fixing dark Qt Widgets fallback in Light Mode; KDecoration top resize band
  (`extTop = extSize`) restores top edge/corner resizing; GTK 3/4 + libadwaita
  sync helper `/usr/libexec/rift-color-sync` installed from
  `theme/session/rift-color-sync`; `theme/tokens/accent.py` and color-sync
  honour `kdedefaults/kdeglobals`; exact supplied Dark/Light PNG wallpapers
  (`1671x941.png` in `Rift`, `1672x941.png` in `Rift-Lumen`);
  64-frame Plymouth morph animation
  and smaller installer icon (`theme/art/installer_icon.py`).
- **Shell (`theme/shell/`)**: QML/C++ plugin `org.rift.shell` and plasmoids
  (`org.rift.start`, `org.rift.taskbar`, `org.rift.quicksettings`,
  `org.rift.clock`), quick links, search, security catalog JS
  (`securitycatalog.js` generated from `tools.json` / `packages.json`), live
  `SecurityTools` singleton (`securitytools.{h,cpp}`), window style/tabbox.
- **Settings (`settings/`)**: Qt 6/Kirigami single-window settings app with
  QML pages and C++ backends (Qt resources compiled into the binary).
  `appearance.cpp` applies mode wallpaper explicitly to all Plasma desktops,
  always rewrites explicit `ColorScheme` via `rift-accent` after look-and-feel
  apply, and syncs GTK; mode-aware previews in `ColorsPage.qml`,
  `ThemesPage.qml`, `ThemesChoice.qml`, `PersonalizationPage.qml`;
  `wallpaper.cpp` scans `Rift*` wallpaper packages.
- **Update (`update/`)**: Python engine `/usr/libexec/rift-update`,
  notification helper, systemd system/user units, apt/history/state
  integration, snapper restore points, OTA GitHub release handling, pause/
  active-hours/auto-restart state.
- **Account (`account/`)**: Rust daemon `rift-accountd` + QML module, user
  systemd units, `org.rift.Account1` D-Bus used by Settings/Store.
- **Store (`store/`)**: Qt 6/QML store, Flatpak/APT/AppImage/.deb handling,
  migration script, KRunner plugin, Windows UI helper package.
- **Installer (`installer/`)**: Calamares 3.3 configuration + QML
  `org.rift.setup` module + `rift-try-session` / `rift-setup-session` +
  `rift-first-run` welcome. Sidebar logo 18 px with PreserveAspectFit.
- **Apps (`apps/`)**: nine packages plus portal and app identity (Terminal,
  Notepad, Task Manager, Snipping Tool, Calculator, Camera, Photos, Device
  Manager, Sticky Notes, Game Bar, screen sharing, etc. — branded for Raye
  Shade).
- **Files (`files/`) and Wine/gaming (`wine/`, `desktop/`, `archive/`,
  `community/`)**: Dolphin fork, Wine layer with Raye Shade patches,
  desktop/Plasma patch sets, archive engine, community app. In the 3.0 ISO,
  `rift-files` and `rift-wine` were repacked from prebuilt debs with the
  published branding patches (see `packaging/scripts/repack-prebuilt-files-wine.py`).

## 5. Branding and asset flow

```
Supplied originals (exact copies kept in repo, no personal paths):
  packages/raye-security-branding/assets/... (earlier 1.0 add-on assets)
  packaging/overlay/raye-security-branding/payload/... (1.1 exact source assets)
  theme/art/... source pipeline + supplied Dark/Light PNG wallpapers
        │
        ▼
theme/art scripts generate/derive:
  • logo source / icon sizes / pixmaps (art/logo.py, art/logo_boot.py)
  • installer illustrations and SetupBackground (art/installer_icon.py)
  • Plymouth 64 morph frames + rift.script (art/logo_boot.py, plymouth.py)
  • GRUB theme assets, SDDM background/logo, sign-in assets
  • mode default wallpapers (exact supplied files, not regenerated)
        │
        ▼
Built theme/installer packages → installed in chroot
raye-security-branding 1.1 additionally ships exact source files at
  /usr/share/raye-shade/branding/{rayesecu.png,wallpaper.png}
  and identity marker /usr/lib/raye-shade/raye-shade-release
```

## 6. Local repository and package relationships

- `packaging/scripts/assemble-local-repo.py` merges `local-debs` (priority 1
  for equal version) with `rift-old-debs` (priority 0), keeping the highest
  version per `(Package, Architecture)`, skipping `rift-release`,
  `rift-archive-keyring` and debug packages, generating `Packages` with
  `dpkg-scanpackages --multiversion`, and mirroring into `$WS/work/debs`.
- Same-version rebuilt packages were reinstalled with `apt-get --reinstall`
  (via `REINSTALL_PKGS` / `update-chroot.sh`); theme/settings/installer got
  version bumps (`1.0.19+rift1`, `2.0.1+rift1`, `1.0.8+rift1`).
- `rift-desktop` pulls desktop dependencies and configures SDDM Wayland,
  `/etc/skel` first-desktop service, diversions, KRunner defaults, CUPS/
  FluidSynth tweaks. `rift-system` no longer conflicts with `raye-system`
  (conflicting files removed from rift-base source/packaging) and depends on
  `raye-release`.
- `raye-security*` overlay packages depend on unversioned `raye-release` so
  official Raye stable updates continue through Raye Update.
- 25 security launchers live in `theme/shell`; the 42-tool catalog is compiled
  into `securitycatalog.js`.
- Known failure modes and their resolutions are recorded in
  [`packaging/README.md`](../../packaging/README.md) and
  [`PUBLICATION.md`](PUBLICATION.md): noninteractive conffile handling for
  diverted autostart files, preserving `mozilla.sources` when re-running
  `configure_apt`, restoring local apt sources before a rerun of `finish`,
  avoiding the old destructive `assemble_repo.py`, and reinstalling
  same-version rebuilt packages.

## 7. Source-only security add-on layer (2026-12-20)

The source tree adds a separable security-tool helper without touching
official Raye Linux base source. None of this is in the verified 2026-12-20
official ISO.

- **Isolation / extension points:** all changes are inside Raye Shade's own
  tree — `packages/raye-security-tools/`, `theme/`, and the local overlay/image
  build lists (`image/build-packages.sh`, `packaging/overlay/build.sh`,
  `config/packages/raye-security.list`, `tests/test_overlay.py`). Official base
  identity files, package manager configuration, boot chain and upstream code
  are not patched.
- **Declared compatibility:** official Raye Linux 3.0 (`ID=raye`,
  `VERSION_ID=3.*`, `VERSION_CODENAME=resolute`; Ubuntu 26.04 archive).
  `raye-security-tools` checks `/etc/os-release`; `inventory` stays usable and
  read-only on other bases, and mutating actions refuse unless `--force` is
  passed for testing. Package installs/removals go through distribution
  `apt-get`; uninstall removes only generated wrapper files carrying the
  helper's marker and never base packages.
- **Security helper flow:** CLI `inventory`/`repair`/`install`/`uninstall`/
  `verify` -> `SecurityTools` QML singleton (`theme/shell/lib/src/`)->
  `SecurityView.qml` / `SecurityActionButton.qml`; catalog metadata lives in
  `theme/shell/menus/security-catalog/packages.json` and compiles to
  `securitycatalog.js` via `gen-security-catalog.py`. With no helper (or in
  tests) the view falls back to static catalog status and offers no action.
