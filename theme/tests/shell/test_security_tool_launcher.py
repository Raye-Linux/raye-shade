# SPDX-License-Identifier: GPL-3.0-or-later
"""The launcher behind the cybersecurity desktop entries.

Every installed tool's desktop entry either uses raye-security-tool <id> (all
CLI tools and Autopsy) or stays the plain Wireshark GUI entry. The wrapper
keeps CLI terminals usable: interactive tools run directly, argument-needing
tools print their own usage and examples before an interactive shell, root
tools elevate through sudo, and a missing tool explains how to install it.
"""
import importlib.machinery
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MENUS = ROOT / "shell" / "menus"
WRAPPER = MENUS / "raye-security-tool"
CATALOG = MENUS / "security-catalog" / "tools.json"
HELPER = ROOT.parent / "packages" / "raye-security-tools" / "raye-security-tools"


def load_source(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


mod = load_source("raye_security_tool", WRAPPER)
helper = load_source("raye_security_tools_for_launcher", HELPER)

ENABLED_IDS = (
    "nmap", "netdiscover", "arp-scan", "recon-ng", "nikto", "whatweb",
    "wireshark", "tcpdump", "tshark", "aircrack-ng", "john", "hashcat",
    "autopsy", "sleuthkit", "foremost", "radare2", "yara", "greenbone",
    "aflpp", "libfuzzer", "impacket", "binwalk", "steghide", "netcat",
    "socat",
)


def executable(directory, name, body):
    path = directory / name
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_wrapper_covers_every_enabled_tool_and_matches_the_catalog():
    tools = {tool["id"]: tool for tool in json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]}
    helper_tools = {tool["id"]: tool for tool in helper.TOOLS}
    assert set(mod.TOOLS) == set(ENABLED_IDS)
    for tid in ENABLED_IDS:
        entry = mod.TOOLS[tid]
        assert entry["name"] == tools[tid]["name"], tid
        assert entry["command"] == tools[tid]["commands"][0], tid
        primary = helper_tools[tid].get("primary") or helper_tools[tid]["pkgs"][0]
        assert entry["package"] == primary, tid
    assert mod.TOOLS["wireshark"]["mode"] == "run"
    assert mod.TOOLS["autopsy"]["mode"] == "gui"
    for tid in ENABLED_IDS:
        if tid not in ("wireshark", "autopsy"):
            assert mod.TOOLS[tid]["mode"] != "gui", tid


def test_list_shows_every_tool():
    result = __import__("subprocess").run(
        [sys.executable, str(WRAPPER), "--list"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    ids = {line.split("\t")[0] for line in result.stdout.splitlines() if "\t" in line}
    assert ids == set(ENABLED_IDS)


def test_missing_tool_gives_actionable_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mod.shutil, "which", lambda command: None)
    rc = mod.main(["raye-security-tool", "nmap"])
    err = capsys.readouterr().err
    assert rc == 127
    assert "Nmap is not installed" in err
    assert "sudo raye-security-tools install nmap --apply" in err
    assert "sudo apt install nmap" in err


def test_shell_tool_prints_real_usage_examples_and_starts_shell(tmp_path, monkeypatch, capsys):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    executable(bin_dir, "nmap",
               "echo 'fake nmap usage'\necho '  -sV version scan'\nexit 0")
    monkeypatch.setenv("PATH", str(bin_dir))
    shells = []
    monkeypatch.setattr(mod, "interactive_shell", lambda tid: shells.append(tid) or 0)
    rc = mod.main(["raye-security-tool", "nmap"])
    out = capsys.readouterr().out
    assert rc == 0
    assert shells == ["nmap"]
    assert "Raye Shade - Nmap" in out
    assert "fake nmap usage" in out
    assert "Examples:" in out
    assert "nmap -sV scanme.nmap.org" in out
    assert "Type `exit` to close this terminal." in out


def test_interactive_tool_runs_directly(tmp_path, monkeypatch, capfd):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    executable(bin_dir, "recon-ng", "echo 'recon console ready'\nexit 0")
    monkeypatch.setenv("PATH", str(bin_dir))
    shells = []
    monkeypatch.setattr(mod, "interactive_shell", lambda tid: shells.append(tid) or 0)
    rc = mod.main(["raye-security-tool", "recon-ng"])
    out = capfd.readouterr().out
    assert rc == 0
    assert shells == []
    assert "Starting Recon-ng..." in out
    assert "recon console ready" in out


def test_root_tools_elevate_through_sudo(tmp_path, monkeypatch, capsys):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "sudo.log"
    executable(bin_dir, "sudo", 'printf "%s\\n" "$@" > "$LOG"\nexit 0')
    executable(bin_dir, "tcpdump", "exit 0")
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setenv("LOG", str(log))
    monkeypatch.setattr(mod.os, "geteuid", lambda: 1000)
    rc = mod.main(["raye-security-tool", "tcpdump"])
    out = capsys.readouterr().out
    assert rc == 0
    assert log.read_text(encoding="utf-8").splitlines() == ["--", "tcpdump"]
    assert "Administrator privileges are required for tcpdump" in out


def test_extra_arguments_go_to_the_tool_without_a_shell(tmp_path, monkeypatch, capsys):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "args.log"
    executable(bin_dir, "nmap", 'printf "%s\\n" "$@" > "$LOG"\nexit 0')
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setenv("LOG", str(log))
    shells = []
    monkeypatch.setattr(mod, "interactive_shell", lambda tid: shells.append(tid) or 0)
    rc = mod.main(["raye-security-tool", "nmap", "-sV", "192.0.2.10"])
    out = capsys.readouterr().out
    assert rc == 0
    assert shells == []
    assert log.read_text(encoding="utf-8").splitlines() == ["-sV", "192.0.2.10"]
    assert "Raye Shade - Nmap" not in out


def test_missing_autopsy_reports_through_a_gui_dialog(monkeypatch):
    errors = []
    monkeypatch.setattr(mod, "command_path", lambda command: None)
    monkeypatch.setattr(mod, "gui_error", lambda message: errors.append(message))
    rc = mod.launch_autopsy("autopsy", mod.TOOLS["autopsy"])
    assert rc == 127
    assert len(errors) == 1
    assert "Autopsy is not installed" in errors[0]
    assert "sudo raye-security-tools install autopsy --apply" in errors[0]
    assert "sudo apt install autopsy" in errors[0]


def test_autopsy_starts_its_server_and_opens_its_url(tmp_path, monkeypatch):
    calls = {}

    class FakeProcess:
        def poll(self):
            return None

        def terminate(self):
            calls["terminated"] = True

    state = {"open": False}

    def fake_popen(cmd, **kwargs):
        calls["cmd"] = cmd
        calls["kwargs"] = kwargs
        stream = kwargs.get("stdout")
        if stream is not None:
            stream.write(b"Autopsy Forensic Browser\nhttp://localhost:9999/autopsy\n")
            stream.flush()
        state["open"] = True
        return FakeProcess()

    opened = []
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("HOME", str(tmp_path))
    source = tmp_path / "autopsy"
    source.write_text("#!/usr/bin/perl -wT\nprint qq(body);\n", encoding="utf-8")
    monkeypatch.setattr(mod, "command_path", lambda command: str(source))
    monkeypatch.setattr(mod, "port_open", lambda port: state["open"])
    monkeypatch.setattr(mod, "open_browser", lambda url: opened.append(url) or True)
    monkeypatch.setattr(mod.subprocess, "Popen", fake_popen)
    rc = mod.launch_autopsy("autopsy", mod.TOOLS["autopsy"])
    assert rc == 0
    assert calls["cmd"][:2] == ["perl", "-w"]
    assert calls["cmd"][2].endswith("autopsy-run.pl")
    assert "-C" in calls["cmd"] and "-d" in calls["cmd"]
    runner = Path(calls["cmd"][2])
    runner_text = runner.read_text(encoding="utf-8")
    assert runner_text.startswith("#!/usr/bin/perl -w\n")
    assert "-wT" not in runner_text.splitlines()[0] and "print qq(body);" in runner_text
    assert (tmp_path / "data" / "autopsy" / "locker").is_dir()
    assert opened == ["http://localhost:9999/autopsy"]
    assert "terminated" not in calls
