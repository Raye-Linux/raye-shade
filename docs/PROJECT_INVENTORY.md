# Raye Shade project inventory

Status as of 2026-12-23.

This is the source map for Raye Shade: which repository is active, where the
OS source lives, and which files to edit for common changes.

Raye Shade is built from **multiple source layers**, not one single OS source
file:

1. the **Raye Shade 3.0 monorepo** in this repository (`Raye-Linux/raye-shade`);
2. the **official Raye Linux 3.0 base packages** from the official Raye
   archive (installed unchanged);
3. the **patched ISO builder** tracked under `packaging/raye-iso/`.

## 1. Repositories and status policy

| Repository | Status | Role and policy |
|---|---|---|
| [`Raye-Linux/raye-shade`](https://github.com/Raye-Linux/raye-shade) | **Active** | The active Raye Shade development repository and source of truth for Raye Shade. All Raye Shade development belongs here. |
| [`Vivihi01/security`](https://github.com/Vivihi01/security) | **ARCHIVED / LEGACY / DEPRECATED** | Former cybersecurity-edition project, superseded by Raye Shade. Preserved for its history only. Do not use it as the active development repository or as a source of truth for Raye Shade. Do not create new commits, features, or pull requests there. Do not delete the repository or its history. |

- **Current project:** Raye Shade, developed in
  [`Raye-Linux/raye-shade`](https://github.com/Raye-Linux/raye-shade).
- **Legacy project:** `Vivihi01/security`, retained as an archived/legacy
  historical repository only.
- Historical design documents (`docs/PLAN.md`, `docs/UPSTREAM.md`) are preserved
  for provenance; references in them to earlier repositories do not indicate
  active development outside `Raye-Linux/raye-shade`.

## 2. Open, find and modify the OS source

Active repository: <https://github.com/Raye-Linux/raye-shade>

```sh
git clone https://github.com/Raye-Linux/raye-shade.git
cd raye-shade

# Complete Raye Shade 3.0 source publication plus the latest fixes:
git switch feat/complete-raye-shade-3.0-source
```

Normal contributions open pull requests against `dev` (see
[`../README.md`](../README.md) → Contributing). The complete 3.0 source
publication and the latest desktop/wallpaper/security-tool fixes are on
`feat/complete-raye-shade-3.0-source`.

Once inside the checkout, start from these files:

| Goal | Open these files first |
|---|---|
| Build or change the ISO / installed package list | `packaging/raye-iso/build.sh`, `packaging/raye-iso/config/live.list`, `packaging/scripts/` |
| Change the desktop look, shell, Start menu or wallpapers | `theme/tokens/rift-tokens.json`, `theme/lookandfeel/`, `theme/shell/plasmoids/`, `theme/wallpaper/`, `theme/wallpaper-animated/` |
| Change the Settings app | `settings/src/main.cpp`, `settings/src/backends/`, `settings/src/qml/pages/` |
| Change the installer or first-run setup | `installer/etc/calamares/`, `installer/qml/`, `installer/app/` |
| Change base system packages | `iso/packages/rift-base/debian/`, `iso/packages/rift-base/release/` |
| Change cybersecurity tools, catalog or launchers | `packages/raye-security-tools/raye-security-tools`, `theme/shell/menus/raye-security-tool`, `theme/shell/menus/security-catalog/tools.json`, `theme/shell/menus/gen-security-catalog.py` |
| Change Raye Shade branding overlay | `packaging/overlay/raye-security-branding/` |
| Read the full component map | `docs/PROJECT_INVENTORY.md` (this file), `docs/3.0/COMPONENTS.md`, `docs/3.0/ARCHITECTURE.md` |

Section 4 maps every component in detail; section 3 explains what is not in
this repository (the official Raye Linux base packages).

## 3. Where each layer of the OS lives

| Layer | Source location | Notes |
|---|---|---|
| Raye Shade 3.0 desktop and adapted OS source | This repository: `theme/`, `settings/`, `installer/`, `apps/`, `store/`, `update/`, `account/`, `files/`, `archive/`, `desktop/`, `wine/`, `iso/packages/rift-base/`, `kernel/`, `community/` | The complete adapted source tree used to build Raye Shade 3.0. |
| Raye Shade identity and security overlay | `packaging/overlay/raye-security-branding/` (3.0 branding 1.1), `packages/raye-security*`, `theme/shell/menus/security-catalog/` | `raye-security-branding` 1.1 supplies `/usr/lib/raye-shade/raye-shade-release`, logo and wallpaper overlay assets. |
| ISO builder and inclusion list | `packaging/raye-iso/`, `packaging/scripts/`, `packaging/overlay/build.sh` | `packaging/raye-iso` is `Raye-Linux/iso` commit `f1c8629` plus four local changes; `packaging/README.md` lists them. |
| Official Raye Linux 3.0 base | Official Raye archive packages, **not in this repository** | `raye-release`, `raye-archive-keyring`, `raye-system`, `raye-kernel` and Ubuntu 26.04 (`resolute`) base packages. This repository does not modify official base identity files such as `/usr/lib/os-release`, `/etc/os-release`, `lsb-release`, `issue`, `issue.net` or `motd/10-help-text`. |

**To modify the official Raye Linux base itself** (base release identity,
archive keyring, base system packages, kernel packages), you need the source
owned by the Raye Linux base maintainers, not this repository. Raye Shade
consumes those packages from the official archive and adds the desktop,
theme, installer, security and ISO-build layers above them.

## 4. Where to edit: common changes

| To change… | Start here | Notes |
|---|---|---|
| Raye Shade identity marker / overlay logo / overlay wallpaper | `packaging/overlay/raye-security-branding/` (`payload/usr/lib/raye-shade/raye-shade-release`, `payload/usr/share/raye-shade/branding/`, `debian/`) | This is the 1.1 overlay used in the 3.0 ISO. The older 1.0 add-on source in `packages/raye-security-branding/` is preserved for history only. |
| Colours, accents, design tokens | `theme/tokens/rift-tokens.json`, `theme/tokens/generate.py`, `theme/tokens/accent.py`, `theme/colors/`, `theme/desktoptheme/` | Theme token generators and colour schemes. |
| Light / Dark look-and-feel | `theme/lookandfeel/org.rift.day.desktop/contents/defaults`, `theme/lookandfeel/org.rift.night.desktop/contents/defaults` | Default colours, fonts and Plasma settings for each mode. |
| Static wallpapers | `theme/wallpaper/Rift/contents/images/3840x2160.png` (Dark), `theme/wallpaper/Rift-Lumen/contents/images/3840x2160.png` (Light) | Plasma image wallpapers, with `metadata.json` beside each package. |
| Animated wallpapers | `theme/wallpaper-animated/org.rift.animated/contents/ui/{main.qml,rest.js}`, `theme/wallpaper-animated/motion/`, `theme/config/systemd/user/plasma-plasmashell.service.d/rift-animated-wallpaper.conf` | Video playback logic, 4K MP4/WebM assets and plasmashell software-decoding drop-in. |
| Plasma/Qt style and window decoration | `theme/style/kstyle/riftstyle.cpp`, `theme/style/kdecoration/riftdecoration.cpp` | Widget style and KWin decoration behaviour (including resize bands). |
| Shell, Start menu, taskbar, quick settings | `theme/shell/plasmoids/` (`org.rift.start`, `org.rift.taskbar`, `org.rift.quicksettings`, `org.rift.clock`, …), `theme/shell/lib/`, `theme/shell/menus/` | QML/Plasmoids and C++ plugins. |
| Cybersecurity application menu, catalog and tool launchers | `theme/shell/menus/security-catalog/tools.json`, `theme/shell/menus/security-catalog/packages.json`, `theme/shell/menus/gen-security-catalog.py`, `theme/shell/menus/raye-security-tool`, `theme/shell/menus/org.rift.cybersecurity.*.desktop`, `theme/shell/lib/src/securitytools.{h,cpp}`, `theme/shell/plasmoids/org.rift.start/contents/ui/start/SecurityView.qml` | Catalog metadata, wrapper launched by desktop entries, and live Start-menu state. |
| Security tool helper / audit / defaults packages | `packages/raye-security-tools/`, `packages/raye-security-audit/`, `packages/raye-security-defaults/`, `packages/raye-security/` | `raye-security-tools` is the inventory/repair/install helper; the others provide the metapackage, read-only audit CLI and reversible hardening drop-ins. |
| Boot, sign-in and lock screens | `theme/plymouth/`, `theme/grub/`, `theme/sddm/`, `theme/signin/`, `theme/lockscreen/` | Plymouth boot animation, GRUB theme, SDDM/sign-in/lock QML. |
| Desktop icon placement grid / Plasma patches | `desktop/patches/plasma-desktop/0007-desktop-icon-placement-outline-follows-the-grid.patch`, `desktop/patches/`, `desktop/build.sh`, `desktop/revisions` | Patch series and `+rift<N>` revision tracking. |
| Settings app | `settings/src/main.cpp`, `settings/src/qml/Main.qml`, `settings/src/qml/pages/`, `settings/src/backends/`, `settings/data/layout.json` | Qt 6/Kirigami app, QML pages (`personalization/`, `addons/`, …) and C++ backends (`appearance.cpp`, …). |
| Installer and first-run setup | `installer/etc/calamares/`, `installer/qml/`, `installer/app/`, `installer/usr/` | Calamares configuration, `org.rift.setup` QML, try/setup session helpers and first-run welcome. |
| Built-in apps | `apps/` | Terminal, Notepad, Task Manager, Calculator, Camera, Photos, etc. |
| Store | `store/` | Qt/QML Store app and Windows program helpers. |
| Update engine | `update/`, `update/src/`, `update/data/` | Raye Update daemon/CLI, systemd units and update state logic. |
| Account service | `account/` (`account/server/`, `account/client/`, `account/common/`) | Rust `rift-accountd` and QML/D-Bus client. |
| Files (Dolphin fork), Wine/gaming, archive, community | `files/`, `wine/`, `archive/`, `community/` | Files app source, Wine/Proton integration, archive library/CLI and optional Community app. |
| Rift base/system packages | `iso/packages/rift-base/` (`debian/`, `release/`, `tests/`) | Builds `rift-desktop`, `rift-system`, `rift-kernel`, `rift-gaming`, `rift-windows-apps`. |
| Kernel integration | `kernel/patches/`, `kernel/config/`, `kernel/meta/`, `kernel/docs/`, `kernel/README.md` | Rift kernel patches, config fragments, packaging metadata and docs. |
| ISO build, live package list, boot menu | `packaging/raye-iso/build.sh`, `packaging/raye-iso/config/live.list`, `packaging/raye-iso/config/casper.conf`, `packaging/raye-iso/boot/grub/grub.cfg`, `packaging/scripts/` | Adds/changes installed packages, live-boot configuration, GRUB labels and package assembly steps. |
| Overlay package build | `packaging/overlay/build.sh`, `packaging/overlay/raye-security-branding/`, `packages/raye-security*` | Builds and stages the Raye Shade overlay `.deb`s and preseed. |

## 5. Reading order for new contributors

1. [`../README.md`](../README.md) — what Raye Shade is and the repository layout.
2. [`3.0/ARCHITECTURE.md`](3.0/ARCHITECTURE.md) — layers, build pipeline, live boot/session flow, theme and security architecture.
3. [`3.0/COMPONENTS.md`](3.0/COMPONENTS.md) — component/package map and catalog details.
4. [`../packaging/README.md`](../packaging/README.md) — how the overlay and ISO are assembled.
5. [`3.0/BUILD.md`](3.0/BUILD.md) — build and test commands.
6. [`3.0/PUBLICATION.md`](3.0/PUBLICATION.md) — publication record, exclusions and reproducibility limits.

Quick checks that need no ISO rebuild:

```sh
python3 theme/shell/menus/gen-security-catalog.py --check
python3 -m pytest -q packages/raye-security-tools/tests
python3 -m pytest -q desktop/tests
```

See [`3.0/BUILD.md`](3.0/BUILD.md) for the full build and test reference.
