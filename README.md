# Raye Shade

**Raye Shade** is the **Cybersecurity Edition of Raye Linux**, built as an
integration layer on the official **Raye Linux 3.0** base. This repository is
the complete Raye Shade 3.0 source publication: the adapted RiftOS desktop
experience source tree, the Raye Shade identity and cybersecurity overlay, the
patched Raye Linux ISO build configuration, packaging/build helpers, and the
earlier add-on package sources.

Raye Linux remains the only underlying operating system. The official base
keeps its own identity files (`os-release`, `lsb-release`, `issue`, `issue.net`,
`motd/10-help-text` and their symlinks), archive keyring and kernel, and base
updates continue to arrive through Raye Update. Raye Shade adds its own
identity, security tooling/defaults, desktop experience, theming and installer
integration on top.

## Repository status

| Repository | Status | Role |
|---|---|---|
| [`Raye-Linux/raye-shade`](https://github.com/Raye-Linux/raye-shade) | **Active** | Active Raye Shade development repository and source of truth. |
| [`Vivihi01/security`](https://github.com/Vivihi01/security) | **ARCHIVED / LEGACY / DEPRECATED** | Former cybersecurity-edition project, superseded by Raye Shade. Preserved for history only; do not use it for active development, as a source of truth for Raye Shade, or for new commits, features, or pull requests. |

See [`docs/PROJECT_INVENTORY.md`](docs/PROJECT_INVENTORY.md) for the project
repository status, the OS source map and where to edit key components.

## How it is built >

```
Raye Shade identity & security overlay
  raye-security-branding 1.1  identity marker + exact supplied logo/wallpaper
  raye-security 1.0           cybersecurity tool-set metapackage
  raye-security-audit 1.0     read-only local security report CLI
  raye-security-tools 1.1     catalog inventory, repair and optional install helper
  raye-security-defaults 1.0  reversible hardening drop-ins

RiftOS-derived desktop experience source (adapted and branded for Raye Shade)
  theme/, settings/, installer/, apps/, store/, update/, account/, archive/,
  desktop/, files/, wine/, community/, iso/packages/rift-base, ...

Official Raye Linux 3.0 base (unchanged identity)
  raye-release, raye-archive-keyring, raye-system, raye-kernel, Ubuntu base
```

Full details: >

- [`docs/3.0/ARCHITECTURE.md`](docs/3.0/ARCHITECTURE.md) — layers, live boot
  and session flow, theme/shell architecture, branding/asset flow, build
  pipeline, failure modes and fixes.
- [`docs/3.0/COMPONENTS.md`](docs/3.0/COMPONENTS.md) — component-by-component
  map, package inventory, cybersecurity catalog, known limitations.
- [`docs/3.0/BUILD.md`](docs/3.0/BUILD.md) — package builds, workspace
  preparation, ISO assembly, tests and verification scope.
- [`docs/3.0/PUBLICATION.md`](docs/3.0/PUBLICATION.md) — what is published,
  what is intentionally excluded, provenance, verification results and
  reproducibility limits.
- [`packaging/README.md`](packaging/README.md) — overlay packages, patched
  `Raye-Linux/iso` builder and workspace scripts.
- [`docs/README.md`](docs/README.md) — documentation index.

## Repository layout

| Path | Contents |
|---|---|
| `theme/` | Raye Shade visual identity and desktop theme: design tokens, colours, Plasma style/decoration/look-and-feel, icons, cursors, sounds, wallpapers (exact supplied Dark/Light), Plymouth boot animation, GRUB, SDDM/sign-in/lock screens, shell/plasmoids, security catalog and launchers |
| `settings/` | Raye Shade Settings (Qt 6/Kirigami): appearance, Light/Dark sync, update, recovery, accounts and system pages |
| `installer/` | Calamares 3.3 installer configuration, `org.rift.setup` QML module, try/setup session helpers, first-run/welcome app |
| `apps/` | Raye Shade small applications, portal and app identity packages |
| `store/` | Raye Shade Store frontend and Windows program helpers |
| `update/` | Raye Update engine, notification helper, systemd units and OTA/archive integration |
| `account/` | Account daemon (`rift-accountd`) and QML module (Rust + Qt); vendored crates excluded |
| `archive/`, `community/`, `desktop/`, `files/`, `wine/` | Archive engine, community app, desktop patch sets, Files (Dolphin fork) and Wine/Proton/gaming integration sources |
| `iso/` | RiftOS base package sources (`iso/packages/rift-base`), plus upstream ISO/package tooling; `iso/packages/rift-base` produces `rift-desktop`, `rift-system`, etc. |
| `kernel/` | Kernel integration sources, docs and public signing certificates (no private keys) |
| `handbook/`, `website/`, `bot/` | Upstream documentation, website and bot sources retained with the monorepo |
| `branding/`, `config/`, `image/`, `packages/`, `tests/` | Earlier Raye Shade independent add-on packages (1.0) and image hook, preserved and still testable |
| `packaging/` | 3.0 packaging/ISO layer: `overlay/` (`raye-security-branding` 1.1 + overlay build), `raye-iso/` (patched official Raye ISO builder), `scripts/` (workspace build helpers) |
| `docs/` | Technical documentation: 3.0 docs in `docs/3.0/`; earlier add-on design in `docs/PLAN.md` and `docs/UPSTREAM.md` |

## Verified Raye Shade 3.0 deliverable (2026-12-20)

| Item | Value |
|---|---|
| ISO | `raye-shade-3.0-20261220-amd64.iso` (not stored in git) |
| Size | `4,164,442,112` bytes |
| SHA-256 | `ca0c08bcdf6dfa727eb26c87e76c85b760a45123d0af3295d6b13f2e56a45c07` |
| Static verification | 2089 installed packages, `fail=0` |
| Runtime verification | UEFI full UX verification (GRUB, Plymouth morph animation, Dark/Light desktop, Settings previews, installer logo, window resizing, Start menu, update UI) and BIOS boot smoke test |
| Rebuilt packages at release | theme `1.0.19+rift1`, settings `2.0.1+rift1`, installer `1.0.8+rift1`; Rift base `1.0.26+rift1`; `rift-update 1.0.8+rift4`, store/apps/account/installer packages; overlay `raye-security* 1.0` + `raye-security-branding 1.1` |

The ISO itself is intentionally excluded from git. Build reproducibility scope
and what was not re-verified from this tree alone are documented in
[`docs/3.0/PUBLICATION.md`](docs/3.0/PUBLICATION.md) and
[`packaging/README.md`](packaging/README.md).

## Building and testing

The 3.0 ISO is assembled from three inputs: the patched Raye ISO builder in
`packaging/raye-iso`, the overlay deb packages built from `packaging/overlay`
(four in the verified 2026-12-20 official ISO; five in the local tree, which
adds `raye-security-tools`), and a local repository of RiftOS/Raye Shade packages built
or collected from the source tree and from prebuilt RiftOS packages. See
[`docs/3.0/BUILD.md`](docs/3.0/BUILD.md) and
[`packaging/README.md`](packaging/README.md) for the exact procedure, workspace
layout and environment variables.

Quick checks that work directly from this repository:

```sh
# Build the overlay packages (local tree: five; runs the four security test suites)
packaging/overlay/build.sh --out /tmp/raye-shade-overlay

# Earlier add-on package build (runs package tests)
image/build-packages.sh --out /tmp/raye-shade-addons all

# Focused Python tests (theme, installer, security)
python3 -m pytest -q -p no:cacheprovider theme/tests theme/tokens
python3 -m pytest -q -p no:cacheprovider installer/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-audit/tests packages/raye-security-defaults/tests
python3 -m pytest -q -p no:cacheprovider packages/raye-security-tools/tests theme/tests/shell/test_security_catalog.py
python3 theme/shell/menus/gen-security-catalog.py --check
```

Known pre-existing test failures unrelated to 3.0 source publication are listed
in [`docs/3.0/PUBLICATION.md`](docs/3.0/PUBLICATION.md).

## Source-only security add-on work (2026-12-20)

These additions are in the source tree on
`feat/complete-raye-shade-3.0-source`: they are **not part of the verified
2026-12-20 official ISO**. No official Raye Linux base source or identity file
is modified.

- **`raye-security-tools`** (`packages/raye-security-tools`, 1.1): Python 3
  standard-library CLI for the tool catalog, Kali Linux tools included (those
  Ubuntu does not package run in a podman container). Reports five truthful states
  (`installed`, `absent`, `unsupported`, `installed-but-failing`,
  `requires-hardware-driver-service`), prints plans by default and changes the
  system only with `--apply`; repairs Impacket wrappers, Aircrack-ng helpers,
  Hashcat's OpenCL ICD and libFuzzer runtime, and keeps the 4 unpackaged tools
  `unsupported`. Compatible with official Raye Linux 3.0 (`ID=raye`,
  `VERSION_ID=3.*`, `VERSION_CODENAME=resolute`); refuses mutation on other
  bases unless `--force` is given for testing.
- **Live Start-menu security state**: `SecurityTools` QML singleton
  (`theme/shell/lib/src/securitytools.{h,cpp}`) reads the helper's inventory
  and runs optional install/repair/uninstall actions; `SecurityView.qml` shows
  the real state and falls back to the static catalog when the helper is absent.
  `theme/shell/menus/security-catalog/packages.json` maps verified Ubuntu 26.04
  packages and compiles into `securitycatalog.js` via `gen-security-catalog.py`.

See [`docs/3.0/COMPONENTS.md`](docs/3.0/COMPONENTS.md),
[`docs/3.0/ARCHITECTURE.md`](docs/3.0/ARCHITECTURE.md) §7 and
[`docs/3.0/BUILD.md`](docs/3.0/BUILD.md) for local checks and the verification
deferred to the Raye Linux developer VM.

## Earlier add-on packages (1.0, preserved)

This repository began as the independent Raye Shade add-on package set and the
`dev` branch history, documentation and sources are preserved. These packages
are still built by `image/build-packages.sh` and tested by their own suites.
In the 3.0 ISO, `raye-security-branding` 1.1 from
`packaging/overlay/raye-security-branding` is the identity overlay actually
installed; the 1.0 add-on branding source in `packages/raye-security-branding`
remains unchanged for the earlier add-on design.

| Package | What it does |
|---|---|
| `raye-security` | Metapackage depending on the exact default security tool set from `docs/PLAN.md` §2, `raye-security-audit` and an unversioned `raye-release`. Changes no system settings and does not depend on `raye-security-defaults`. |
| `raye-security-audit` | Python 3 standard-library, read-only local security report (text/JSON, atomic mode-0600 `--output`, secret redaction, optional on-demand rkhunter/chkrootkit/lynis/clamscan/debsums/aide runners). No daemon, no auto-fix, no telemetry. |
| `raye-security-defaults` | Reversible owned drop-ins: low-impact sysctl hardening, opportunistic DoT with an empty `FallbackDNS=`, conservative local auditd watch rules using `raye-shade-*` keys, and Ubuntu's automatic rkhunter/chkrootkit/AIDE schedules disabled via owner-filtered cron diversions and `/dev/null` timer masks. Firewall, Wi-Fi privacy, Secure Boot, LUKS/TPM, Snapper, Raye base files and Raye Update are never changed. |
| `raye-security-branding` | Earlier add-on branding package: add-on identity metadata at `/usr/lib/raye-shade/raye-shade-release`, Plymouth boot screen (supplied no-background logo, **Raye Shade**, **Cybersecurity Edition of Raye Linux** directly underneath, tagline **The cybersecurity edition of Raye Linux**), GRUB theme selected by `/etc/default/grub.d/70-raye-shade-theme.cfg` (no `GRUB_DISTRIBUTOR` override), SDDM sign-in theme selected by `/etc/sddm.conf.d/zz-raye-shade-branding.conf`, icons and wallpapers, adapted to `raye-theme 1.0.30` with unique `raye-shade-*` paths. It never ships, modifies or diverts any `raye-release` file and is removable. |

How the add-on design is built and updated:

- `packages/` — the four Debian packages, self-contained with tests.
- `branding/` — the supplied master logo (`branding/rayelinixde.png`) and
  `branding/generate.py`, which generates every Raye Shade image asset with
  the Raye Shade cyan/blue palette and Inter (SIL OFL) text; generated assets
  live in `packages/raye-security-branding/assets/`.
- `config/` — the image-time overlay inputs: package list
  (`config/packages/raye-security.list`) and debconf preseed
  (`config/preseed/raye-security.preseed`).
- `image/` — `image/build-packages.sh` builds only selected add-on
  packages, runs their tests, reuses cached `.deb` results for unchanged
  sources and emits only their `.deb`s and checksums. `image/README.md` and
  `image/overlay-hook.md` describe the image hook for **new installation
  images only**.
- `docs/UPSTREAM.md` — exact upstream changes needed in `Raye-Linux/iso`,
  `Raye-Linux/update`, `Raye-Linux/theme` and `Raye-Linux/packages`, and
  which decisions belong to the Raye maintainers.
- `docs/PLAN.md` — the tool list, hardening choices, branding, update
  architecture and release gates.

### Normal updates, no ISO reinstall (add-on design)

- **Raye Linux base updates** (3.0.1, 3.0.2 and later stable releases plus
  Ubuntu security updates) come from the official Raye archive and Ubuntu
  sources through Raye Update. Raye Shade add-ons do not block them.
- **Raye Shade package updates** are published as normal packages in the
  official Raye archive (`Origin: Raye`, same suites/channels and signing
  key), subject to maintainer approval. Current Raye Update (`3.0.0~alpha4`)
  treats packages from that archive as system updates (never Store apps),
  so only the affected Raye Shade package is offered and installed at
  restart, with no base rebuild and no ISO reinstall.
- `Raye-Linux/update` needs **no mandatory code change** for this design.
  The one required upstream publishing extension is an incremental merge
  mode in `Raye-Linux/iso/tools/publish-repo` (or a maintainer-run
  equivalent), plus a generic overlay hook in `Raye-Linux/iso` for new
  installation images.

## Requirements and attribution

- Official Raye Linux 3.0 base (Ubuntu 26.04 `resolute` archive packages
  only); no Snap, PPA, vendor apt source or install script; no
  code/config/branding copied from other distributions. Boot themes adapted
  from Raye's own GPL-3.0-or-later `raye-theme 1.0.30` keep the `raye:*`
  protocol and carry attribution in `debian/copyright`.
- 3.0 desktop sources derive from the RiftOS monorepo (`RiftOs-linux/rift-os`,
  commit `b1292fd`), adapted and branded for Raye Shade. Upstream copyrights
  and licenses are retained in each component (e.g. GPL-2.0-or-later for
  `files/`, GPL-3.0-or-later for `Raye-Linux/iso` in `packaging/raye-iso`,
  component licenses under `theme/`, `wine/`, `iso/`, etc.).
- No secrets, tokens, private keys or test secrets belong in the repository.
  The `.pem`/`.der` files under `kernel/keys/` are public signing
  certificates, not private keys.

## Contributing

Work happens on the `dev` branch. Open pull requests against
`Raye-Linux/raye-shade` `dev`, one topic per pull request, with tests where it
makes sense. See the Raye handbook:
https://github.com/Raye-Linux/handbook

## License

GPL-3.0-or-later, like the rest of Raye Linux (see `LICENSE`). Components
retain their own upstream licenses where noted in their directories.
