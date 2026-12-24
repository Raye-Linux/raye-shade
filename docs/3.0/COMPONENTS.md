# Raye Shade 3.0 Components

## Top-level source directories

| Directory | Role | State in 3.0 build |
|---|---|---|
| `theme/` | Visual identity, design tokens, look-and-feel, Plasma/KWin style & decoration, icons, cursors, sounds, wallpapers, Plymouth, GRUB, SDDM, sign-in/lock, shell/plasmoids, security catalog and launchers, theme tests | Rebuilt `1.0.19+rift1` (12 binary packages) |
| `settings/` | Qt 6/Kirigami Settings app and backends (appearance, wallpaper, update, recovery, account, system pages) | Rebuilt `2.0.1+rift1` |
| `installer/` | Calamares config/QML setup module, try/setup sessions, first-run app | Rebuilt `1.0.8+rift1` (3 binary packages) |
| `apps/` | Small desktop apps, portal, app identity | Rebuilt `1.0.3+rift1` (9 packages) |
| `store/` | Store app, Flatpak→APT migration helper, Windows program helper, KRunner plugin | Rebuilt `2.0.2+rift1` |
| `update/` | Raye Update engine, notify helper, systemd units, OTA/archive integration | Rebuilt `1.0.8+rift4` |
| `account/` | Rust account daemon + QML module | Rebuilt `1.0.2+rift1` with vendored crates (vendor excluded from git) |
| `files/` | Files (Dolphin fork) source and tests | Prebuilt `25.12.3+rift20` repacked with published branding patch |
| `wine/` | Wine source/patches/helpers, packaging | Prebuilt `11.22-1~rift4` repacked with published script + synth patch |
| `archive/` | Archive engine library/CLI source | Upstream source preserved; prebuilt `rift-archive` package used |
| `desktop/` | Ubuntu desktop source patch series/revisions | Patches/inventory source preserved; prebuilt patched Plasma `+rift10` packages reused |
| `community/` | Community app source | Optional; prebuilt available, not preinstalled |
| `iso/` | RiftOS monorepo ISO tooling and `iso/packages/rift-base` source | `rift-base` rebuilt `1.0.26+rift1` (5 packages) |
| `kernel/` | Kernel integration source/docs and public signing certs | Source/docs preserved; official Raye kernel used in image |
| `handbook/`, `website/`, `bot/` | Upstream docs/site/bot source | Preserved with monorepo |
| `branding/`, `config/`, `image/`, `packages/`, `tests/` | Earlier independent add-on packages and image hook (1.0) | Preserved; overlay build uses 1.0 security packages + 1.1 branding |
| `packaging/` | 3.0 packaging/ISO build layer | Published here |

## Packages in the verified 2026-12-20 ISO

| Package(s) | Version | Source / build path |
|---|---|---|
| `rift-desktop`, `rift-system`, `rift-kernel`, `rift-gaming`, `rift-windows-apps` | `1.0.26+rift1` | `iso/packages/rift-base` rebuilt |
| `rift-theme`, `rift-shell`, `rift-style`, `rift-icon-theme`, `rift-cursor-theme`, `rift-sound-theme`, `rift-polkit-agent`, `rift-hyprland`, `rift-plasma-standard`, `plymouth-theme-rift`, `grub-theme-rift`, `sddm-theme-rift` | `1.0.19+rift1` | `theme/` rebuilt |
| `rift-settings` | `2.0.1+rift1` | `settings/` rebuilt |
| `rift-update` | `1.0.8+rift4` | `update/` rebuilt |
| `rift-store`, `rift-windows-ui` | `2.0.2+rift1` | `store/` rebuilt |
| `rift-account`, `qml6-module-org-rift-account` | `1.0.2+rift1` | `account/` rebuilt |
| `rift-app-identity`, `rift-calendar`, `rift-clock`, `rift-controlpanel`, `rift-graphics`, `rift-regedit`, `rift-scan`, `rift-taskmanager`, `xdg-desktop-portal-rift` | `1.0.3+rift1` | `apps/` rebuilt |
| `calamares-settings-rift`, `qml6-module-org-rift-setup`, `rift-first-run` | `1.0.8+rift1` | `installer/` rebuilt |
| `rift-files` | `25.12.3+rift20` | Prebuilt repacked with published `files` preview string patch |
| `rift-wine` | `11.22-1~rift4` | Prebuilt repacked with published `wine` script + synth patch |
| `plasma-*`, `rift-kde-dolphin`, `rift-proton`, `rift-scx`, `rift-archive`, Wine extras/gecko/i386/mono | varied (`+rift10` etc.) | Reused prebuilt RiftOS packages (not rebuilt) |
| `raye-security`, `raye-security-audit`, `raye-security-defaults` | `1.0` | `packages/` built by `image/build-packages.sh` |
| `raye-security-branding` | `1.1` | `packaging/overlay/raye-security-branding` |
| `raye-release`, `raye-archive-keyring`, `raye-system`, `raye-kernel` | official (e.g. `1.0.47`) | Official Raye archive |
| Optional desktop pool | 24 packages incl. `rift-hyprland`, `rift-plasma-standard`, `rift-kde-dolphin` | Gathered into `/raye/desktops` |

Final image installed package count: **2089**. The overlap note: local repo
excluded `rift-release` and `rift-archive-keyring` so official base identity
and archive keyring remain authoritative.

## Cybersecurity catalog

The source tree now also has the Kali Linux tools (`packages/raye-security-tools/
kali-tools.json`, see that package's README). They are installed on request and
are not in the ISO; the list below is what the verified 3.0 ISO contains.

- **42 tools** in the catalog; **25 available with launchers**; **17
  catalog-only** (not packaged in Ubuntu `resolute`/Raye base):
  `theHarvester`, `Maltego`, `OWASP ZAP`, `Burp Suite Community`, `Zeek`,
  `Kismet`, `Volatility 3`, `Ghidra`, `Cutter`, `JADX`, `CAPA`, `FLOSS`,
  `Nuclei`, `BloodHound CE`, `Dradis`, `Faraday`, `CyberChef`.
- 26 installed catalog packages: `nmap`, `netdiscover`, `arp-scan`,
  `recon-ng`, `nikto`, `whatweb`, `wireshark`, `tshark`, `tcpdump`,
  `aircrack-ng`, `john`, `hashcat`, `autopsy`, `sleuthkit`, `foremost`,
  `radare2`, `yara`, `gvm`, `afl++`, `clang`, `libclang-rt-21-dev`,
  `python3-impacket`, `binwalk`, `steghide`, `netcat-openbsd`, `socat`.
- 25 launchers: `aflpp`, `aircrack-ng`, `arp-scan`, `autopsy`, `binwalk`,
  `foremost`, `greenbone`, `hashcat`, `impacket`, `john`, `libfuzzer`,
  `netcat`, `netdiscover`, `nikto`, `nmap`, `radare2`, `recon-ng`,
  `sleuthkit`, `socat`, `steghide`, `tcpdump`, `tshark`, `whatweb`,
  `wireshark`, `yara`.
- Helper symlinks created in the image: `/usr/bin/lib` →
  `/usr/lib/ruby/vendor_ruby` (WhatWeb); `/usr/local/bin/impacket-smbclient`
  and `/usr/local/bin/impacket-GetUserSPNs` → `/usr/share/impacket/script`.

## Key 3.0 UI/UX changes included

1. **Boot animation** — black → monochrome Windows 11 mark → one-shot 4-piece
   SDF morph into centered grayscale Raye Shade mark (64 `morph-*` frames),
   no lettering/halo/loop, handoff forces final mark; recovery-key digit 9
   grouping fix.
2. **Light/Dark theming** — stronger control/separator/surface tokens; Rift
   Qt style key fix (`"Raye Shade"` accepted alongside `"rift"`); explicit
   `ColorScheme` write via `rift-accent` after look-and-feel apply;
   `rift-color-sync` for GTK 3/4 + libadwaita; mode-aware Settings previews;
   fixed stale icon/cursor/Konsole profile names.
3. **Exact supplied wallpapers** — Dark `wallpaper-dark-mode.png` →
   `theme/wallpaper/Rift/contents/images/1671x941.png` (1671×941, SHA-256
   `49db41b76f3dbdb4a9ec17aded10b704e5775dd43a4c66a9a6aebdbd70ebb2b4`);
   Light `wallpaper-light-mode.png` →
   `theme/wallpaper/Rift-Lumen/contents/images/1672x941.png` (1672×941, SHA-256
   `86c83144293a57b1bdae1aed2e260330108dc734143eadca0f1d6c9f96febb49`).
   Plasma requires `contents/images/<width>x<height>.<ext>` names for bundled
   image wallpapers; descriptive filenames make the wallpaper render white.
4. **Installer visuals** — Calamares sidebar logo reduced 22→18 px with
   aspect-preserving fit; `install-rift-os` app icon mark reduced to 84 %
   inside tile (`theme/art/installer_icon.py`).
5. **Window resizing** — KDecoration `extTop = extSize` when unmaximized;
   top edge/corners, sides, bottom and corners all resize; 0 when maximized.

## Source-only security add-ons (not in the verified ISO)

These additions are in the source tree only; the verified 2026-12-20 ISO
and its 2089-package manifest are unchanged, and nothing here is built into
an official image. No official Raye Linux base file is modified.

| Area | Local addition | Local verification |
|---|---|---|
| Security tool helper | `packages/raye-security-tools` (1.0): stdlib-only CLI `inventory`, `repair`, `install`, `uninstall`, `verify`; 42-tool catalog; plans by default, `--apply` required for changes; `--root`/`--json`; base guard `ID=raye`, `VERSION_ID=3.*`, `VERSION_CODENAME=resolute`; explicit fixes for Impacket wrappers, Aircrack-ng helpers, Hashcat `pocl-opencl-icd` and libFuzzer runtime; 17 unpackaged tools stay `unsupported`; uninstall removes only generated marker wrappers, never base packages | `tests/test_security_tools.py` 17 passed (synthetic roots, host untouched) |
| Security catalog live state | `theme/shell/menus/security-catalog/packages.json` maps verified Ubuntu 26.04 packages; `gen-security-catalog.py --check`; C++ `SecurityTools` singleton (`theme/shell/lib/src/securitytools.{h,cpp}`) reads helper inventory and performs optional actions via pkexec; `SecurityView.qml`/`SecurityActionButton.qml` display live state with static fallback when helper is absent or in tests | catalog `--check` passed (42 tools, 25 enabled); focused pytest included catalog and helper tests |

## Known limitations and unresolved items

See [`PUBLICATION.md`](PUBLICATION.md) for the publication-time list. Summary:

- 17 catalog-only cybersecurity tools have no packages/launchers.
- GVM/Greenbone services are not initialized in live boot (feeds/CA runtime
  setup incomplete); launcher/package present, scanning workflow unverified.
- End-to-end live update install/rollback and actual disk installation were not
  exercised; UI/static verification passed.
- QEMU TCG environment is slow; real hardware/KVM not tested.
- First-run help buttons still target upstream RiftOS URLs.
- Supplied visual assets keep their exact cool-gray cast.
- Prebuilt packages were not rebuilt from source: `plasma-* +rift10`,
  `rift-kde-dolphin`, `rift-proton`, `rift-scx`, `rift-archive`, Wine
  extras/gecko/i386/mono; `rift-files` and `rift-wine` were repacked from
  prebuilt debs with source patches.
- Some pre-existing stale unit tests remain in imported RiftOS test suites
  (recorded in `PUBLICATION.md`).
- Non-visible upstream technical metadata (`Rift OS` in some packaging fields,
  SPDX/copyright comments, public certificate subjects) is retained.

Local source-only security add-on limitations:

- The 17 unpackaged cybersecurity tools remain `unsupported`; no packages or
  fake launchers are invented.
- `gvm-start` runtime initialization, an Aircrack-ng wireless adapter/driver and
  Hashcat's OpenCL runtime are real hardware/service prerequisites reported by
  the helper; they are not faked.
- CMake/C++ builds and live inventory/repair/install checks of the helper remain
  deferred to the Raye Linux developer VM.
