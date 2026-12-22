# Raye Shade 3.0 overlay packages

These are the add-on packages built by this overlay. Four were installed in
the verified 2026-12-20 official Raye Linux 3.0 image; the local source tree
adds `raye-security-tools` as a fifth (not in that ISO):

| Package | Source | Version / status |
|---|---|---|
| `raye-security` | [`../../packages/raye-security`](../../packages/raye-security) | 1.0 (ISO) |
| `raye-security-audit` | [`../../packages/raye-security-audit`](../../packages/raye-security-audit) | 1.0 (ISO) |
| `raye-security-tools` | [`../../packages/raye-security-tools`](../../packages/raye-security-tools) | 1.0 local add-on, not in verified ISO |
| `raye-security-defaults` | [`../../packages/raye-security-defaults`](../../packages/raye-security-defaults) | 1.0 (ISO) |
| `raye-security-branding` | [`./raye-security-branding`](raye-security-branding) | 1.1 (ISO) |

`raye-security-branding` 1.1 is the 3.0 identity overlay: it installs only the
Raye Shade identity marker (`/usr/lib/raye-shade/raye-shade-release`) and the
exact supplied logo and wallpaper source files under
`/usr/share/raye-shade/branding/`. Boot, sign-in, desktop, icon and wallpaper
theming are owned by the Rift theme packages in `theme/`. The earlier
`packages/raye-security-branding` (1.0) source is preserved unchanged as part
of the earlier add-on work.

`preseed/raye-security.preseed` is the debconf preseed loaded before the live
image package transaction (same content as `config/preseed/`).

## Build

```sh
packaging/overlay/build.sh --out /path/to/out
```

The script builds the four security add-ons (`raye-security`,
`raye-security-audit`, `raye-security-tools`, `raye-security-defaults`) with
`image/build-packages.sh` (running their tests) and builds
`raye-security-branding` 1.1 with `dpkg-buildpackage -b -us -uc`. In the
verified 2026-12-20 build only the first two security packages plus defaults
existed (tests 5 + 60 + 23); the local tree adds the 17-test
`raye-security-tools` suite. The full local `.deb` build is deferred to the
Raye Linux developer VM. The result is written to
`OUT/overlay/debs/*.deb`, `OUT/overlay/preseed/raye-security.preseed` and
`OUT/overlay/SHA256SUMS`, matching the directory layout the ISO `build.sh`
expects for `OVERLAY_DIR`.
