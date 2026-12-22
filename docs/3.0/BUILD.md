# Building and Testing Raye Shade 3.0

The authoritative packaging/ISO build reference is
[`packaging/README.md`](../../packaging/README.md). This page summarizes the
flow, prerequisites and verification scope.

## 1. Prerequisites

- Official Raye Linux 3.0 (`resolute`) archive access for `raye-release`,
  `raye-archive-keyring`, `raye-system`, `raye-kernel` and Ubuntu packages.
- A prepared workspace (`$WS`, default `/root/raye-shade-build2`) containing:
  - `$WS/iso` — copy of `packaging/raye-iso` (created by
    `packaging/scripts/prepare-workspace.sh`);
  - `$WS/rift-old-debs/{debs,debs-compiled,debs-proton}` — prebuilt RiftOS/Raye
    packages used for packages not rebuilt from source (not included in git);
  - `$WS/kernel-debs` — offline Raye kernel debs (`KERNEL_DEBS`);
  - `$WS/overlay` — built by `packaging/overlay/build.sh`;
  - `$WS/local-debs`, `$WS/local-repo` — built/assembled by the scripts.
- Build dependencies: Debian packaging tools (`dpkg-dev`, `debhelper`,
  `devscripts`), `python3` + `pytest`, `dpkg-scanpackages` (`dpkg-dev`), plus
  component build dependencies declared in each `*/debian/control` (Qt 6/KF6/
  Plasma dev packages for theme/settings/store/installer/apps, Rust/cargo for
  account, etc.). The ISO builder requires `mmdebstrap`, `aptly` (or
  `LOCAL_REPO=1`), `squashfs-tools`, `xorriso`, `mtools`, `dosfstools`,
  `ubuntu-keyring`, `qemu-utils` etc. as documented in
  `packaging/raye-iso/README.md`.

## 2. Overlay packages

```sh
packaging/overlay/build.sh --out /tmp/overlay-out
# Output: /tmp/overlay-out/overlay/{debs,preseed,SHA256SUMS}
```

This builds `raye-security`, `raye-security-audit`, `raye-security-defaults`
via `image/build-packages.sh` (running their pytest suites) and builds
`raye-security-branding` 1.1 from `packaging/overlay/raye-security-branding`
with `dpkg-buildpackage -b -us -uc`.

Verified on 2026-12-20 from the published tree: build succeeded; tests passed
`raye-security` 5, `raye-security-audit` 60, `raye-security-defaults` 23; the
built branding deb payload matched the final overlay deb (plus
`changelog.gz` from debhelper).

## 3. Component packages from source

```sh
WS=/root/raye-shade-build2 packaging/scripts/build-packages.sh \
    update installer store apps settings theme
SKIP_BUILD_DEPS=1 WS=/root/raye-shade-build2 packaging/scripts/build-packages.sh rift-base
WS=/root/raye-shade-build2 packaging/scripts/build-packages.sh account
WS=/root/raye-shade-build2 python3 packaging/scripts/repack-prebuilt-files-wine.py
WS=/root/raye-shade-build2 python3 packaging/scripts/assemble-local-repo.py
```

Notes:

- `build-packages.sh` supports `theme settings installer store apps update
  account files wine rift-base`. It copies each source directory to
  `$WS/build/<name>`, runs `dpkg-buildpackage -b -us -uc` with
  `DEB_BUILD_OPTIONS="nocheck parallel=8"` by default, and moves produced
  `.deb` files to `$WS/local-debs/<name>/`.
- `account` requires `cargo vendor --locked --versioned-dirs vendor`; the
  script does this in the build copy when `vendor/` is absent.
- `rift-base` is built from `iso/packages/rift-base`; the verified workspace
  used `-d` (`SKIP_BUILD_DEPS=1`) and `nocheck`.
- In the verified workspace, `settings` and `theme/style` also had incremental
  C++ rebuilds before repacking (`cmake --build ...`; settings target
  `rift-settings`; theme style target `rift6.so`) to pick up late QML/style
  fixes. A clean build from the published source compiles the same final
  source.
- `files` and `wine` were not rebuilt from source for the 3.0 ISO; the script
  above repacks the exact prebuilt debs with the published branding patches,
  reading `wine/release/windows/rift-windows-package` from this repository by
  default (`SRC` overrides the source root).
  The full source trees are included for future rebuilds.
- `assemble-local-repo.py` merges `local-debs` (priority 1) and
  `rift-old-debs`, skipping `rift-release`/`rift-archive-keyring`/debug debs,
  writes `$WS/local-repo/Packages` and mirrors it to `$WS/work/debs`.

## 4. ISO workspace and build

```sh
WS=/root/raye-shade-build2 packaging/scripts/prepare-workspace.sh
cp -a /tmp/overlay-out/overlay/. "$WS/overlay/"   # or build into $WS/overlay
WS=/root/raye-shade-build2 packaging/scripts/bootstrap-apt.sh
WS=/root/raye-shade-build2 packaging/scripts/install-system.sh
# refresh packages in an existing chroot:
WS=/root/raye-shade-build2 packaging/scripts/update-chroot.sh
WS=/root/raye-shade-build2 packaging/scripts/finish-iso.sh
```

Required environment variables (defaults in parentheses): `WS`
(`/root/raye-shade-build2`), `WORK` (`$WS/work`), `OUT` (`$WS/out`),
`OVERLAY_DIR` (`$WS/overlay`), `LOCAL_DEBS` (`$WS/local-repo`), `KERNEL_DEBS`
(`$WS/kernel-debs`), `SQUASHFS_PROCS` (8), `SQUASHFS_COMP`
(`-comp zstd -Xcompression-level 9 -b 1M`). `REINSTALL_PKGS` can be exported
during `install-system.sh` to force `apt-get --reinstall` of same-version
rebuilt packages. `finish-iso.sh` removes `$WS/work/desktops` by default so the
optional desktop pool is rebuilt with current packages (set
`KEEP_DESKTOP_POOL=1` to keep it).

The 3.0 ISO was finalized with `finish-iso.sh` on 2026-12-20 (squashfs zstd
level 9, 1M block, 8 procs), producing `raye-3.0-20261220-amd64.iso` in
`$WS/out` (copied to `raye-shade-3.0-20261220-amd64.iso`).

## 5. Tests

### Publication-time checks run from the prepared tree (2026-12-20)

| Check | Result |
|---|---|
| `packaging/overlay/build.sh --out ...` | PASS: 4 overlay debs + preseed built; security package tests 5 + 60 + 23 passed; branding 1.1 deb payload matches final overlay deb plus `changelog.gz` |
| `image/build-packages.sh --out ... all` | PASS: all four legacy add-on debs built; `raye-security-branding` 1.0 suite 242 passed (the other three suites ran again via their package builds: 5 + 60 + 23) |
| `packaging/scripts/repack-prebuilt-files-wine.py` | PASS against the workspace's prebuilt debs; extracted payloads and `DEBIAN/` metadata identical to the verified workspace `rift-files` and `rift-wine` debs |
| `tests/test_overlay.py` | 9 passed after adapting old-brand checks to legacy add-on paths while keeping secret scanning repo-wide |
| `theme/tests` | 1421 passed, 8 failed, 60 subtests passed (230.17 s) |
| `theme/tokens` | 300 passed, 5 failed (2.22 s) |
| `installer/tests` | 650 passed, 10 failed, 7 skipped (9.30 s) |
| Python syntax (AST parse) | 733 Python files parsed, 0 errors |
| Shell syntax (`bash -n` / `sh -n`) | 495 shell scripts checked, 0 errors (7 files > 2 MB skipped) |
| Static content audit | no private keys/tokens, no Windows personal paths, no files >= 5 MB (largest 4,049,488 bytes), 5,260 relative symlinks all valid and repo-contained |

Pre-existing failures in the imported RiftOS-derived tests (present in the
rebuilt 3.0 source tree, not caused by publication; the tests still assert
pre-rebranding Rift strings/headers or existing style deltas):

- `theme/tests` (8): `shell/test_security_catalog.py` expects
  `os_target == "Rift OS 2.0"` while the catalog says `"Raye Shade"`;
  `terminal/test_terminal.py` fails two fetch contrast checks (night logo
  contrast 2.63 < 3.0; day keys contrast 3.63 < 4.5) and the ASCII fetch logo
  mismatch; `test_po_languages.py` reports `Raye Shade Settings` / `Raye Shade
  Store` left in English in es/de/pt_BR/it `shell_start.po`.
- `theme/tokens` (5): stale violet-accent expectations in `test_accent.py`.
- `installer/tests` (10): stale Rift OS branding/header expectations:
  `test_disk.py` GRUB distributor, five `test_encryption.py` crypttab-header
  byte checks (now Raye Shade), `test_i18n.py` French `Rift ... installé`
  agreement evidence, two `test_try.py` try-notice strings, and
  `test_version.py` productName (`Raye Shade` vs `Rift OS`).

### Historical verification of the 2026-12-20 ISO (from the build workspace)

| Suite | Result |
|---|---|
| Security overlay packages (`raye-security*`, branding 1.0) | 5 + 60 + 23 passed; branding 1.0 242 passed |
| `theme/tests/apps/test_color_sync.py` | 11 passed |
| `theme/tokens/test_accent.py` | 61 passed, 5 pre-existing stale violet-accent failures |
| Theme focused suites (`tests/apps`, `tests/colors`, `tests/lookandfeel`, `tests/wallpaper`, `tokens/test_tokens.py`, `tokens/test_palette.py`, `tests/test_logo.py`) | 638 passed |
| Plymouth focused suite | 495 passed |
| Installer branding/logo tests | 24 passed |
| Installer suite | 55 passed, 2 pre-existing stale try-notice phrase failures, 1 skipped |
| Static ISO verification | `fail=0`, 2089 packages |

These focused ISO-verification suites were not all re-run during publication;
the publication-time table above records what was actually re-run from the
prepared tree.

### Security add-on verification (source tree, 2026-12-20)

Run locally with Python 3.14 and Qt 6.10.2 offscreen tools (`/usr/lib/qt6/bin`);
no full/heavy package or ISO builds were performed after this source revert.

| Check | Result |
|---|---|
| Focused pytest (`tests/test_overlay.py theme/tests/shell/test_security_catalog.py packages/raye-security-tools/tests desktop/tests/test_patches.py desktop/tests/test_revision.py`) | **105 passed, 4 skipped** in 20.53 s (security wiring/catalog/tools plus restored desktop baseline) |
| `python3 theme/shell/menus/gen-security-catalog.py --check` | Passed: `security catalog is current: 42 tools, 25 enabled`. |

**Deferred to the Raye Linux developer VM / real hardware (not run locally):**
CMake builds of `tst_securitytools` and `tst_start`; building/installing/
uninstalling the overlay `.deb` packages (including `raye-security-tools`,
rollback and base-update compatibility on supported Raye Linux 3.0); live
inventory/repair/install checks; and any ISO build (only when explicitly
requested). Static pytest checks above are not a substitute for those builds
or runtime checks.

### Checks usable directly on a checkout

```sh
python3 -m pytest -q -p no:cacheprovider packages/raye-security/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-audit/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-tools/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-defaults/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-branding/tests
python3 -m pytest -q -p no:cacheprovider tests/test_overlay.py theme/tests/shell/test_security_catalog.py
python3 theme/shell/menus/gen-security-catalog.py --check
image/build-packages.sh --out /tmp/raye-addons all
packaging/overlay/build.sh --out /tmp/raye-overlay
```

Full Qt/QML/KF6/Plasma component builds and the ISO build require the full
build dependencies and prebuilt package pool described above; they were not
rebuilt from scratch during source publication (see
[`PUBLICATION.md`](PUBLICATION.md)).
