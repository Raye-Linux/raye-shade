"""The Raye Shade shell of a terminal tab, and the shade command."""
import os
import pathlib
import subprocess

import pytest

SHELL = pathlib.Path(__file__).parents[2] / "konsole/shell"
TOOLS = SHELL.parents[2] / "packages/raye-security-tools/raye-security-tools"


def shade(*args, lang="fr_CA.UTF-8", path="/usr/bin:/bin", home="/nonexistent"):
    env = {"PATH": path, "LANG": lang, "HOME": str(home), "SHADE_CATALOG": str(TOOLS)}
    return subprocess.run([str(SHELL / "shade"), *args], capture_output=True, text=True, env=env)


@pytest.fixture
def nmap(tmp_path):
    tool = tmp_path / "nmap"
    tool.write_text("#!/bin/sh\n")
    tool.chmod(0o755)
    return str(tmp_path)


def test_another_shell_is_kept(tmp_path):
    mine = tmp_path / "fish"
    mine.write_text("#!/bin/sh\necho mine $ZDOTDIR\n")
    mine.chmod(0o755)
    out = subprocess.run(["sh", str(SHELL / "rift-terminal-shell")], capture_output=True, text=True,
                         env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "SHELL": str(mine)})
    assert out.stdout == "mine\n"


def test_the_welcome_counts_the_tools_that_are_there(nmap):
    assert "1 outils prêts" in shade(path=nmap).stdout
    assert "1 tools ready" in shade(path=nmap, lang="C.UTF-8").stdout


def test_a_tool_is_found_by_name_and_says_it_is_ready(nmap):
    first = shade("outils", "nmap", path=nmap).stdout.split("\n")[1]
    assert first.split()[:2] == ["●", "Nmap"]


def test_every_category_has_a_french_name():
    text = (SHELL / "shade").read_text()
    space = {}
    exec(text[text.index("CATEGORIES = {"):text.index("}\n", text.index("CATEGORIES = {")) + 2], space)
    listed = {line.split()[1] for line in shade("tools", lang="C.UTF-8").stdout.split("\n") if "▲" in line}
    assert listed and listed == {k.split()[0] for k in space["CATEGORIES"]}


def test_english_is_never_told_a_french_command(nmap):
    for args in ((), ("tools",), ("help",)):
        said = shade(*args, path=nmap, lang="en_US.UTF-8").stdout
        assert "shade tools" in said and "outils" not in said and "accueil" not in said
        assert "shade outils" in shade(*args, path=nmap).stdout


def test_no_match_and_a_wrong_word_fail():
    assert shade("outils", "zzzzz").returncode == 1
    assert shade("nimporte").returncode == 2


def test_the_welcome_can_be_turned_off_and_on(tmp_path):
    switch = tmp_path / ".config/raye-shade/no-welcome"
    assert shade("accueil", "off", home=tmp_path).returncode == 0 and switch.exists()
    assert shade("accueil", "on", home=tmp_path).returncode == 0 and not switch.exists()
