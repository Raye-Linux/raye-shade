# The Raye Shade brand mark as a themed icon: the four-piece cut triangle
# used by the taskbar Start button, the Start applet and launchers.
#
# The silhouette is traced from art/logo/rift-logo-source.png on a 64 unit
# square. The light theme carries a dark ink mark for light surfaces; the
# dark theme carries the cool-silver mark for dark surfaces, so Kirigami
# picks the right one when the desktop switches between Rift (Day) and
# Rift-Dark (Night).

from lib import IconSet, Svg, f

# (outline on the 64 unit box, gradient axis (x1, y1, x2, y2))
PIECES = (
    ("M33.04 1.5L33.83 2.57L42.37 17.24L36.08 25.79L31.75 32.2L28.04 38.16"
     "L27.87 38.16L24.16 36.13L20.67 33.49L17.92 30.68L16.9 29.16L16.62 28.09Z",
     (33, 1.5, 28, 38.2)),
    ("M45.35 22.64L45.69 22.92L54.91 39.06L34.73 39.22L35.96 36.69L37.59 33.94Z",
     (45, 22.6, 45, 39.2)),
    ("M13.03 33.88L16.17 37.99L19.04 40.8L21.96 42.82L23.71 43.72L25.39 44.34"
     "L22.92 48.89L15.22 61.77L10.61 60.42L8.42 59.46L5.89 58.06L4.31 56.93"
     "L2.68 55.3L2.06 54.24L1.78 53.11L1.95 51.71L2.4 50.69Z",
     (13, 33.8, 13, 61.8)),
    ("M56.93 43.83L61.71 51.2L62.22 52.72L62.11 54.01L61.54 55.08L60.25 56.32"
     "L58.34 57.55L55.81 58.73L53.11 59.63L49.63 60.48L44.68 61.32L34.28 62.28"
     "L28.26 62.5L21.18 62.5L30.62 45.3L41.81 45.46L48.95 45.24L53.9 44.79"
     "L55.98 44.28Z",
     (55, 44, 38, 62.5)),
)

# Top, middle and bottom colour of each piece.
LIGHT = (
    ("#34343c", "#202027", "#111116"),
    ("#4a4a57", "#30303b", "#20202a"),
    ("#3b3b46", "#262630", "#17171d"),
    ("#4e4e5c", "#2b2b36", "#121218"),
)
DARK = (
    ("#f6f5f9", "#c1c2d3", "#898ba2"),
    ("#d5d5e3", "#83869c", "#6a6c84"),
    ("#ebecf2", "#9b9db4", "#888ba5"),
    ("#9c9eb5", "#4f516a", "#383a4f"),
)


def mark(n: int, palette) -> Svg:
    s = Svg(n)
    k = n / 64.0
    parts = []
    for (d, (x1, y1, x2, y2)), colours in zip(PIECES, palette):
        fill = s.linear(x1, y1, x2, y2,
                        [(0, colours[0], 1.0), (0.5, colours[1], 1.0),
                         (1, colours[2], 1.0)])
        parts.append(f'<path d="{d}" fill="{fill}"/>')
    s.raw(f'<g transform="scale({f(k)})">' + "".join(parts) + "</g>")
    return s


def light(n: int) -> Svg:
    return mark(n, LIGHT)


def dark(n: int) -> Svg:
    return mark(n, DARK)


ICONS = IconSet(
    icons={"apps": {"rift-eye": light}},
    dark={"apps": {"rift-eye": dark}},
)
