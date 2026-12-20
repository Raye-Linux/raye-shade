# Raye Shade 3.0 overlay packages

These are the four add-on packages installed into the official Raye Linux 3.0
image on top of the RiftOS desktop experience packages:

| Package | Source | Version used in the 2026-12-20 ISO |
|---|---|---|
| `raye-security` | [`../../packages/raye-security`](../../packages/raye-security) | 1.0 |
| `raye-security-audit` | [`../../packages/raye-security-audit`](../../packages/raye-security-audit) | 1.0 |
| `raye-security-defaults` | [`../../packages/raye-security-defaults`](../../packages/raye-security-defaults) | 1.0 |
| `raye-security-branding` | [`./raye-security-branding`](raye-security-branding) | 1.1 |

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

The script builds the three security add-ons with `image/build-packages.sh`
(running their tests) and builds `raye-security-branding` 1.1 with
`dpkg-buildpackage -b -us -uc`. The result is written to
`OUT/overlay/debs/*.deb`, `OUT/overlay/preseed/raye-security.preseed` and
`OUT/overlay/SHA256SUMS`, matching the directory layout the ISO `build.sh`
expects for `OVERLAY_DIR`.
