# The Raye Shade wallpapers: the Dark and Light defaults are the exact
# supplied artwork (wallpaper-dark-mode.webp / wallpaper-light-mode.webp),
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
    "Rift": ("1670x942.webp", "3ca553c285e45beadda250fa80c6bfafd4b7d4bfc2b0f559b58783414a480017"),
    "Rift-Lumen": ("1670x942.webp", "8ac3aae25b193043b7ab173855c90b7ba73036fb81d2393f6097a5fe1f2781d9"),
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
def test_default_wallpapers_are_the_exact_supplied_assets(name):
    """Byte-for-byte the supplied files, 1670x942 (3:2-ish supplied aspect),
    never recreated, redrawn, resized or stretched."""
    filename, digest = SUPPLIED[name]
    pkg = WALL / name
    files = pictures(pkg)
    assert [f.name for f in files] == [filename]
    data = files[0].read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    im = Image.open(files[0])
    assert im.size == (1670, 942)
    assert im.format == "WEBP"
    assert b"VP8" in data[:64]


def test_each_mode_defaults_to_its_supplied_wallpaper():
    for mode, name in (("night", "Rift"), ("day", "Rift-Lumen")):
        defaults = (REPO / "lookandfeel" / f"org.rift.{mode}.desktop" / "contents" / "defaults").read_text()
        assert f"[Wallpaper]\nImage={name}\n" in defaults
        assert pictures(WALL / name)[0].name == SUPPLIED[name][0]
