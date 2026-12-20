#!/usr/bin/env python3
"""Draw the live installer app icon (Install Raye Shade).

The live session puts an "Install Raye Shade" shortcut on the desktop and
in Start; its icon is the Raye Shade mark on the dark rounded tile.  The
mark was nearly touching the tile edge; it is kept at 84 % of its old
size, centred, so the tile has a quiet margin while the mark stays clear
at 16 px.  Proportions are never stretched.

    python3 art/installer_icon.py

Writes icons/Rift/apps/<size>/{install-rift-os,rift-installer,
org.rift.installer,system-installer,calamares,
system-software-install}.svg at 16, 22, 24, 32, 48 and 64 (the scalable
slot); the dark theme links to the same files.
"""
import base64
import io
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.dirname(HERE)
OUT = os.path.join(THEME, "icons", "Rift", "apps")
LOGO = os.path.join(THEME, "assets", "logo", "rift-logo.png")
SIZES = (16, 22, 24, 32, 48, 64)
ALIASES = ("install-rift-os", "rift-installer", "org.rift.installer",
           "system-installer", "calamares", "system-software-install")
SCALE = 0.84           # of the old mark's 75 % of the canvas -> 63 %
TILE = "#303030"
RIM = (0x5F, 0x5F, 0x5F, 210)


def render(n: int) -> Image.Image:
    ss = 8
    N = n * ss
    m = max(1, round(n * 0.0625)) * ss
    size = N - 2 * m
    radius = size * 0.24
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((m, m, m + size - 1, m + size - 1), radius=radius,
                        fill=TILE, outline=RIM, width=max(1, ss))
    # the mark, cropped to its ink and fitted without stretching
    logo = Image.open(LOGO).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    # old mark was 48 px wide on 64 (75 %); new is 84 % of that
    target = N * 0.75 * SCALE
    k = target / max(logo.size)
    w, h = max(1, round(logo.width * k)), max(1, round(logo.height * k))
    logo = logo.resize((w, h), Image.LANCZOS)
    img.alpha_composite(logo, ((N - w) // 2, (N - h) // 2))
    return img.resize((n, n), Image.LANCZOS)


def svg(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    n = im.width
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
            '<image width="%d" height="%d" href="data:image/png;base64,%s"/></svg>'
            % (n, n, n, n, n, n, data))


def main():
    for n in SIZES:
        slot = "scalable" if n == 64 else str(n)
        text = svg(render(n))
        for name in ALIASES:
            path = os.path.join(OUT, slot, name + ".svg")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            # the dark theme links to the same files, unless a drawing of
            # its own sits there
            dark = os.path.join(os.path.dirname(OUT), "Rift-Dark", "apps", slot, name + ".svg")
            if os.path.lexists(dark) and not os.path.islink(dark):
                with open(dark, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
        print("wrote", n, "installer icon and aliases")


if __name__ == "__main__":
    main()
