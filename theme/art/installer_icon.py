#!/usr/bin/env python3
"""Draw the live installer app icon (Install Raye Shade).

The live session puts an "Install Raye Shade" shortcut on the desktop and
in Start; its icon is the Raye Shade four-piece mark on the dark rounded tile.
The mark keeps a quiet margin so it stays clear at 16 px, and it is drawn as
vector paths, so it needs no bitmap and scales without stretching.

    python3 art/installer_icon.py

Writes icons/Rift/apps/<size>/{install-rift-os,rift-installer,
org.rift.installer,system-installer,calamares,
system-software-install}.svg at 16, 22, 24, 32, 48 and 64 (the scalable
slot); the dark theme links to the same files.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "icons"))
import brand  # noqa: E402

THEME = os.path.dirname(HERE)
OUT = os.path.join(THEME, "icons")
SIZES = (16, 22, 24, 32, 48, 64)
ALIASES = ("install-rift-os", "rift-installer", "org.rift.installer",
           "system-installer", "calamares", "system-software-install")
SCALE = 0.84           # of the old mark's 75 % of the canvas -> 63 %
TILE = "#303030"
RIM = "#5f5f5f"


def svg(n: int) -> str:
    m = max(1, round(n * 0.0625))
    size = n - 2 * m
    radius = size * 0.24
    # The traced mark spans 61.1 units of the 64 unit box and is centred
    # at 31.95; fit it to 63 % of the canvas, centred, without stretching.
    k = n * 0.75 * SCALE / 61.1
    tx = n / 2 - 31.95 * k
    ty = n / 2 - 31.95 * k
    defs = []
    parts = []
    for i, ((d, _axis), colours) in enumerate(zip(brand.PIECES, brand.DARK)):
        gid = f"g{i}"
        defs.append(
            f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{colours[0]}"/>'
            f'<stop offset=".5" stop-color="{colours[1]}"/>'
            f'<stop offset="1" stop-color="{colours[2]}"/></linearGradient>')
        parts.append(f'<path d="{d}" fill="url(#{gid})"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{n}" height="{n}" '
        f'viewBox="0 0 {n} {n}">'
        f'<defs>{"".join(defs)}</defs>'
        f'<rect x="{m}" y="{m}" width="{size}" height="{size}" rx="{radius:.2f}" '
        f'fill="{TILE}" stroke="{RIM}" stroke-opacity=".82" stroke-width="1"/>'
        f'<g transform="translate({tx:.3f} {ty:.3f}) scale({k:.4f})">'
        + "".join(parts) + "</g></svg>\n")


def write(icons_root: str = OUT) -> None:
    light = os.path.join(icons_root, "Rift", "apps")
    dark = os.path.join(icons_root, "Rift-Dark", "apps")
    for n in SIZES:
        slot = "scalable" if n == 64 else str(n)
        text = svg(n)
        for name in ALIASES:
            path = os.path.join(light, slot, name + ".svg")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            dpath = os.path.join(dark, slot, name + ".svg")
            os.makedirs(os.path.dirname(dpath), exist_ok=True)
            if os.path.lexists(dpath):
                os.remove(dpath)
            os.symlink(f"../../../Rift/apps/{slot}/{name}.svg", dpath)
        print("wrote", n, "installer icon and aliases")


if __name__ == "__main__":
    write()
