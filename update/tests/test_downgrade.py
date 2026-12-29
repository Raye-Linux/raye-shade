# SPDX-License-Identifier: GPL-3.0-or-later
"""A package apt would take back to an older version no longer stops the rest.

Measured with apt 3.2.1: with a pin above 1000 on an older build, `apt-get -y
upgrade` ends on "Packages were downgraded and -y was used without
--allow-downgrades" and installs nothing at all, security updates included.
"""
import os

import rift_update as ru

LISTED = """The following packages will be upgraded:
  libsec
The following packages will be DOWNGRADED:
  desk desk-data
1 upgraded, 0 newly installed, 2 downgraded, 0 to remove and 0 not upgraded.
Inst desk [2.0] (1.0 raye:raye [amd64])
Inst desk-data [2.0] (1.0 raye:raye [all])
Inst libsec [1.0] (2.0 Ubuntu:26.04/resolute-security [amd64])
"""
CLEAN = """The following packages will be upgraded:
  libsec
1 upgraded, 0 newly installed, 0 to remove and 0 not upgraded.
Inst libsec [1.0] (2.0 Ubuntu:26.04/resolute-security [amd64])
"""


def fake_apt(monkeypatch, answers):
    """apt-get -s answers in turn; the commands are returned."""
    seen = []

    def run(cmd, **_):
        if "-s" not in cmd:
            return 0, "", ""
        seen.append(cmd)
        return 0, answers[min(len(seen), len(answers)) - 1], ""
    monkeypatch.setattr(ru, "run", run)
    monkeypatch.setattr(ru, "configured_sources", lambda: ["https://a.example"])
    return seen


def test_the_downgrade_is_held_and_the_rest_goes_in(monkeypatch):
    seen = fake_apt(monkeypatch, [LISTED, CLEAN])
    pending, _broken, err = ru.list_updates()
    assert [p["name"] for p in pending] == ["libsec"] and err == ""
    with open(ru.HOLDS) as f:
        text = f.read()
    for name in ("desk", "desk-data"):
        assert f"Package: {name}\nPin: version 2.0\nPin-Priority: 1003\n" in text
    option = f"Dir::Etc::Preferences={ru.HOLDS}"
    assert option not in seen[0] and option in seen[1]
    # the download and the install use the same pins, and so do those of an
    # install in use, which replace the file apt reads
    assert option in ru.apt_opts()
    assert "Package: desk\n" in ru.live_pins([], offline=set())


def test_the_hold_goes_when_it_is_no_longer_needed(monkeypatch):
    fake_apt(monkeypatch, [LISTED, CLEAN])
    ru.list_updates()
    seen = fake_apt(monkeypatch, [CLEAN])
    ru.list_updates()
    assert not os.path.exists(ru.HOLDS)
    assert len(seen) == 1 and ru.apt_opts() == ru.APT_OPTS


def test_the_owner_s_own_preferences_stay(tmp_path):
    base = tmp_path / "preferences"
    base.write_text("Package: vim\nPin: version 9*\nPin-Priority: 900\n")
    assert ru.hold_downgrades([{"name": "desk", "from": "2.0", "to": "1.0"}], base=str(base))
    with open(ru.HOLDS) as f:
        assert "Package: vim" in f.read()


def test_the_refusal_has_a_plain_reason():
    out = "E: Packages were downgraded and -y was used without --allow-downgrades."
    assert ru.classify_error(out) == "broken"
