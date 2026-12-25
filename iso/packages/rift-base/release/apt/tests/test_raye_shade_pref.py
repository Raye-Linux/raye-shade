# SPDX-License-Identifier: GPL-3.0-or-later
"""00-raye-shade.pref: Raye Shade's builds win over Raye Linux's pin at 1001."""
import pathlib
import shutil
import subprocess

import pytest

APT = pathlib.Path(__file__).resolve().parent.parent
SHADE, OLDER, NEWER = "4:6.6.7-0ubuntu0.1+rift10", "4:6.6.7-0ubuntu0.1+raye9", "4:6.7.0-0ubuntu1+raye1"
RAYE_PINS = "Package: plasma-workspace\nPin: release o=Raye\nPin-Priority: 1001\n"


def candidate(tmp_path, installed, offered, package="plasma-workspace"):
    if not shutil.which("apt-cache"):
        pytest.skip("apt is not installed")
    for d in ("state/lists/partial", "cache/archives/partial", "pref", "raye"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "raye/Packages").write_text(
        f"Package: {package}\nVersion: {offered}\nArchitecture: all\nFilename: ./x.deb\nSize: 1\nDescription: x\n\n")
    (tmp_path / "raye/Release").write_text("Origin: Raye\nSuite: resolute\nCodename: resolute\n")
    (tmp_path / "sources.list").write_text(f"deb [trusted=yes] file:{tmp_path}/raye ./\n")
    (tmp_path / "status").write_text(
        f"Package: {package}\nStatus: install ok installed\nVersion: {installed}\nArchitecture: all\nDescription: x\n\n")
    shutil.copy(APT / "00-raye-shade.pref", tmp_path / "pref")
    (tmp_path / "pref/raye-pins.pref").write_text(RAYE_PINS)
    opts = ["-o", f"Dir::State={tmp_path}/state", "-o", f"Dir::State::status={tmp_path}/status",
            "-o", f"Dir::Cache={tmp_path}/cache", "-o", f"Dir::Etc::SourceList={tmp_path}/sources.list",
            "-o", "Dir::Etc::SourceParts=/nonexistent", "-o", "Dir::Etc::Preferences=/nonexistent",
            "-o", f"Dir::Etc::PreferencesParts={tmp_path}/pref", "-o", "APT::Architecture=amd64",
            "-o", "Debug::NoLocking=1"]
    subprocess.run(["apt-get", "-q", *opts, "update"], check=True, capture_output=True)
    out = subprocess.run(["apt-cache", *opts, "policy", package], check=True, capture_output=True, text=True).stdout
    return next(l.split(":", 1)[1].strip() for l in out.splitlines() if "Candidate:" in l)


@pytest.mark.parametrize("offered", [OLDER, NEWER])
def test_raye_linux_never_replaces_a_raye_shade_build(tmp_path, offered):
    assert candidate(tmp_path, SHADE, offered) == SHADE


def test_the_base_still_updates(tmp_path):
    assert candidate(tmp_path, "1.0.47", "1.0.48.1", "raye-system") == "1.0.48.1"
