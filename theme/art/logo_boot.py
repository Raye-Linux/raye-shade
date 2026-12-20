#!/usr/bin/env python3
"""Makes the Raye Shade boot animation: Windows 11 mark -> Raye Shade mark.

    python3 art/logo_boot.py

Reads art/logo/rift-logo-source.png (the Raye Shade cut triangle) and
art/logo/geometry.json (where its four pieces sit in the 1080-pixel boot
canvas).  Writes into plymouth/rift:

  morph-<piece>-<frame>.png   four pieces, each morphing from one pane of
                              the monochrome Windows 11 mark into one piece
                              of the Raye Shade mark.  Frame 0 of the four
                              pieces is the Windows 11 mark; the last frame
                              is the centred Raye Shade mark.

and the geometry between "# BEGIN ANIMATION" and "# END ANIMATION" in
rift.script.in and rift.script.  No lettering, no halo, no loop: the
animation is played once by the script and then the final mark stays.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.dirname(HERE)
OUT = os.path.join(THEME, "plymouth", "rift")
SRC = os.path.join(HERE, "logo", "rift-logo-source.png")
GEO = os.path.join(HERE, "logo", "geometry.json")

FRAMES = 16
SS = 2                       # supersampling for the signed-distance morph
PAD = 18                     # video px around each piece's local canvas
SQUARE_GRAY = 242.0          # flat light gray of the Windows 11 panes
WIN_SIZE = 560.0             # overall Windows 11 mark, video px
WIN_GAP = 52.0               # gap between its four panes
SQ_RADIUS = 10.0             # slight rounding of each pane
MORPH_DELAY = [0.0, 0.07, 0.035, 0.10]   # seconds, per piece


def load_pieces():
    """(P, crops): piece boxes in video px and RGBA crops from the source."""
    geo = json.load(open(GEO, encoding="utf-8"))
    k = geo["k"]
    P = [(float(x), float(y), int(w), int(h)) for x, y, w, h in geo["pieces"]]
    src = np.asarray(Image.open(SRC).convert("RGBA"))
    lab, n = ndi.label(src[..., 3] > 128)
    assert n == 4, "the Raye Shade logo should have four pieces, got %d" % n
    crops = []
    for i in range(4):
        m = lab == i + 1
        alpha = np.where(ndi.binary_dilation(m, iterations=2), src[..., 3], 0)
        ys, xs = np.where(alpha > 0)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        crop = src[box[1]:box[3], box[0]:box[2]].copy()
        crop[..., 3] = alpha[box[1]:box[3], box[0]:box[2]]
        crops.append(crop)
    return k, P, crops


def grey_of(rgba):
    arr = rgba.astype(np.float32)
    return np.clip((0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]) * 1.04, 0, 255)


def target_ink_bbox(P, crops):
    """Ink bbox of the final Raye Shade mark in video px, from the source."""
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    for (px, py, pw, ph), crop in zip(P, crops):
        aimg = Image.fromarray(crop[..., 3], "L").resize((pw * SS, ph * SS), Image.LANCZOS)
        bb = aimg.point(lambda v: 255 if v > 8 else 0).getbbox()
        x0 = min(x0, px + bb[0] / SS)
        y0 = min(y0, py + bb[1] / SS)
        x1 = max(x1, px + bb[2] / SS)
        y1 = max(y1, py + bb[3] / SS)
    return x0, y0, x1, y1


def build_layout(P, crops):
    x0, y0, x1, y1 = target_ink_bbox(P, crops)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    block_h = y1 - y0
    # Windows 11 mark, centred on the same point as the Raye Shade mark
    side = (WIN_SIZE - WIN_GAP) / 2
    left = cx - WIN_SIZE / 2
    top = cy - WIN_SIZE / 2
    squares = [
        (left, top),
        (left + side + WIN_GAP, top),
        (left, top + side + WIN_GAP),
        (left + side + WIN_GAP, top + side + WIN_GAP),
    ]
    # TL, TR, BL, BR -> top, right, left, bottom of the Raye Shade mark
    M = []
    for i in range(4):
        sx, sy = squares[i]
        px, py, pw, ph = P[i]
        ox = math.floor(min(sx, px) - PAD)
        oy = math.floor(min(sy, py) - PAD)
        mw = math.ceil(max(sx + side, px + pw) + PAD) - ox
        mh = math.ceil(max(sy + side, py + ph) + PAD) - oy
        M.append((ox, oy, mw, mh))
    return cx, cy, block_h, side, squares, M


def piece_layers(i, P, crops, M, side, squares):
    ox, oy, mw, mh = M[i]
    px, py, pw, ph = P[i]
    crop = crops[i]
    W, H = mw * SS, mh * SS
    tw, th = pw * SS, ph * SS
    g_small = np.asarray(
        Image.fromarray(grey_of(crop).astype(np.uint8), "L").resize((tw, th), Image.LANCZOS),
        np.float32)
    a_small = np.asarray(
        Image.fromarray(crop[..., 3], "L").resize((tw, th), Image.LANCZOS),
        np.float32) / 255.0
    gx = int(round((px - ox) * SS))
    gy = int(round((py - oy) * SS))
    gcan = np.zeros((H, W), np.float32)
    acan = np.zeros((H, W), np.float32)
    gcan[gy:gy + th, gx:gx + tw] = g_small
    acan[gy:gy + th, gx:gx + tw] = a_small

    # Smooth cubic surface fitted to the piece's shading: gives one continuous
    # colour field over the whole local canvas, so the morph has no seams and
    # the transparent margin carries the colour into bilinear filtering.
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xx + 0.5) / W * 2 - 1
    Y = (yy + 0.5) / H * 2 - 1
    terms = [np.ones_like(X), X, Y, X * X, X * Y, Y * Y,
             X ** 3, X * X * Y, X * Y * Y, Y ** 3]
    A = np.stack(terms, axis=-1)
    sel = acan > 0.6
    sol, *_ = np.linalg.lstsq(A[sel][::7], gcan[sel][::7], rcond=None)
    poly = np.clip(A @ sol.astype(np.float32), 0, 255)

    inside = acan >= 0.5
    dist_out = ndi.distance_transform_edt(~inside)
    dist_in = ndi.distance_transform_edt(inside)
    sdf_piece = dist_out - dist_in

    # rounded square SDF, pane i
    sx, sy = squares[i]
    cx = ((sx + side / 2) - ox) * SS
    cy = ((sy + side / 2) - oy) * SS
    half = (side / 2) * SS
    r = SQ_RADIUS * SS
    qx = np.abs(xx + 0.5 - cx) - (half - r)
    qy = np.abs(yy + 0.5 - cy) - (half - r)
    sdf_square = (np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
                  + np.minimum(np.maximum(qx, qy), 0) - r)
    return poly, acan, gcan, sdf_piece, sdf_square


def make_frame(i, e, layers):
    ox, oy, mw, mh = M_GLOBAL[i]
    poly, acan, gcan, sdf_piece, sdf_square = layers
    H, W = acan.shape
    if e >= 1.0:
        alpha = acan
        color = poly + acan * (gcan - poly)
    else:
        sdf = sdf_square * (1.0 - e) + sdf_piece * e
        alpha = np.clip(0.5 - sdf / 1.2, 0.0, 1.0)
        color = SQUARE_GRAY * (1.0 - e) + poly * e
    rgba = np.empty((H, W, 4), np.float32)
    rgba[..., 0] = color
    rgba[..., 1] = color
    rgba[..., 2] = color
    rgba[..., 3] = alpha * 255.0
    im = Image.fromarray(np.clip(rgba + 0.5, 0, 255).astype(np.uint8), "RGBA")
    return im.resize((mw, mh), Image.LANCZOS)


def num(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def animation_block(P, M, cx, cy, block_h):
    lines = []
    for i in range(4):
        x, y, w, h = P[i]
        lines.append("P_X[%d] = %s; P_Y[%d] = %s; P_W[%d] = %d; P_H[%d] = %d;"
                     % (i, num(x), i, num(y), i, w, i, h))
    for i in range(4):
        x, y, w, h = M[i]
        lines.append("M_X[%d] = %d; M_Y[%d] = %d; M_W[%d] = %d; M_H[%d] = %d;"
                     % (i, x, i, y, i, w, i, h))
    lines.append("BLOCK_H = %s;" % num(block_h))
    lines.append("BLOCK_CX = %s;" % num(cx))
    lines.append("BLOCK_CY = %s;" % num(cy))
    lines.append("MORPH_N = %d;" % FRAMES)
    for i, d in enumerate(MORPH_DELAY):
        lines.append("MORPH_DELAY[%d] = %s;" % (i, num(d)))
    return "# BEGIN ANIMATION\n" + "\n".join(lines) + "\n# END ANIMATION"


def main():
    global M_GLOBAL
    k, P, crops = load_pieces()
    cx, cy, block_h, side, squares, M = build_layout(P, crops)
    M_GLOBAL = M
    os.makedirs(OUT, exist_ok=True)
    # remove any old frame files first
    for name in os.listdir(OUT):
        if name.startswith("morph-") and name.endswith(".png"):
            os.remove(os.path.join(OUT, name))
    total = 0
    for i in range(4):
        layers = piece_layers(i, P, crops, M, side, squares)
        for kf in range(FRAMES):
            e = kf / (FRAMES - 1)
            im = make_frame(i, e, layers)
            path = os.path.join(OUT, "morph-%d-%d.png" % (i, kf))
            im.save(path, optimize=True)
            total += os.path.getsize(path)
    block = animation_block(P, M, cx, cy, block_h)
    for name in ("rift.script.in", "rift.script"):
        path = os.path.join(OUT, name)
        text = open(path, encoding="utf-8").read()
        a = text.index("# BEGIN ANIMATION")
        b = text.index("# END ANIMATION") + len("# END ANIMATION")
        open(path, "w", encoding="utf-8", newline="\n").write(text[:a] + block + text[b:])
    print("boot animation: %d frames, %.2f MB; block H=%.1f centre=(%.1f, %.1f); layout=%s"
          % (4 * FRAMES, total / 1e6, block_h, cx, cy, M))


if __name__ == "__main__":
    main()
