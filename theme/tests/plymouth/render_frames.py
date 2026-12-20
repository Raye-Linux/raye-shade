#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draws the boot screen of plyscript.py to pictures, to look at them.

    python3 tests/plymouth/render_frames.py out-dir

Writes one picture per sample refresh (60 per second) and a contact sheet:
black, the Windows 11 mark, the morph into the Raye Shade mark, and the
settled Raye Shade mark."""
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from plyscript import Plymouth  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "plymouth" / "rift"
W, H = 1280, 720


def script_text():
    import tempfile
    root = Path(tempfile.mkdtemp())
    (root / "usr/share/plymouth/themes").mkdir(parents=True)
    (root / "usr/share/plymouth/themes/rift").symlink_to(THEME)
    return subprocess.run(["sh", str(REPO / "initramfs/rift-plymouth"), "render", "en", ""],
                          env={"PATH": "/usr/bin:/bin", "RIFT_PLYMOUTH_ROOT": str(root)},
                          capture_output=True, text=True, check=True).stdout


def compose(p, size):
    img = Image.new("RGB", size, (0, 0, 0))
    sx, sy, sw, sh = p.screens[0]
    for s in sorted(p.live_sprites(), key=lambda s: s.z):
        if s.img is None or s.opacity <= 0:
            continue
        pil = s.img.pil.convert("RGBA")
        if s.opacity < 1:
            a = pil.getchannel("A").point(lambda v: int(v * s.opacity))
            pil.putalpha(a)
        img.paste(pil.convert("RGB"), (int(s.x) - sx, int(s.y) - sy), pil)
    return img


def main(out, times=(0, 12, 24, 36, 54, 66, 78, 90, 102, 114, 132, 150)):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = Plymouth(script_text(), THEME, [(W, H)], mode="boot")
    t = 0
    tiles = []
    for want in times:
        p.frames(want - t)
        t = want
        mine = compose(p, (W, H))
        mine.save(out / f"boot-{want:03d}.png")
        tiles.append(mine.resize((W // 3, H // 3), Image.LANCZOS))
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W // 3, rows * H // 3), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * W // 3, (i // cols) * H // 3))
    sheet.save(out / "sheet.png")


if __name__ == "__main__":
    main(sys.argv[1])
