# Raye Shade documentation

## Repository status inventory

- [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md) — clear source map: active and
  legacy repository status, where the OS source lives, and which files to edit
  for common desktop, installer, security and ISO changes.
  [`Raye-Linux/raye-shade`](https://github.com/Raye-Linux/raye-shade) is the
  active Raye Shade development repository and source of truth.
  [`Vivihi01/security`](https://github.com/Vivihi01/security) is **ARCHIVED /
  LEGACY / DEPRECATED**, superseded by Raye Shade and preserved for history
  only.

## Current source tree (Raye Shade 3.0)

- [3.0/ARCHITECTURE.md](3.0/ARCHITECTURE.md) — layers, build pipeline, live boot
  and session flow, theme/shell architecture, branding/asset flow, failure
  modes and fixes.
- [3.0/COMPONENTS.md](3.0/COMPONENTS.md) — component map, package inventory,
  cybersecurity catalog, known limitations.
- [3.0/BUILD.md](3.0/BUILD.md) — how packages and the ISO are built, tests, and
  verification scope.
- [3.0/PUBLICATION.md](3.0/PUBLICATION.md) — publication inventory, exclusions,
  verification results and reproducibility limits.
- [../packaging/README.md](../packaging/README.md) — overlay packages, patched
  `Raye-Linux/iso` builder and workspace scripts.

## Earlier add-on design (preserved)

- [PLAN.md](PLAN.md) — security tool list, hardening choices, branding,
  update architecture and release gates for the independent add-on package
  design (1.0).
- [UPSTREAM.md](UPSTREAM.md) — upstream changes needed in the Raye Linux
  repositories for the add-on design.

The 3.0 ISO installed `raye-security-branding` 1.1 from
`packaging/overlay/raye-security-branding` together with the three 1.0 security
add-on packages from `packages/`. The earlier 1.0 add-on branding source in
`packages/raye-security-branding` is preserved unchanged.

## Security add-on work (source-only)

Source-only security add-on work (`raye-security-tools` and live Start-menu
security catalog state) is documented in [3.0/COMPONENTS.md](3.0/COMPONENTS.md),
[3.0/ARCHITECTURE.md](3.0/ARCHITECTURE.md) §7 and [3.0/BUILD.md](3.0/BUILD.md).
It is not part of the verified 2026-12-20 official ISO.
