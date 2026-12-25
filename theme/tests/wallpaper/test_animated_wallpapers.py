"""The theme-matched Animated Wallpapers: the supplied 4K Dark and Light MP4s,
re-encoded once to take the tint of the still wallpapers (they were greener)."""
import hashlib
import json
import pathlib

from PIL import Image, ImageOps, ImageStat

REPO = pathlib.Path(__file__).resolve().parents[2]
MOTION = REPO / "wallpaper-animated" / "motion"
PLUGIN = REPO / "wallpaper-animated" / "org.rift.animated"
SUPPLIED = {
    "sombre_rapide_4K.mp4": ("15c35a1441989de65aa458b4bdd5f9d5a9562f7fd2300aae8db1c5c684c36172",
                             14105076, "Dark", "sombre"),
    "clair_rapide_4K.mp4": ("5ad7f601853b40d45f8b77c9723ce74f1f3149193d4cddcfdabdf83ce31ba534",
                            14363173, "Light", "clair"),
}


def test_supplied_mp4_assets_are_exact_and_replace_the_old_dark_light_files():
    for name, (digest, size, _mode, _fr) in SUPPLIED.items():
        path = MOTION / name
        data = path.read_bytes()
        assert len(data) == size
        assert hashlib.sha256(data).hexdigest() == digest
        assert data[4:8] == b"ftyp", name
    names = {p.name for p in MOTION.iterdir()}
    for gone in ("rift-dark.webm", "rift-light.webm", "rift-dark.jpg", "rift-light.jpg"):
        assert gone not in names, gone


def test_each_mp4_has_a_matching_still_and_metadata_preset():
    meta = json.loads((MOTION / "metadata.json").read_text(encoding="utf-8"))
    for name, (_digest, _size, mode, french) in SUPPLIED.items():
        key = pathlib.Path(name).stem
        still = MOTION / f"{key}.jpg"
        assert still.is_file(), still
        with Image.open(still) as im:
            assert im.format == "JPEG"
            assert im.size == (1920, 1080)
        entry = meta[key]
        assert mode in entry["Name"] and french in entry["Name[fr]"]
    assert "rift-dark" not in meta and "rift-light" not in meta
    # The two extra generated motion backgrounds stay available.
    assert "rift-strata" in meta and "rift-paper" in meta


def test_animated_and_still_wallpapers_share_one_palette():
    """Switching between them must not jump in colour."""
    for key, still in (("sombre_rapide_4K", "Rift/contents/images/3840x2160.png"),
                       ("clair_rapide_4K", "Rift-Lumen/contents/images/3840x2160.png")):
        means = []
        for path in (MOTION / f"{key}.jpg", REPO / "wallpaper" / still):
            with Image.open(path) as im:
                means.append(ImageStat.Stat(ImageOps.fit(im.convert("RGB"), (480, 270))).mean)
        assert all(abs(a - b) < 2 for a, b in zip(*means)), (key, means)


def test_plugin_config_defaults_point_at_the_dark_mp4_and_its_still():
    text = (PLUGIN / "contents" / "config" / "main.xml").read_text(encoding="utf-8")
    assert "file:///usr/share/rift/wallpapers/motion/sombre_rapide_4K.mp4" in text
    assert "file:///usr/share/rift/wallpapers/motion/sombre_rapide_4K.jpg" in text
    assert "rift-dark.webm" not in text and "rift-light.webm" not in text


def test_plugin_autoplays_and_recovers_instead_of_staying_on_the_still():
    text = (PLUGIN / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    assert "loops: MediaPlayer.Infinite" in text
    assert "autoPlay:" in text
    assert "root.framesDecoded++" in text
    assert "onErrorOccurred:" in text
    assert "scheduleReload(" in text
    assert "restartPlayback()" in text
    assert "startWatchdog.restart()" in text
    assert "onMediaStatusChanged:" in text
    assert "MediaPlayer.LoadedMedia" in text and "MediaPlayer.BufferedMedia" in text
    # An error must not leave the still picture covering the desktop forever.
    assert "player.error !== MediaPlayer.NoError" not in text
    assert "player.error === MediaPlayer.NoError" in text
    # An explicit Animated Wallpapers choice never silently falls back to the
    # still when KDE's animation effects are off (light mode on low-memory PCs).
    assert "reducedMotion" not in text
    assert "holdingStill" not in text
    assert "createSystemMotion" not in text
    assert "reducedMotion" not in (PLUGIN / "contents" / "ui" / "rest.js").read_text(encoding="utf-8")
    rest = (PLUGIN / "contents" / "ui" / "rest.js").read_text(encoding="utf-8")
    assert "if (!o.visible)" in rest


def test_plasmashell_decodes_the_wallpaper_in_software():
    dropin = REPO / "config" / "systemd" / "user" / "plasma-plasmashell.service.d" / "rift-animated-wallpaper.conf"
    text = dropin.read_text(encoding="utf-8")
    assert "QT_FFMPEG_DECODING_HW_DEVICE_TYPES=," in text
    assert "QT_DISABLE_HW_TEXTURES_CONVERSION=1" in text
    install = (REPO / "debian" / "rift-theme.install").read_text(encoding="utf-8")
    assert "config/systemd/user/plasma-plasmashell.service.d usr/lib/systemd/user" in install


def test_packaging_and_preload_carry_the_new_assets_and_multimedia_deps():
    control = (REPO / "debian" / "control").read_text(encoding="utf-8")
    assert "qml6-module-qtmultimedia" in control
    assert "libqt6multimedia6" in control
    assert "ffmpeg" in control
    install = (REPO / "debian" / "rift-theme.install").read_text(encoding="utf-8")
    assert "wallpaper-animated/motion usr/share/rift/wallpapers" in install
    preload = (REPO / "session" / "rift-preload").read_text(encoding="utf-8")
    assert "-o -name '*.mp4'" in preload
    preload_test = (REPO / "session" / "tests" / "test-preload.sh").read_text(encoding="utf-8")
    for name in SUPPLIED:
        assert name in preload_test
    for gone in ("rift-dark.webm", "rift-light.webm", "rift-dark.jpg", "rift-light.jpg"):
        assert gone not in preload_test
