# The Raye Shade wallpapers: the Dark and Light defaults are 4K masters of the
# supplied artwork (3840x2160.png), Contour and Outline are the exact files (1672x941.png,
# 1671x941.png),
# and the remaining Rift-* wallpapers are drawn by art/wallpapers.py.
import hashlib
import json
import pathlib
import re

import pytest
from PIL import Image

REPO = pathlib.Path(__file__).resolve().parents[2]
WALL = REPO / "wallpaper"
INSTALL = (REPO / "debian" / "rift-theme.install").read_text(encoding="utf-8")
FIXED = sorted(p for p in WALL.iterdir()
               if p.name.startswith("Rift") and (p / "contents" / "images").is_dir())
SUPPLIED = {
    "Rift": ("3840x2160.png",
             "f0c1c5d28f35374851949324d428c4a4210f650be5eba68abbd21e6a66096821",
             (3840, 2160)),
    "Rift-Lumen": ("3840x2160.png",
                   "d5c3b451aa0f721772fa4650946406e428431c16c274a962c0125c57353757f6",
                   (3840, 2160)),
    "Rift-Contour": ("1672x941.png",
                     "1a545e71979827539d6e361e87f1f4a5390f8f028ea7dd9ed8ff101569a72013",
                     (1672, 941)),
    "Rift-Outline": ("1671x941.png",
                     "cdd617c8ae26fe606403a2fd620f07815170be2f090e34c5763efe0c74433ab1",
                     (1671, 941)),
}
GENERATED = [p for p in FIXED if p.name not in SUPPLIED]


def pictures(pkg):
    return sorted((pkg / "contents" / "images").iterdir())


def brightness(img):
    return sum(img.convert("L").resize((64, 36)).getdata()) / (64 * 36)


def test_there_are_six_or_more():
    assert len(FIXED) >= 6
    assert len(GENERATED) >= 5


def test_dark_and_light_ones():
    big = [Image.open(pictures(p)[-1]) for p in FIXED]
    dark = [b for b in big if brightness(b) < 70]
    light = [b for b in big if brightness(b) > 180]
    assert len(dark) >= 3 and len(light) >= 3


@pytest.mark.parametrize("pkg", GENERATED, ids=lambda p: p.name)
def test_4k_and_1080p(pkg):
    sizes = {Image.open(f).size for f in pictures(pkg)}
    assert {(3840, 2160), (1920, 1080)} <= sizes


@pytest.mark.parametrize("pkg", FIXED, ids=lambda p: p.name)
def test_named_in_both_languages(pkg):
    meta = json.loads((pkg / "metadata.json").read_text(encoding="utf-8"))["KPlugin"]
    assert meta["Id"] == pkg.name
    assert meta["Name"] and meta["Name[fr]"]


def test_default_names_say_dark_and_light():
    names = {p.name: json.loads((p / "metadata.json").read_text(encoding="utf-8"))["KPlugin"]
             for p in FIXED}
    assert "Dark" in names["Rift"]["Name"] and "Light" in names["Rift-Lumen"]["Name"]


@pytest.mark.parametrize("pkg", FIXED, ids=lambda p: p.name)
def test_installed(pkg):
    assert re.search(r"^wallpaper/%s usr/share/wallpapers$" % re.escape(pkg.name), INSTALL, re.M)


@pytest.mark.parametrize("pkg", GENERATED, ids=lambda p: p.name)
def test_violet_is_a_detail(pkg):
    """Saturated violet on at most 3 % of the picture: a line, not a haze."""
    img = Image.open(pictures(pkg)[0]).convert("HSV").resize((480, 270))
    violet = sum(1 for h, s, v in img.getdata() if 180 <= h <= 215 and s > 60 and v > 60)
    assert violet / (480 * 270) <= 0.03


@pytest.mark.parametrize("name", sorted(SUPPLIED))
def test_default_wallpapers_use_plasma_resolution_filenames(name):
    """Plasma's image wallpaper plugin only resolves package images named
    <width>x<height>.<ext>; descriptive names render a blank white screen."""
    filename, _digest, size = SUPPLIED[name]
    assert filename == f"{size[0]}x{size[1]}.png"


@pytest.mark.parametrize("name", sorted(SUPPLIED))
def test_default_wallpapers_are_the_exact_supplied_assets(name):
    """Byte-for-byte the chosen PNG files, so a build never swaps one."""
    filename, digest, size = SUPPLIED[name]
    pkg = WALL / name
    files = pictures(pkg)
    assert [f.name for f in files] == [filename]
    data = files[0].read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    im = Image.open(files[0])
    assert im.size == size
    assert im.format == "PNG"
    # near enough to 16:9 that a cover crop loses under 1 % of either axis
    assert abs(size[0] / size[1] - 16 / 9) < 0.01


def test_each_mode_defaults_to_its_supplied_wallpaper():
    for mode, name in (("night", "Rift"), ("day", "Rift-Lumen")):
        defaults = (REPO / "lookandfeel" / f"org.rift.{mode}.desktop" / "contents" / "defaults").read_text()
        assert f"[Wallpaper]\nImage={name}\n" in defaults
        assert pictures(WALL / name)[0].name == SUPPLIED[name][0]


def test_wallpaper_views_cover_the_screen_without_stretching():
    """Every view that draws the static wallpaper crops (PreserveAspectCrop)
    instead of stretching it; the software sign-in fallback does the same
    after the build-time centre crop in art/signin.py."""
    backdrop = (REPO / "signin" / "org" / "rift" / "signin" / "Backdrop.qml").read_text(encoding="utf-8")
    assert backdrop.count("fillMode: Image.PreserveAspectCrop") == 2
    assert "Image.Stretch" not in backdrop
    hypr = (REPO / "hyprland" / "shell" / "qml" / "Wallpaper.qml").read_text(encoding="utf-8")
    assert "fillMode: Image.PreserveAspectCrop" in hypr
    assert "Image.Stretch" not in hypr
    signin = (REPO / "art" / "signin.py").read_text(encoding="utf-8")
    assert "ImageOps.fit(source.convert(\"RGB\"), (width, height)" in signin
    assert "centering=(0.5, 0.5)" in signin
